#!/usr/bin/env python3
"""
watchlist_streaming_breakdown.py

Read an IMDb watchlist CSV and produce a breakdown of current US streaming availability
(on subscription plans) across the major services + AMC+, using the Watchmode API.

Outputs:
  - services_summary.csv : counts of titles per service
  - services_detailed.csv: title-by-title availability with direct URLs
  - services_by_title.txt: pretty text list grouped by service

Usage:
  python watchlist_streaming_breakdown.py \
      --csv /path/to/your_watchlist.csv \
      --api-key YOUR_WATCHMODE_API_KEY \
      --region US \
      --outdir ./watchlist_results

Get an API key at: https://api.watchmode.com/
"""

import argparse
import csv
import time
# import sys
import requests
from collections import defaultdict, Counter
from pathlib import Path
import os
from dotenv import load_dotenv

# load .env file with API key value. Will not error if .env is missing
load_dotenv()

MAJOR_SERVICES = [
    "Netflix",
    "Hulu",
    "Disney+",
    "Peacock",
    "Max",               # formerly HBO Max
    "Apple TV+",
    "Prime Video",       # Amazon Prime Video
    "Paramount+",
    "AMC+"
]

# Some services appear with name variants. We'll normalize them.
SERVICE_ALIASES = {
    "HBO Max": "Max",
    "Amazon Prime Video": "Prime Video",
    "Amazon Video": "Prime Video",
    "Prime Video": "Prime Video",
    "Apple TV Plus": "Apple TV+",
    "AppleTV+": "Apple TV+",
    "Apple TV+": "Apple TV+",
    "Paramount Plus": "Paramount+",
    "Paramount+": "Paramount+",
    "AMC Plus": "AMC+",
    "AMC+": "AMC+",
    "Peacock Premium": "Peacock",
    "Peacock": "Peacock",
    "Disney Plus": "Disney+",
    "Disney+": "Disney+",
    "Netflix": "Netflix",
    "Hulu": "Hulu",
    "Max": "Max",
}

def normalize_service_name(name: str) -> str:
    name = name.strip()
    return SERVICE_ALIASES.get(name, name)

def fetch_with_retries(url, params=None, headers=None, max_retries=4, backoff=1.5):
    for attempt in range(1, max_retries + 1):
        try:
            r = requests.get(url, params=params, headers=headers, timeout=15)
            if r.status_code == 200:
                try:
                    return r.json()
                except Exception:
                    # Sometimes APIs return non-JSON (e.g., HTML error page)
                    return {"_nonjson": r.text}
            if r.status_code == 429:
                # rate limited: back off and retry
                time.sleep(backoff * attempt)
                continue
            # other status codes: retry a couple of times
            time.sleep(backoff * attempt)
        except requests.RequestException:
            time.sleep(backoff * attempt)
    raise RuntimeError(f"Failed to fetch {url} after {max_retries} attempts.")


def build_source_name_map(api_key: str):
    """Fetch all sources and map id -> normalized name, plus name -> ids."""
    url = "https://api.watchmode.com/v1/sources/"
    data = fetch_with_retries(url, params={"apiKey": api_key})
    id_to_name = {}
    name_to_ids = defaultdict(set)
    for s in data:
        raw_name = s.get("name", "").strip()
        norm = normalize_service_name(raw_name)
        id_to_name[s["id"]] = norm
        name_to_ids[norm].add(s["id"])
    return id_to_name, name_to_ids

def get_title_id_from_imdb(api_key: str, imdb_id: str):
    """Resolve a Watchmode title_id from an IMDb ID."""
    url = "https://api.watchmode.com/v1/search/"
    params = {
        "apiKey": api_key,
        "search_field": "imdb_id",
        "search_value": imdb_id
    }
    data = fetch_with_retries(url, params=params)

    if not data:
        return None

    # Normalize imdb digits (Watchmode often stores without 'tt')
    imdb_digits = imdb_id.replace("tt", "").strip()

    # Response can be a dict (with 'title_results' or 'results') or a list
    if isinstance(data, dict):
        if data.get("_nonjson"):
            return None
        results = data.get("title_results") or data.get("results") or []
    else:
        results = data

    if not isinstance(results, list):
        return None

    # Prefer exact imdb match if present
    for item in results:
        if not isinstance(item, dict):
            continue
        if str(item.get("imdb_id", "")).strip() == imdb_digits:
            return item.get("id")

    # Fallback: first usable result
    for item in results:
        if isinstance(item, dict) and item.get("id") is not None:
            return item.get("id")

    return None


def get_sources_for_title(api_key: str, title_id: int, region="US"):
    """Get streaming sources (subscription) for a title in a region."""
    url = f"https://api.watchmode.com/v1/title/{title_id}/sources/"
    params = {"apiKey": api_key, "regions": region}
    data = fetch_with_retries(url, params=params)

    if isinstance(data, dict) and data.get("_nonjson"):
        return []
    if not isinstance(data, list):
        return []

    # Only subscription sources in the requested region
    return [s for s in data if s.get("region") == region and s.get("type") == "sub"]


