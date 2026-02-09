import io
import guitarpro
from app.services.gp5_builder import build_gp5_from_json


def _make_tab_data(
    title="Test Song",
    tempo=120,
    measures=None,
    tuning=None,
    string_count=6,
    is_percussion=False,
):
    if measures is None:
        measures = [
            {
                "beats": [
                    {
                        "duration": "q",
                        "notes": [{"fret": 5, "string": 0}, {"fret": 7, "string": 1}],
                    },
                    {
                        "duration": "e",
                        "notes": [{"fret": 0, "string": 0}],
                    },
                    {"duration": "q", "rest": True},
                    {
                        "duration": "h",
                        "notes": [{"fret": 12, "string": 2}],
                    },
                ]
            }
        ]
    track = {
        "name": "Lead Guitar",
        "stringCount": string_count,
        "measures": measures,
        "isPercussion": is_percussion,
    }
    if tuning:
        track["tuning"] = tuning
    return {"tempo": tempo, "tracks": [track]}


def test_basic_build_and_roundtrip():
    data = _make_tab_data()
    gp5_bytes = build_gp5_from_json(data, title="Test", artist="Artist")
    assert len(gp5_bytes) > 0

    # Parse it back
    song = guitarpro.parse(io.BytesIO(gp5_bytes))
    assert song.title == "Test"
    assert song.artist == "Artist"
    assert len(song.tracks) == 1
    assert len(song.measureHeaders) == 1


def test_custom_tuning():
    # Drop D tuning
    tuning = [38, 45, 50, 55, 59, 64]  # D2 instead of E2
    data = _make_tab_data(tuning=tuning)
    gp5_bytes = build_gp5_from_json(data)
    song = guitarpro.parse(io.BytesIO(gp5_bytes))
    assert song.tracks[0].strings[0].value == 38


def test_multiple_measures():
    measures = [
        {"beats": [{"duration": "q", "notes": [{"fret": 0, "string": 0}]}]},
        {"beats": [{"duration": "h", "notes": [{"fret": 3, "string": 1}]}]},
        {"beats": [{"duration": "q", "rest": True}]},
    ]
    data = _make_tab_data(measures=measures)
    gp5_bytes = build_gp5_from_json(data)
    song = guitarpro.parse(io.BytesIO(gp5_bytes))
    assert len(song.measureHeaders) == 3


def test_bass_track():
    data = _make_tab_data(string_count=4)
    gp5_bytes = build_gp5_from_json(data)
    song = guitarpro.parse(io.BytesIO(gp5_bytes))
    assert len(song.tracks[0].strings) == 4


def test_note_effects():
    measures = [
        {
            "beats": [
                {
                    "duration": "q",
                    "notes": [
                        {
                            "fret": 5,
                            "string": 0,
                            "effects": {"hammerOn": True, "letRing": True},
                        }
                    ],
                }
            ]
        }
    ]
    data = _make_tab_data(measures=measures)
    gp5_bytes = build_gp5_from_json(data)
    song = guitarpro.parse(io.BytesIO(gp5_bytes))
    note = song.tracks[0].measures[0].voices[0].beats[0].notes[0]
    assert note.effect.hammer is True
    assert note.effect.letRing is True


def test_no_tracks_raises():
    import pytest
    with pytest.raises(ValueError, match="No tracks"):
        build_gp5_from_json({"tracks": []})


def test_no_measures_raises():
    import pytest
    with pytest.raises(ValueError, match="No measures"):
        build_gp5_from_json({"tracks": [{"name": "T", "measures": []}]})
