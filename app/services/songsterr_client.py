import io
import json
import re
import logging
import asyncio
from dataclasses import dataclass
from typing import Optional

import httpx
import guitarpro
from bs4 import BeautifulSoup

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class ConversionResult:
    gp5_data: bytes
    title: str
    artist: str
    filename: str


def _sanitize_filename(name: str) -> str:
    """Remove filesystem-unsafe characters from filename."""
    unsafe = r'[<>:"/\\|?*]'
    cleaned = re.sub(unsafe, "", name)
    cleaned = cleaned.strip(". ")
    return cleaned or "tab"


def _normalize_to_gp5(data: bytes) -> bytes:
    """Parse any Guitar Pro format and re-write as GP5."""
    # Check for Zip (PK..) which indicates GP (.gp) or GPX (.gpx)
    if data.startswith(b"PK"):
        try:
            from app.services.gpx_importer import GPXImporter
            importer = GPXImporter(data)
            return importer.process()
        except Exception as e:
            logger.error(f"Failed to import GPX/GP file: {e}", exc_info=True)
            # If it's a zip but importer failed, standard parse will definitely fail too.
            # We should probably raise here to avoid confusing "unsupported version" errors.
            raise ValueError(f"Failed to process modern Guitar Pro file: {e}") from e

    buf = io.BytesIO(data)
    try:
        song = guitarpro.parse(buf)
    except Exception as e:
        raise ValueError(f"Failed to parse Guitar Pro data: {e}") from e

    out = io.BytesIO()
    guitarpro.write(song, out, version=(5, 1, 0))
    return out.getvalue()


def _extract_metadata_from_html(html: str) -> tuple[str, str]:
    """Extract title and artist from page HTML."""
    soup = BeautifulSoup(html, "html.parser")

    # Try <title> tag: "Song Title by Artist Tab | Songsterr"
    title_tag = soup.find("title")
    if title_tag and title_tag.string:
        text = title_tag.string.strip()
        # Pattern: "Title by Artist ... Tab"
        m = re.match(r"^(.+?)\s+by\s+(.+?)\s+(?:Guitar |Bass |Drum )?Tab", text, re.IGNORECASE)
        if m:
            return m.group(1).strip(), m.group(2).strip()

    return "Unknown Title", "Unknown Artist"


def _extract_state_json(html: str) -> Optional[dict]:
    """Extract the JSON from <script id="state"> tag."""
    soup = BeautifulSoup(html, "html.parser")
    script = soup.find("script", id="state")
    if not script or not script.string:
        return None
    try:
        return json.loads(script.string)
    except json.JSONDecodeError:
        return None


def _find_cdn_url(obj, depth: int = 0) -> Optional[str]:
    """Recursively search JSON for a CloudFront CDN URL."""
    if depth > 20:
        return None
    if isinstance(obj, str):
        if "d12drcwhcokzqv.cloudfront.net" in obj and obj.endswith(
            (".gp5", ".gp4", ".gp3", ".gpx", ".gp")
        ):
            return obj
    elif isinstance(obj, dict):
        for v in obj.values():
            result = _find_cdn_url(v, depth + 1)
            if result:
                return result
    elif isinstance(obj, list):
        for item in obj:
            result = _find_cdn_url(item, depth + 1)
            if result:
                return result
    return None


def _find_revision_id(obj, depth: int = 0) -> Optional[int]:
    """Recursively search JSON for revisionId."""
    if depth > 20:
        return None
    if isinstance(obj, dict):
        if "revisionId" in obj:
            try:
                return int(obj["revisionId"])
            except (ValueError, TypeError):
                pass
        for v in obj.values():
            result = _find_revision_id(v, depth + 1)
            if result:
                return result
    elif isinstance(obj, list):
        for item in obj:
            result = _find_revision_id(item, depth + 1)
            if result:
                return result
    return None


def _extract_tab_data(state: dict) -> Optional[dict]:
    """Extract the tab/song data from state JSON for Strategy C fallback."""

    def _search(obj, depth=0):
        if depth > 20:
            return None
        if isinstance(obj, dict):
            # Look for objects that have track-like structure
            if "tracks" in obj and isinstance(obj["tracks"], list):
                return obj
            for v in obj.values():
                result = _search(v, depth + 1)
                if result:
                    return result
        elif isinstance(obj, list):
            for item in obj:
                result = _search(item, depth + 1)
                if result:
                    return result
        return None

    return _search(state)


