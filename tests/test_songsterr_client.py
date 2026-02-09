import json
import pytest
import httpx
import respx

from app.services.songsterr_client import (
    _sanitize_filename,
    _extract_metadata_from_html,
    _extract_state_json,
    _find_cdn_url,
    _find_revision_id,
    fetch_gp5,
)


def test_sanitize_filename():
    assert _sanitize_filename("Artist - Title") == "Artist - Title"
    assert _sanitize_filename('A/B:C*D?"E') == "ABCDE"
    assert _sanitize_filename("...") == "tab"
    assert _sanitize_filename("  hello  ") == "hello"


def test_extract_metadata_from_html():
    html = "<html><head><title>Enter Sandman by Metallica Guitar Tab | Songsterr</title></head></html>"
    title, artist = _extract_metadata_from_html(html)
    assert title == "Enter Sandman"
    assert artist == "Metallica"


def test_extract_metadata_bass_tab():
    html = "<html><head><title>Come As You Are by Nirvana Bass Tab | Songsterr</title></head></html>"
    title, artist = _extract_metadata_from_html(html)
    assert title == "Come As You Are"
    assert artist == "Nirvana"


def test_extract_metadata_fallback():
    html = "<html><head><title>Songsterr</title></head></html>"
    title, artist = _extract_metadata_from_html(html)
    assert title == "Unknown Title"
    assert artist == "Unknown Artist"


def test_extract_state_json():
    state = {"foo": "bar", "tracks": []}
    html = f'<html><script id="state">{json.dumps(state)}</script></html>'
    result = _extract_state_json(html)
    assert result == state


def test_extract_state_json_missing():
    html = "<html><body></body></html>"
    assert _extract_state_json(html) is None


def test_find_cdn_url():
    obj = {
        "data": {
            "nested": {
                "url": "https://d12drcwhcokzqv.cloudfront.net/12345.gp5"
            }
        }
    }
    assert _find_cdn_url(obj) == "https://d12drcwhcokzqv.cloudfront.net/12345.gp5"


def test_find_cdn_url_in_list():
    obj = [{"sources": ["https://d12drcwhcokzqv.cloudfront.net/abc.gpx"]}]
    assert _find_cdn_url(obj) == "https://d12drcwhcokzqv.cloudfront.net/abc.gpx"


def test_find_cdn_url_none():
    assert _find_cdn_url({"url": "https://example.com/file.gp5"}) is None


def test_find_revision_id():
    obj = {"song": {"revisionId": 42}}
    assert _find_revision_id(obj) == 42


def test_find_revision_id_nested():
    obj = {"a": [{"b": {"revisionId": 100}}]}
    assert _find_revision_id(obj) == 100


def test_find_revision_id_none():
    assert _find_revision_id({"foo": "bar"}) is None