def read_imdb_watchlist_csv(path: Path):
    """Read IMDb Export CSV and return list of dicts with 'imdb_id' and 'title'."""
    rows = []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            imdb_id = r.get("Const") or r.get("imdb_id") or ""
            title = r.get("Title") or r.get("title") or ""
            if imdb_id and title:
                rows.append({"imdb_id": imdb_id.strip(), "title": title.strip()})
    return rows

def main():
    parser = argparse.ArgumentParser(description="Break down watchlist by streaming service (US).")
    parser.add_argument("--csv", required=True, help="Path to IMDb watchlist CSV export")
    parser.add_argument(
        "--api-key",
        required=False,
        help="Watchmode API key (or set WATCHMODE_API_KEY in .env)"
    )
    parser.add_argument("--region", default="US", help="Region code (default: US)")
    parser.add_argument("--outdir", default=".", help="Output directory")
   
    args = parser.parse_args()

    api_key = args.api_key or os.getenv("WATCHMODE_API_KEY")
    if not api_key:
        raise RuntimeError(
            "No API key provided. Use --api-key or set WATCHMODE_API_KEY in a .env file."
        )

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    print("Loading IMDb watchlist...")
    watchlist = read_imdb_watchlist_csv(Path(args.csv))
    print(f"Loaded {len(watchlist)} titles.")

    print("Fetching source list and building maps...")
    id_to_name, name_to_ids = build_source_name_map(api_key)

    # Build set of target source IDs for the major services (normalized)
    target_service_names = set(MAJOR_SERVICES)
    # Some services might have multiple source IDs (e.g., Peacock vs Peacock Premium)
    target_source_ids = set()
    for svc in target_service_names:
        ids = name_to_ids.get(svc, set())
        target_source_ids.update(ids)

    # If some of our major services weren't found by exact normalized name, try a fuzzy fallback
    # (e.g., "AMC+ on Apple Channels" might be a separate source name in Watchmode).
    # We'll include any source whose normalized name *contains* our target service names.
    for raw_id, norm in id_to_name.items():
        for target in target_service_names:
            if target.lower() in norm.lower():
                target_source_ids.add(raw_id)

    services_for_title = defaultdict(set)  # imdb_id -> set of normalized service names
    titles_for_service = defaultdict(set)  # service_name -> set of title strings
    # first URL we saw for each (imdb_id, service) pair
    pair_first_url = {}  # key: (imdb_id, service) -> url

    # Walk all titles
    print("Resolving titles and fetching sources...")
    for idx, row in enumerate(watchlist, start=1):
        imdb_id = row["imdb_id"]
        title = row["title"]
        try:
            title_id = get_title_id_from_imdb(api_key, imdb_id)
            if not title_id:
                print(f"[{idx}/{len(watchlist)}] {title} ({imdb_id}): no Watchmode match")
                continue

            sources = get_sources_for_title(api_key, title_id, region=args.region)
            matched = False
            for s in sources:
                src_id = s.get("source_id")
                name = id_to_name.get(src_id)
                url = s.get("web_url") or s.get("ios_url") or s.get("android_url") or ""
                if not name:
                    continue

                norm = normalize_service_name(name)
                if src_id in target_source_ids or norm in target_service_names:
                    pair = (imdb_id, norm)
                    # record only once per (title, service)
                    if pair not in pair_first_url:
                        pair_first_url[pair] = url  # keep the first URL we see
                    services_for_title[imdb_id].add(norm)
                    titles_for_service[norm].add(f"{title} ({imdb_id})")
                    matched = True


            if not matched:
                print(f"[{idx}/{len(watchlist)}] {title}: no major-subscription availability found.")
            else:
                # slight delay to be polite
                time.sleep(0.15)

        except Exception as e:
            print(f"[{idx}/{len(watchlist)}] ERROR processing {title} ({imdb_id}): {e}")
            continue

    # Summaries
    counts = {svc: len(titles) for svc, titles in titles_for_service.items()}
    counts_sorted = dict(sorted(counts.items(), key=lambda kv: kv[1], reverse=True))

    # Write CSV: services_summary.csv
    summary_csv = outdir / "services_summary.csv"
    with summary_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Service", "Count"])
        for svc, cnt in counts_sorted.items():
            w.writerow([svc, cnt])

    # Write CSV: services_detailed.csv
    detailed_csv = outdir / "services_detailed.csv"
    with detailed_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["IMDb ID", "Title", "Service", "URL"])
        imdb_to_title = {r["imdb_id"]: r["title"] for r in watchlist}
        # pair_first_url contains exactly one URL per (imdb_id, service)
        for (imdb_id, svc_name), url in sorted(pair_first_url.items()):
            w.writerow([imdb_id, imdb_to_title.get(imdb_id, ""), svc_name, url])

    # Also write a pretty TXT grouped by service
    grouped_txt = outdir / "services_by_title.txt"
    with grouped_txt.open("w", encoding="utf-8") as f:
        for svc, titles in sorted(titles_for_service.items(), key=lambda kv: len(kv[1]), reverse=True):
            f.write(f"## {svc} ({len(titles)})\n")
            for t in sorted(titles):
                f.write(f"- {t}\n")
            f.write("\n")

    print("\nDone! Created:")
    print(f"  - {summary_csv}")
    print(f"  - {detailed_csv}")
    print(f"  - {grouped_txt}")
    print("\nTip: Open services_summary.csv for a quick count by service.")
    
if __name__ == "__main__":
    main()
