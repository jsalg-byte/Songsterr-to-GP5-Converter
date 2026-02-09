from pydantic import BaseModel, field_validator
import re


class ConvertRequest(BaseModel):
    url: str

    @field_validator("url")
    @classmethod
    def validate_songsterr_url(cls, v: str) -> str:
        v = v.strip()
        pattern = r"https?://(?:www\.)?songsterr\.com/a/wsa/.+-tab-s\d+"
        if not re.match(pattern, v):
            raise ValueError(
                "URL must be a valid Songsterr tab URL "
                "(e.g. https://www.songsterr.com/a/wsa/metallica-enter-sandman-tab-s19)"
            )
        return v


class SearchResult(BaseModel):
    song_id: int
    title: str
    artist: str
    url: str


class SearchResponse(BaseModel):
    results: list[SearchResult]


class ErrorResponse(BaseModel):
    detail: str
