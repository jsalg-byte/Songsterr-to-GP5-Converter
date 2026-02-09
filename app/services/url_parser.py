import re
from dataclasses import dataclass


@dataclass
class ParsedSongsterrURL:
    song_id: int
    slug: str


_SONGSTERR_PATTERN = re.compile(
    r"https?://(?:www\.)?songsterr\.com/a/wsa/(.+)-tab-s(\d+)"
)


def parse_songsterr_url(url: str) -> ParsedSongsterrURL:
    """Extract song ID and slug from a Songsterr URL.

    Accepts URLs like:
        https://www.songsterr.com/a/wsa/metallica-enter-sandman-tab-s19
        https://songsterr.com/a/wsa/tool-schism-tab-s100
    """
    url = url.strip()
    match = _SONGSTERR_PATTERN.match(url)
    if not match:
        raise ValueError(f"Invalid Songsterr URL: {url}")
    slug = match.group(1)
    song_id = int(match.group(2))
    return ParsedSongsterrURL(song_id=song_id, slug=slug)
