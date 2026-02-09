import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.models.schemas import ConvertRequest
from app.services.url_parser import parse_songsterr_url
from app.services.songsterr_client import fetch_gp5

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


@router.post("/convert")
async def convert(req: ConvertRequest):
    """Convert a Songsterr URL to a GP5 file download."""
    try:
        parsed = parse_songsterr_url(req.url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        result = await fetch_gp5(parsed.song_id)
    except RuntimeError as e:
        logger.error(f"Conversion failed for song {parsed.song_id}: {e}")
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error for song {parsed.song_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error during conversion")

    return Response(
        content=result.gp5_data,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{result.filename}"',
        },
    )
