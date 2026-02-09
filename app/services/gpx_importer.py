import zipfile
import xml.etree.ElementTree as ET
import io
import logging
from typing import Dict, List, Optional

import guitarpro
from guitarpro.models import (
    Song, Track, Measure, MeasureHeader, Voice, Beat, Note, Duration,
    GuitarString, MidiChannel, TimeSignature, KeySignature, BeatStatus,
    MixTableChange, MixTableItem, BeatEffect, NoteType, TripletFeel
)

logger = logging.getLogger(__name__)

# Map GPX note values to guitarpro duration values
GPX_DURATION_MAP = {
    "Whole": 1,
    "Half": 2,
    "Quarter": 4,
    "Eighth": 8,
    "16th": 16,
    "32nd": 32,
    "64th": 64,
}

class GPXImporter:
    def __init__(self, data: bytes):
        self.data = data
        self.xml_root = None
        
        # Lookups
        self.bars: Dict[int, ET.Element] = {}
        self.voices: Dict[int, ET.Element] = {}
        self.beats: Dict[int, ET.Element] = {}
        self.notes: Dict[int, ET.Element] = {}
        self.rhythms: Dict[int, ET.Element] = {}
        self.tempo_changes: Dict[int, int] = {}
        
        self.song = Song()

    def process(self) -> bytes:
        """Parse the GPX data and return GP5 binary data."""
        self._load_xml()
        self._index_elements()
        self._build_song()
        
        # Final cleanup: ensure all tracks have the same number of measures
        # and all measures have at least one beat.
        m_count = len(self.song.measureHeaders)
        for track in self.song.tracks:
            while len(track.measures) < m_count:
                track.measures.append(Measure(track, self.song.measureHeaders[len(track.measures)]))
            for measure in track.measures:
                if not any(len(v.beats) > 0 for v in measure.voices):
                    v = measure.voices[0]
                    b = Beat(v)
                    b.status = BeatStatus.rest
                    b.duration = Duration(value=4)
                    v.beats.append(b)

        out = io.BytesIO()
        guitarpro.write(self.song, out, version=(5, 1, 0))
        return out.getvalue()

    def _load_xml(self):
        with io.BytesIO(self.data) as f:
            if not zipfile.is_zipfile(f):
                raise ValueError("Not a valid GPX/GP file (not a zip)")
            with zipfile.ZipFile(f) as z:
                try:
                    with z.open("Content/score.gpif") as xml_file:
                        tree = ET.parse(xml_file)
                        self.xml_root = tree.getroot()
                except KeyError:
                    raise ValueError("Content/score.gpif not found in archive")

    def _index_elements(self):
        """Index elements by ID for fast lookup."""
        for name, dict_ref in [
            ("Bars/Bar", self.bars),
            ("Voices/Voice", self.voices),
            ("Beats/Beat", self.beats),
            ("Notes/Note", self.notes),
            ("Rhythms/Rhythm", self.rhythms),
        ]:
            elements = self.xml_root.findall(name)
            for el in elements:
                idx = el.get("id")
                if idx is not None:
                    dict_ref[int(idx)] = el

    def _parse_time_signature(self, text: str) -> TimeSignature:
        ts = TimeSignature()
        try:
            num, den = map(int, text.split('/'))
            ts.numerator = num
            ts.denominator.value = den
        except:
            ts.numerator = 4
            ts.denominator.value = 4
        return ts

    def _build_song(self):
        score = self.xml_root.find("Score")
        if score is not None:
            title = score.find("Title")
            artist = score.find("Artist")
            self.song.title = (title.text or "Untitled").strip() if title is not None else "Untitled"
            self.song.artist = (artist.text or "Unknown Artist").strip() if artist is not None else "Unknown Artist"

        # Tempo extraction
        automations = self.xml_root.findall(".//MasterTrack/Automations/Automation")
        for auto in automations:
            type_el = auto.find("Type")
            if type_el is not None and type_el.text == "Tempo":
                bar_el = auto.find("Bar")
                val_el = auto.find("Value")
                if bar_el is not None and val_el is not None:
                    try:
                        bar_idx = int(bar_el.text)
                        bpm = int(float(val_el.text.split()[0]))
                        self.tempo_changes[bar_idx] = bpm
                        if bar_idx == 0:
                            self.song.tempo = bpm
                    except: pass

        # Measure Headers
        master_bars = self.xml_root.findall("MasterBars/MasterBar")
        self.song.measureHeaders = []
        current_tick = 960
        for i, mb in enumerate(master_bars):
            header = MeasureHeader()
            header.number = i + 1
            header.start = current_tick
            
            time_el = mb.find("Time")
            if time_el is not None and time_el.text:
                header.timeSignature = self._parse_time_signature(time_el.text)
            
            tf_el = mb.find("TripletFeel")
            if tf_el is not None:
                if "8th" in tf_el.text: header.tripletFeel = TripletFeel.eighth
                elif "16th" in tf_el.text: header.tripletFeel = TripletFeel.sixteenth

            ts = header.timeSignature
            current_tick += int((ts.numerator * 4.0 / ts.denominator.value) * 960)
            self.song.measureHeaders.append(header)

        # Tracks
        track_ids_text = self.xml_root.find("MasterTrack/Tracks")
        track_ids = [int(x) for x in track_ids_text.text.split()] if track_ids_text is not None and track_ids_text.text else []
        
        self.song.tracks = []
        for i, tr_id in enumerate(track_ids):
            tr_elem = None
            for te in self.xml_root.findall("Tracks/Track"):
                if int(te.get("id")) == tr_id:
                    tr_elem = te
                    break
            if tr_elem is None: continue

            track = Track(self.song)
            track.number = i + 1
            name_el = tr_elem.find("Name")
            track.name = (name_el.text or f"Track {track.number}").strip() if name_el is not None else f"Track {track.number}"
            
            # Tuning - Critical for string mapping
            tuning_el = tr_elem.find(".//Pitches")
            pitches = [int(x) for x in tuning_el.text.split()] if tuning_el is not None and tuning_el.text else [40, 45, 50, 55, 59, 64]
            track._original_string_count = len(pitches)
            
            # Reverse pitches for GP5 (String 1 = High)
            gp_pitches = list(reversed(pitches))
            track.strings = [GuitarString(number=s_idx+1, value=p) for s_idx, p in enumerate(gp_pitches)]
            
            # Pad to 7 strings if needed for GP5 stability
            while len(track.strings) < 7:
                track.strings.append(GuitarString(number=len(track.strings)+1, value=0))

            # Channel
            track.channel = MidiChannel()
            inst_type = tr_elem.find("InstrumentSet/Type")
            if inst_type is not None and inst_type.text in ("drumKit", "percussion"):
                # track.isPercussionTrack = True
                track.channel.channel = 9
            else:
                track.channel.channel = i if i < 9 else (i + 1 if i < 15 else 15)
            
            self.song.tracks.append(track)

            # Populate Measures
            for mb_idx, mb in enumerate(master_bars):
                measure = track.measures[mb_idx]
                bar_ids_text = mb.find("Bars").text
                if not bar_ids_text: continue
                bar_id_list = [int(x) for x in bar_ids_text.split()]
                if i < len(bar_id_list) and bar_id_list[i] != -1:
                    self._populate_measure(measure, bar_id_list[i])

    def _populate_measure(self, measure: Measure, bar_id: int):
        bar_el = self.bars.get(bar_id)
        if bar_el is None: return
        
        voice_ids = [int(x) for x in bar_el.find("Voices").text.split()] if bar_el.find("Voices") is not None else []
        for v_idx, v_id in enumerate(voice_ids[:2]):
            if v_id == -1: continue
            voice = measure.voices[v_idx]
            self._populate_voice(voice, v_id)
            
            # Apply tempo change to first beat of measure
            # Only apply to the first track to avoid redundancy and potential percussion issues
            mb_idx = measure.header.number - 1
            if v_idx == 0 and measure.track.number == 1 and mb_idx in self.tempo_changes and voice.beats:
                beat = voice.beats[0]
                if beat.effect is None: beat.effect = BeatEffect()
                if beat.effect.mixTableChange is None: beat.effect.mixTableChange = MixTableChange()
                beat.effect.mixTableChange.tempo = MixTableItem(value=self.tempo_changes[mb_idx])

    def _populate_voice(self, voice: Voice, voice_id: int):
        voice_el = self.voices.get(voice_id)
        if not voice_el: return
        beat_ids = [int(x) for x in voice_el.find("Beats").text.split()] if voice_el.find("Beats") is not None else []
        for b_id in beat_ids:
            beat_el = self.beats.get(b_id)
            if not beat_el: continue
            beat = Beat(voice)
            
            # Rhythm
            r_ref = beat_el.find("Rhythm").get("ref")
            r_el = self.rhythms.get(int(r_ref))
            if r_el is not None:
                nv = r_el.find("NoteValue").text
                beat.duration.value = GPX_DURATION_MAP.get(nv, 4)
                if r_el.find("AugmentationDot") is not None: beat.duration.isDotted = True
                tuplet = r_el.find("PrimaryTuplet")
                if tuplet is not None:
                    beat.duration.tuplet.enters = int(tuplet.get("num"))
                    beat.duration.tuplet.times = int(tuplet.get("den"))
            
            # Notes
            n_ids_text = beat_el.find("Notes")
            if n_ids_text is not None and n_ids_text.text:
                used_strings = set()
                for nid in [int(x) for x in n_ids_text.text.split()]:
                    note_el = self.notes.get(nid)
                    if not note_el: continue
                    note = Note(beat)
                    props = note_el.find("Properties")
                    if props is not None:
                        f_el = props.find("Property[@name='Fret']/Fret")
                        if f_el is not None: note.value = max(0, min(99, int(f_el.text)))
                        s_el = props.find("Property[@name='String']/String")
                        if s_el is not None:
                            xml_s_idx = int(float(s_el.text))
                            # Determine string: map to 1..7
                            # If percussion (channel 9), just use next available string to keep notes
                            if voice.measure.track.channel.channel == 9:
                                s_try = 1
                                while s_try in used_strings and s_try < 7:
                                    s_try += 1
                                note.string = s_try
                            else:
                                # Map XML low-to-high index to GP high-to-low string number
                                note.string = max(1, min(7, voice.measure.track._original_string_count - xml_s_idx))
                                
                    beat.notes.append(note)
                    used_strings.add(note.string)
            else:
                # Workaround: Use NoteType.rest to avoid pyguitarpro alignment issues
                note = Note(beat)
                note.type = NoteType.rest
                note.value = 0
                note.string = 1
                beat.notes.append(note)
                beat.status = BeatStatus.normal
            voice.beats.append(beat)