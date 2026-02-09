import pytest
from app.services.url_parser import parse_songsterr_url, ParsedSongsterrURL


def test_valid_url_with_www():
    result = parse_songsterr_url(
        "https://www.songsterr.com/a/wsa/metallica-enter-sandman-tab-s19"
    )
    assert result == ParsedSongsterrURL(song_id=19, slug="metallica-enter-sandman")


def test_valid_url_without_www():
    result = parse_songsterr_url(
        "https://songsterr.com/a/wsa/tool-schism-tab-s100"
    )
    assert result == ParsedSongsterrURL(song_id=100, slug="tool-schism")


def test_valid_url_http():
    result = parse_songsterr_url(
        "http://www.songsterr.com/a/wsa/acdc-back-in-black-tab-s42"
    )
    assert result == ParsedSongsterrURL(song_id=42, slug="acdc-back-in-black")


def test_valid_url_with_whitespace():
    result = parse_songsterr_url(
        "  https://www.songsterr.com/a/wsa/nirvana-smells-like-teen-spirit-tab-s55  "
    )
    assert result.song_id == 55


def test_valid_url_large_id():
    result = parse_songsterr_url(
        "https://www.songsterr.com/a/wsa/some-song-tab-s999999"
    )
    assert result.song_id == 999999


def test_invalid_url_not_songsterr():
    with pytest.raises(ValueError, match="Invalid Songsterr URL"):
        parse_songsterr_url("https://example.com/song/123")


def test_invalid_url_missing_tab_s():
    with pytest.raises(ValueError, match="Invalid Songsterr URL"):
        parse_songsterr_url("https://www.songsterr.com/a/wsa/metallica-enter-sandman")


def test_invalid_url_empty():
    with pytest.raises(ValueError, match="Invalid Songsterr URL"):
        parse_songsterr_url("")


def test_invalid_url_no_song_id():
    with pytest.raises(ValueError, match="Invalid Songsterr URL"):
        parse_songsterr_url("https://www.songsterr.com/a/wsa/metallica-tab-s")


def test_invalid_url_random_string():
    with pytest.raises(ValueError, match="Invalid Songsterr URL"):
        parse_songsterr_url("not a url at all")