async def fetch_gp5(song_id: int) -> ConversionResult:
    """Fetch a GP5 file for the given Songsterr song ID using a 3-strategy cascade."""
    errors = []

    async with httpx.AsyncClient(
        follow_redirects=True,
        timeout=httpx.Timeout(settings.REQUEST_TIMEOUT),
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        },
    ) as client:
        # Fetch the Songsterr page
        page_url = f"{settings.SONGSTERR_BASE}/a/wa/song?id={song_id}"
        logger.info(f"Fetching Songsterr page: {page_url}")
        
        resp = None
        for attempt in range(3):
            try:
                resp = await client.get(page_url)
                resp.raise_for_status()
                break
            except httpx.HTTPError as e:
                if attempt == 2:
                    error_msg = f"{type(e).__name__}"
                    if str(e):
                        error_msg += f": {e}"
                    raise RuntimeError(f"Failed to fetch Songsterr page for song {song_id} after {attempt+1} attempts ({error_msg})") from e
                logger.warning(f"Fetch attempt {attempt+1} failed, retrying... ({e})")
                await asyncio.sleep(1)

        html = resp.text
        title, artist = _extract_metadata_from_html(html)
        state = _extract_state_json(html)

        # Strategy A: Find CDN URL in state JSON
        if state:
            cdn_url = _find_cdn_url(state)
            if cdn_url:
                logger.info(f"Strategy A: Found CDN URL: {cdn_url}")
                try:
                    dl_resp = await client.get(
                        cdn_url,
                        timeout=httpx.Timeout(settings.DOWNLOAD_TIMEOUT),
                    )
                    dl_resp.raise_for_status()
                    gp5_data = _normalize_to_gp5(dl_resp.content)
                    filename = _sanitize_filename(f"{artist} - {title}") + ".gp5"
                    return ConversionResult(
                        gp5_data=gp5_data, title=title, artist=artist, filename=filename
                    )
                except Exception as e:
                    errors.append(f"Strategy A failed: {e}")
                    logger.warning(f"Strategy A failed: {e}")

        # Strategy B: Extract revisionId → call revision API → get attachmentUrl
        revision_id = _find_revision_id(state) if state else None

        # Also try regex on HTML if not found in state
        if not revision_id:
            m = re.search(r'"revisionId"\s*:\s*(\d+)', html)
            if m:
                revision_id = int(m.group(1))

        if revision_id:
            logger.info(f"Strategy B: Found revisionId: {revision_id}")
            try:
                rev_url = f"{settings.SONGSTERR_REVISION}/{revision_id}"
                rev_resp = await client.get(rev_url)
                rev_resp.raise_for_status()
                rev_data = rev_resp.json()

                attachment_url = rev_data.get("attachmentUrl") or rev_data.get("source")
                if attachment_url:
                    if attachment_url.startswith("//"):
                        attachment_url = "https:" + attachment_url
                    elif attachment_url.startswith("/"):
                        attachment_url = settings.SONGSTERR_BASE + attachment_url

                    dl_resp = await client.get(
                        attachment_url,
                        timeout=httpx.Timeout(settings.DOWNLOAD_TIMEOUT),
                    )
                    dl_resp.raise_for_status()
                    gp5_data = _normalize_to_gp5(dl_resp.content)
                    filename = _sanitize_filename(f"{artist} - {title}") + ".gp5"
                    return ConversionResult(
                        gp5_data=gp5_data, title=title, artist=artist, filename=filename
                    )
                else:
                    errors.append("Strategy B: No attachmentUrl in revision data")
            except Exception as e:
                errors.append(f"Strategy B failed: {e}")
                logger.warning(f"Strategy B failed: {e}")

        # Strategy C: Build GP5 from tab JSON data
        if state:
            tab_data = _extract_tab_data(state)
            if tab_data:
                logger.info("Strategy C: Building GP5 from tab JSON data")
                try:
                    from app.services.gp5_builder import build_gp5_from_json

                    gp5_data = build_gp5_from_json(tab_data, title=title, artist=artist)
                    filename = _sanitize_filename(f"{artist} - {title}") + ".gp5"
                    return ConversionResult(
                        gp5_data=gp5_data, title=title, artist=artist, filename=filename
                    )
                except Exception as e:
                    errors.append(f"Strategy C failed: {e}")
                    logger.warning(f"Strategy C failed: {e}")

        error_summary = "; ".join(errors) if errors else "No download strategies succeeded"
        raise RuntimeError(
            f"Could not download GP5 for song {song_id}. {error_summary}"
        )
