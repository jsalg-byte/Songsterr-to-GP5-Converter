Product Requirements Document (PRD): Songsterr to GP5 Converter
1. Executive Summary

The Songsterr to GP5 Converter is a web-based (or desktop) utility designed to allow musicians, guitarists, and bassists to extract tablature data from Songsterr and download it as a Guitar Pro 5 (.gp5) file. This solves the interoperability issue between the cloud-based Songsterr platform and the legacy (but widely used) Guitar Pro 5 desktop software.
2. Problem Statement

    The Problem: Songsterr is an excellent browser-based tab player, but many musicians prefer using offline software like Guitar Pro 5 for editing, practicing with specific sound banks, or archiving tabs locally. Songsterr does not natively offer a "Download as .gp5" button for all users or on all tracks, locking data into their web ecosystem.

    The Solution: An app that parses the data from a public Songsterr URL and reconstructs it into a valid binary .gp5 file.

3. Objectives & Goals

    Simplicity: The user needs to perform only two actions: paste URL and click Download.

    Accuracy: The converted file must retain the correct notes, rhythms, tuning, time signatures, and instrument tracks.

    Speed: Conversion should happen in under 5 seconds.

    Accessibility: The tool should be free to use (initially) and accessible via a web browser.

4. Target Audience

    Guitar/Bass Players: Who use Guitar Pro 5 or 6 (which reads .gp5) for practice.

    Music Teachers: Who need to print tabs or edit them for students using legacy software.

    Archivists: Users who want to keep local backups of their favorite tabs.

5. Key Features
5.1 Core Functionality

    URL Parsing: Validates that the input is a legitimate Songsterr URL.

    Data Extraction: Scrapes/fetches the underlying JSON or XML data that powers the Songsterr player.

    GP5 Encoding: Maps the Songsterr data structures (tracks, measures, beats, notes, effects) to the proprietary Guitar Pro 5 binary format.

    File Download: Automatically triggers a download of the generated file with the song title as the filename.

5.2 Nice-to-Have (V2)

    Batch Conversion: Paste a list of URLs to download a ZIP file.

    Revision Selection: Allow users to choose which revision of the tab to download if multiple exist.

    Format Options: Option to export as .gpx (Guitar Pro 6) or .xml (MusicXML) in addition to .gp5.

6. Functional Requirements
6.1 User Interface (UI)
Element	Description
Input Field	A text box explicitly asking for "Songsterr URL".
Convert Button	A primary CTA button labeled "Convert to GP5".
Status Indicator	A loading spinner or progress bar during processing.
Error Messages	Clear feedback for "Invalid URL," "Song not found," or "Server Error."
Download Link	Appears upon successful conversion.
6.2 Data Processing

    Input: The system receives a string (URL).

    Validation: Regex check for ^https?://(www\.)?songsterr\.com/a/wsa/.*.

    Fetch: The backend requests the Songsterr page.

    Extraction: The system locates the script tag or API endpoint containing the songId or the raw tab data (often stored in a serialized format or extracted via an internal API call).

    Conversion Logic:

        Map Songsterr "Tracks" to GP "Tracks".

        Map Songsterr "Tunings" to GP "Tunings".

        Map Note events (fret, string, duration) to GP binary structs.

    Output: A binary stream with MIME type application/x-guitar-pro or application/octet-stream.

7. Technical Considerations
7.1 Tech Stack Recommendation

    Frontend: React or Vue.js (for a responsive, single-page app).

    Backend: Python or Node.js.

        Python Recommendation: Python has a robust library called PyGuitarPro which can write .gp5 files. This significantly reduces development time compared to writing a binary encoder from scratch.

    Hosting: Vercel (Frontend) + AWS Lambda/Heroku (Backend).

7.2 API & Scraping Strategy

    Note: Songsterr does not have a public API. The app will likely need to act as a "scraper."

    Mechanism: Most Songsterr pages load a JSON object in the initial HTML or fetch a .gpx or .xml file asynchronously. The app needs to intercept this source file.

        Risk: Songsterr may change their DOM structure or obfuscate data, requiring maintenance updates.

7.3 The "GP5" Binary Format

    The .gp5 format is a binary format, not text-based.

    Key Challenge: You must write bytes exactly as the Guitar Pro 5 spec expects (headers, version strings, compression).

    Dependency: Use an open-source library like PyGuitarPro (Python) or alphatab (JS/TS) to handle the binary writing.

8. User Flow

    Start: User opens the web app.

    Action: User copies a URL from Songsterr (e.g., https://www.songsterr.com/a/wsa/metallica-enter-sandman-tab-s19).

    Input: User pastes URL into the converter box.

    Process: User clicks "Convert".

    System:

        Validates URL.

        Fetches tab data.

        Converts data to GP5 object.

        Writes binary file.

    Result: Browser prompts user to save Metallica - Enter Sandman.gp5.

9. Non-Functional Requirements

    Performance: The parsing and conversion must handle complex songs (multiple tracks, tempo changes) without timing out (Target: < 5s).

    Reliability: Must handle edge cases (e.g., songs with only drum tracks, songs with custom tunings) gracefully without crashing.

    Legal/Ethical: The site should include a disclaimer that this tool is for educational/archival purposes and users should support the original transcriptionists.

10. Roadmap

    Phase 1 (MVP): Single URL input, Python backend using PyGuitarPro, direct download.

    Phase 2: UI Polish, "Recent Conversions" list, Error reporting mechanism.

    Phase 3: Browser Extension (Chrome/Firefox) that adds a "Download GP5" button directly onto the Songsterr interface.
