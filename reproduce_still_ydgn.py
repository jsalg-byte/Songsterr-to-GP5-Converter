import asyncio
import logging
from app.services.songsterr_client import fetch_gp5
import guitarpro
import io

logging.basicConfig(level=logging.INFO)

async def main():
    song_id = 83115
    try:
        print(f"Fetching {song_id}...")
        result = await fetch_gp5(song_id)
        
        print(f"Success! Size: {len(result.gp5_data)} bytes")
        with open("still_ydgn.gp5", "wb") as f:
            f.write(result.gp5_data)
            
        # Try to parse it back to check for validity
        try:
            s = guitarpro.parse(io.BytesIO(result.gp5_data))
            print(f"Parsed successfully. Tracks: {len(s.tracks)}")
            for t in s.tracks:
                print(f"Track {t.number}: {t.name} Strings: {len(t.strings)}")
        except Exception as e:
            print(f"Parse FAILED: {e}")
            
    except Exception as e:
        print(f"Fetch FAILED: {e}")

if __name__ == "__main__":
    asyncio.run(main())
