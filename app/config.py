import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT", "30"))
    DOWNLOAD_TIMEOUT: int = int(os.getenv("DOWNLOAD_TIMEOUT", "60"))

    SONGSTERR_BASE = "https://www.songsterr.com"
    SONGSTERR_CDN = "https://d12drcwhcokzqv.cloudfront.net"
    SONGSTERR_SEARCH = f"{SONGSTERR_BASE}/a/ra/songs.json"
    SONGSTERR_REVISION = f"{SONGSTERR_BASE}/api/revision"


settings = Settings()
