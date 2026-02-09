"""Strategy C fallback: Build a GP5 file from Songsterr's embedded tab JSON."""
import io
import logging

import guitarpro
from guitarpro.models import (
    Song,
    Track,
    Measure,
    MeasureHeader,
    Voice,
    Beat,
    Note,
    NoteEffect,
    Duration,
    GuitarString,
    MidiChannel,
    BendEffect,
    BendPoint,
    BendType,
    TimeSignature,
    GraceEffect,
    GraceEffectTransition,
    SlideType,
    NaturalHarmonic,
)

logger = logging.getLogger(__name__)

# Songsterr duration name → Guitar Pro duration value
DURATION_MAP = {
    "w": 1,    # whole
    "h": 2,    # half
    "q": 4,    # quarter
    "e": 8,    # eighth
    "s": 16,   # sixteenth
    "t": 32,   # thirty-second
    "x": 64,   # sixty-fourth
}


def _map_duration(dur_str: str) -> int:
    """Map Songsterr duration string to GP value."""
    return DURATION_MAP.get(dur_str, 4)


def _build_tuning(tuning_values: list[int]) -> list[GuitarString]:
    """Convert MIDI note values to GuitarString objects."""
    strings = []
    for i, midi_val in enumerate(tuning_values):
        strings.append(GuitarString(number=i + 1, value=midi_val))
    return strings


def _default_tuning(string_count: int) -> list[GuitarString]:
    """Return standard tuning for the given string count."""
    if string_count == 4:
        # Bass: E1 A1 D2 G2
        values = [28, 33, 38, 43]
    elif string_count == 5:
        # 5-string bass: B0 E1 A1 D2 G2
        values = [23, 28, 33, 38, 43]
    elif string_count == 7:
        # 7-string: B2 E2 A2 D3 G3 B3 E4
        values = [59, 64, 69, 74, 79, 83, 88]
    else:
        # 6-string standard: E2 A2 D3 G3 B3 E4
        values = [40, 45, 50, 55, 59, 64]

    return [GuitarString(number=i + 1, value=v) for i, v in enumerate(values)]


def _apply_note_effects(note: Note, effects_data: dict) -> None:
    """Apply Songsterr note effects to a PyGuitarPro Note."""
    if not effects_data:
        return

    effect = note.effect or NoteEffect()

    if effects_data.get("hammerOn") or effects_data.get("pullOff"):
        effect.hammer = True

    if effects_data.get("slide"):
        effect.slides = [SlideType.shiftSlideTo]

    if effects_data.get("bend"):
        bend_data = effects_data["bend"]
        bend = BendEffect()
        bend.type = BendType.bend
        bend.value = int(bend_data.get("value", 100))
        if isinstance(bend_data.get("points"), list):
            for pt in bend_data["points"]:
                bend.points.append(
                    BendPoint(
                        position=int(pt.get("position", 0)),
                        value=int(pt.get("value", 0)),
                        vibrato=bool(pt.get("vibrato", False)),
                    )
                )
        effect.bend = bend

    if effects_data.get("harmonic"):
        effect.harmonic = NaturalHarmonic()

    if effects_data.get("letRing"):
        effect.letRing = True

    if effects_data.get("palmMute"):
        effect.palmMute = True

    if effects_data.get("staccato"):
        effect.staccato = True

    if effects_data.get("ghost"):
        effect.ghostNote = True

    if effects_data.get("grace"):
        grace_data = effects_data["grace"]
        grace = GraceEffect()
        grace.fret = int(grace_data.get("fret", 0))
        grace.duration = 1
        grace.velocity = 95
        grace.transition = GraceEffectTransition.slide
        effect.grace = grace

    note.effect = effect


