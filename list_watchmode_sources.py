import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("WATCHMODE_API_KEY")
REGION = os.getenv("WATCHMODE_REGION", "US")  # optional, defaults to US
ONLY_SUB = os.getenv("WATCHMODE_ONLY_SUB", "1")  # "1" or "0"

def list_watchmode_sources(api_key: str, region: str | None = "US", only_sub: bool = True):
    url = "https://api.watchmode.com/v1/sources/"
    params = {"apiKey": api_key}
    if region:
        params["regions"] = region

    r = requests.get(url, params=params, timeout=15)
    r.raise_for_status()
    data = r.json()

    # Optional filter: subscription-only
    if only_sub:
        data = [s for s in data if s.get("type") == "sub"]

    # Sort by display name
    data.sort(key=lambda s: (s.get("name") or "").lower())

    for s in data:
        sid = s.get("id")
        name = s.get("name", "?")
        stype = s.get("type", "?")  # e.g., "sub", "rent", "buy", "free"
        sregion = s.get("region")   # may be missing
        region_str = f", region={sregion}" if sregion else ""
        print(f"{sid:>3}  {name}  (type={stype}{region_str})")

if __name__ == "__main__":
    if not API_KEY:
        raise RuntimeError("WATCHMODE_API_KEY not set. Put it in your .env or export it in your shell.")
    list_watchmode_sources(
        API_KEY,
        region=REGION,
        only_sub=(ONLY_SUB == "1"),
    )