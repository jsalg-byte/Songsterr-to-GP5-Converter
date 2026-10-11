# Songsterr to GP5 Converter

> Tablature extraction and conversion utility that reconstructs Songsterr web tabs into Guitar Pro 5 (`.gp5`) files.

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&style=flat-square)](https://www.python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&style=flat-square)](https://fastapi.tiangolo.com)
[![PyGuitarPro](https://img.shields.io/badge/PyGuitarPro-0.9+-orange?style=flat-square)](https://github.com/peria/pyguitarpro)
[![UI](https://img.shields.io/badge/UI-XP.css-008080?style=flat-square)](https://botoxparty.github.io/XP.css/)
[![License](https://img.shields.io/badge/License-MIT-lightgrey?style=flat-square)](LICENSE)

The Songsterr to GP5 Converter extracts interactive guitar, bass, and drum tablature from Songsterr URLs and converts them into standard binary Guitar Pro 5 (`.gp5`) files. This bridges modern web-only tab players with offline desktop software, DAW tablature imports, and practice suites (Guitar Pro 5/6/7/8, TuxGuitar, and MuseScore).

---

## Retro XP Converter Interface

![Songsterr to GP5 Converter Windows XP Web UI](docs/screenshots/xp_converter_ui.png)
*Nostalgic Windows XP styled converter interface running via FastAPI static mount.*

---

## Input / Output Example

### Input
- **Target URL**: `https://www.songsterr.com/a/wsa/led-zeppelin-stairway-to-heaven-tab-s27`
- **Supported Formats**: Modern Songsterr web player revisions, Songsterr 2.0 XML/GP archives, and legacy CDN assets.

### Output
- **File Generated**: `Led Zeppelin - Stairway to Heaven.gp5` (`application/x-guitar-pro`)
- **Extracted Tracks**: Acoustic Guitar (Standard E), 12-String Guitar, Electric Guitar (Solo), Electric Bass, Drum Kit.
- **Embedded Metadata**: Time signatures (4/4, 2/4), tempo automation (72–82 BPM), track instrument assignments, custom tunings, and rehearsal markers.

---

## Multi-Strategy Extraction Cascade

Songsterr tabs vary across different revisions, encoding formats, and internal CDN distributions. The backend uses a resilient 3-tier cascade:

```mermaid
flowchart TD
    Start["User provides Songsterr URL"] --> Parse["URL Parser (Extract Song ID & Slug)"]
    Parse --> StratA{"Strategy A:<br/>CloudFront CDN Link"}

    StratA -- Found .gp5 / .gpx --> StreamA["Validate & Stream Binary File"]
    StratA -- Missing / Blocked --> StratB{"Strategy B:<br/>Revision API (.gp zip)"}

    StratB -- .gp Archive (score.gpif XML) --> GpxParser["GPX Importer<br/>(Extract XML AST & Map to PyGuitarPro)"]
    GpxParser --> EncodeGP5["PyGuitarPro Binary GP5 Encoder"]
    
    StratB -- No GP Archive --> StratC{"Strategy C:<br/>Web Player Data Scrape"}
    StratC -- Player JSON Found --> Reconstruct["Reconstruction Engine<br/>(Measure-by-measure note mapping)"]
    Reconstruct --> EncodeGP5

    StratC -- Failed --> Err["Return Descriptive Error State"]
    EncodeGP5 --> StreamOut["Download .gp5 Stream"]
    StreamA --> StreamOut
```

### 1. Strategy A: Direct CloudFront CDN Match
Queries public CloudFront distribution routes for pre-existing legacy `.gp5` or `.gpx` uploads associated with the song ID.

### 2. Strategy B: Revision API & GPX XML Decomposition
Queries Songsterr's internal revision endpoints to locate the latest revision payload. Modern Songsterr 2.0 tracks use `.gp` files (ZIP archives containing compressed XML `score.gpif`). `gpx_importer.py` extracts the schema tree, parses measure rhythms, tunings, and multi-track headers, and converts the XML node tree into PyGuitarPro data structures.

### 3. Strategy C: Web Player JSON Reconstruction
When direct archives are unavailable, the crawler scrapes the serialized JSON state powering the Songsterr HTML5 audio player. `gp5_builder.py` reconstructs measures from scratch:
- **Tracks & Tuning**: Maps string counts, chromatic pitch tunings, and MIDI program numbers.
- **Rhythm & Timing**: Maps measure headers, time signatures, tempo changes, triplets, and rest beats.
- **Notes & Articulations**: Maps frets, strings, tied notes, slides, hammer-ons/pull-offs, bends, and vibrato.

---

## REST API Reference

The service exposes programmatic endpoints for headless automation:

### Convert Songsterr URL

```http
GET /api/convert?url=https://www.songsterr.com/a/wsa/artist-song-tab-s12345
```

**Parameters:**
- `url` (string, required): Full Songsterr tab URL.

**Response:**
- `200 OK`: Binary stream (`application/x-guitar-pro`) with `Content-Disposition: attachment; filename="Artist - Song.gp5"`.
- `400 Bad Request`: Invalid or malformed Songsterr URL.
- `404 Not Found`: Song or tablature data could not be retrieved across all three strategies.

---

## Installation & Local Development

### Prerequisites

- Python 3.9+
- `pip` and virtual environment support

### 1. Clone & Setup Environment

```sh
git clone https://github.com/jsalg-byte/Songsterr-to-GP5-Converter.git
cd Songsterr-to-GP5-Converter

python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### 2. Start Application Server

```sh
python run.py
```

The server binds to `http://localhost:8000` with the XP web interface served at `/`.

---

## Testing & Quality Checks

The automated test suite uses `respx` to mock external Songsterr network calls and validates builder encoding against binary fixtures:

```sh
# Run test suite
pytest

# Compile and validate syntax
python3 -m py_compile app/services/*.py app/routers/*.py app/*.py
```

---

## Known Conversion Limitations

- **Complex Pitch Bends**: Extreme multi-point microtonal bends may be simplified to standard half/whole step bends due to GP5 binary format constraints.
- **Vocal Tracks**: Vocal melody lines transcribed as text-only notes without pitch are omitted from instrumental GP5 tracks.
- **Custom Tunings**: Non-standard microtonal or extended-range instruments (>8 strings) are clamped to the nearest standard Guitar Pro 5 instrument definition.

---

## Disclaimer & Fair Use Attribution

This utility is intended for personal practice, educational study, and fair-use tablature archiving. All musical transcriptions remain the property of their respective creators and copyright owners. This project is open-source and is not affiliated with, endorsed by, or sponsored by Songsterr.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.