def build_gp5_from_json(
    tab_data: dict, title: str = "Untitled", artist: str = "Unknown"
) -> bytes:
    """Build a GP5 binary from Songsterr's tab JSON structure."""
    song = Song()
    song.title = title
    song.artist = artist
    song.tracks = []
    song.measureHeaders = []

    tracks_data = tab_data.get("tracks", [])
    if not tracks_data:
        raise ValueError("No tracks found in tab data")

    # Determine measure count from the first track
    first_track = tracks_data[0]
    measures_data = first_track.get("measures", [])
    measure_count = len(measures_data)
    if measure_count == 0:
        raise ValueError("No measures found in tab data")

    # Set song tempo
    default_tempo = tab_data.get("tempo", 120)
    song.tempo = default_tempo

    # Build measure headers
    for i in range(measure_count):
        header = MeasureHeader()
        header.number = i + 1
        header.start = 960 * i + 960  # GP uses 960 ticks per quarter

        # Check for time signature in measure data
        if i < len(measures_data):
            m_data = measures_data[i]
            ts = m_data.get("timeSignature")
            if ts:
                num = ts.get("numerator", 4)
                den = ts.get("denominator", 4)
                header.timeSignature = TimeSignature()
                header.timeSignature.numerator = num
                header.timeSignature.denominator.value = den

        song.measureHeaders.append(header)

    # Build tracks
    for track_idx, track_data in enumerate(tracks_data):
        instrument_id = track_data.get("instrumentId", 25)
        is_percussion = track_data.get("isPercussion", False) or instrument_id == 0

        # Tuning / strings
        tuning = track_data.get("tuning")
        string_count = track_data.get("stringCount", 6)
        if tuning and isinstance(tuning, list):
            strings = _build_tuning(tuning)
        else:
            strings = _default_tuning(string_count)

        channel = MidiChannel()
        channel.channel = 9 if is_percussion else track_idx
        channel.effectChannel = 10 if is_percussion else track_idx + 1
        channel.instrument = 0 if is_percussion else min(instrument_id, 127)

        track = Track(
            song,
            number=track_idx + 1,
            name=track_data.get("name", f"Track {track_idx + 1}"),
            channel=channel,
            strings=strings,
            isPercussionTrack=is_percussion,
        )

        # Build measures for this track
        track_measures = track_data.get("measures", [])
        track.measures = []

        for m_idx in range(measure_count):
            header = song.measureHeaders[m_idx]
            measure = Measure(track, header)

            if m_idx < len(track_measures):
                m_data = track_measures[m_idx]
                voices_data = m_data.get("voices", [m_data])

                for v_idx, voice_data in enumerate(voices_data[:2]):
                    if v_idx >= len(measure.voices):
                        break
                    voice = measure.voices[v_idx]
                    voice.beats = []

                    beats_data = voice_data.get("beats", [])
                    for beat_data in beats_data:
                        beat = Beat(voice)
                        dur = Duration()
                        dur_str = beat_data.get("duration", "q")
                        dur.value = _map_duration(dur_str)
                        dur.isDotted = beat_data.get("dotted", False)
                        beat.duration = dur

                        is_rest = beat_data.get("rest", False)
                        if is_rest:
                            beat.status = guitarpro.BeatStatus.rest
                        else:
                            notes_data = beat_data.get("notes", [])
                            for note_data in notes_data:
                                note = Note(beat)
                                note.value = int(note_data.get("fret", 0))
                                note.string = int(note_data.get("string", 1)) + 1
                                note.velocity = int(note_data.get("velocity", 95))

                                tied = note_data.get("tied", False)
                                if tied:
                                    note.type = guitarpro.NoteType.tie

                                _apply_note_effects(note, note_data.get("effects"))
                                beat.notes.append(note)

                        voice.beats.append(beat)
            else:
                # Empty measure — single rest beat
                voice = measure.voices[0]
                voice.beats = []
                beat = Beat(voice)
                beat.status = guitarpro.BeatStatus.rest
                beat.duration = Duration()
                voice.beats.append(beat)

            track.measures.append(measure)

        song.tracks.append(track)

    # Write to GP5
    out = io.BytesIO()
    guitarpro.write(song, out, version=(5, 1, 0))
    return out.getvalue()
