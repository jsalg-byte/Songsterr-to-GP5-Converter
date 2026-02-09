# Songsterr to GP5 Converter

A FastAPI-based utility that extracts tablature data from Songsterr and converts it into Guitar Pro 5 (.gp5) files.

## Features

- **High Success Rate**: Implements a 3-strategy fallback mechanism to retrieve tab data, including support for modern Songsterr 2.0 (`.gp`) file extraction and conversion.
- **Accurate Conversion**: Maps notes, rhythms, tunings, and effects (slides, hammer-ons, etc.) to the binary GP5 format.
- **Web Interface**: Retro XP-styled interface for converting URLs.
- **REST API**: Programmatic access for conversion.

## Tech Stack

- **Backend**: Python 3.9+, FastAPI
- **Library**: [PyGuitarPro](https://github.com/peria/pyguitarpro) for binary GP5 encoding.
- **Scraping**: BeautifulSoup4 & HTTPX.
- **UI**: [XP.css](https://botoxparty.github.io/XP.css/) for that nostalgic Windows XP aesthetic.
- **Testing**: Pytest with Respx for API mocking.

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd gp5_convert
   ```

2. **Set up a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Running the App
Start the server using the provided `run.py` script:
```bash
python run.py
```
The app will be available at `http://localhost:8000`.

### API Endpoints
- `GET /`: Serves the web interface.
- `GET /api/convert?url=<songsterr_url>`: Returns the `.gp5` file as a binary stream.

## How it Works

The converter uses a **Multi-Strategy Cascade** to ensure you get your file:

1.  **Strategy A (CDN Link)**: Attempts to find a direct link to an existing `.gp5` or `.gpx` file hosted on Songsterr's CloudFront CDN.
2.  **Strategy B (Revision API)**: Queries Songsterr's internal Revision API to find the latest source file. If the file is a modern `.gp` (zip/xml) archive, it is automatically parsed and converted to `.gp5`.
3.  **Strategy C (Manual Reconstruction)**: As a final fallback, it scrapes the raw JSON data that powers the Songsterr web player and manually rebuilds a Guitar Pro file note-by-note using `PyGuitarPro`.

## Testing

Run the test suite to ensure everything is configured correctly:
```bash
pytest
```

## Disclaimer

This tool is intended for educational and archival purposes. Please support transcriptionists and artists. This project is not affiliated with Songsterr.