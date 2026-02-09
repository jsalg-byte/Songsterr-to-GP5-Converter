import logging

import httpx
from fastapi import APIRouter, HTTPException, Query

from app.config import settings
from app.models.schemas import SearchResult, SearchResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


@router.get("/search", response_model=SearchResponse)
async def search(q: str = Query(..., min_length=1, description="Search query")):
    """Search Songsterr for songs matching the query."""
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(settings.REQUEST_TIMEOUT),
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        },
    ) as client:
        try:
            resp = await client.get(
                settings.SONGSTERR_SEARCH,
                params={"pattern": q},
            )
            resp.raise_for_status()
        except httpx.HTTPError as e:
            logger.error(f"Songsterr search failed: {e}")
            raise HTTPException(status_code=502, detail="Failed to search Songsterr")

        data = resp.json()
        results = []
        for item in data:
            song_id = item.get("id")
            title = item.get("title", "Unknown")
            artist_obj = item.get("artist")
            artist = artist_obj.get("name", "Unknown") if isinstance(artist_obj, dict) else str(artist_obj or "Unknown")

            # Build a valid Songsterr URL
            slug = f"{artist}-{title}".lower()
            slug = slug.replace(" ", "-").replace("'", "")
            url = f"https://www.songsterr.com/a/wsa/{slug}-tab-s{song_id}"

            results.append(SearchResult(
                song_id=song_id,
                title=title,
                artist=artist,
                url=url,
            ))

        return SearchResponse(results=results)
