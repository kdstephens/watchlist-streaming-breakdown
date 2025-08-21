# Watchlist Streaming Breakdown

A Python script to analyze an [IMDb watchlist export](https://help.imdb.com/article/imdb/general-information/how-can-i-export-my-data-to-a-spreadsheet/GWPAZPP3S7K47QKJ), check which titles are currently available on which streaming services, and provide a summary. The idea is to use the titles you want to watch (your IMDb watchlist) to figure out which streaming service you should subscribe to. The script is designed to run from command line. 

Streaming availability is retrieved via the [Watchmode API](https://api.watchmode.com/). To use the script, you will need to [request a free API key](https://api.watchmode.com/requestApiKey). 


---

## Features

- Reads an IMDb watchlist CSV (from the “Export” button on IMDb).
- Checks availability of each title across the major US subscription services + AMC+ (subscription services can be modified)
- Produces three output files:
  - **`services_summary.csv`** — counts of how many titles are available per service.
  - **`services_detailed.csv`** — per-title breakdown of which services carry it, with direct streaming URLs.
  - **`services_by_title.txt`** — human-readable list grouped by service.

---

## Installation

Clone the repo and install requirements:

```bash
git clone https://github.com/YOUR-USERNAME/watchlist-streaming-breakdown.git
cd watchlist-streaming-breakdown
pip install -r requirements.txt
```

---

## Usage

1. [Export your watchlist](https://help.imdb.com/article/imdb/general-information/how-can-i-export-my-data-to-a-spreadsheet/GWPAZPP3S7K47QKJ) from IMDb (it will download as a CSV). 
2. [Get a free API key](https://api.watchmode.com/requestApiKey) from Watchmode. 
3. Run the Script using command line: 

```bash
python watchlist_streaming_breakdown.py \
    --csv /path/to/your_watchlist.csv \
    --api-key YOUR_WATCHMODE_API_KEY \
    --region US \
    --outdir ./watchlist_results
```

---

## Example Output
`services_summary.csv` 

| Service     | Count |
| ----------- | ----- |
| Peacock     | 9     |
| Netflix     | 7     |
| Prime Video | 5     |
| ...         | ...   |


`services_detailed.csv`

| IMDb ID    | Title                  | Service     | URL                                                        |
|------------|------------------------|-------------|------------------------------------------------------------|
| tt15398776 | Oppenheimer            | Peacock     | https://www.peacocktv.com/watch/asset/movies/oppenheimer   |
| tt19356262 | Drive-Away Dolls       | Peacock     | https://www.peacocktv.com/watch/asset/movies/drive-away... |
| tt14849194 | The Holdovers          | Netflix     | https://www.netflix.com/title/tt14849194                   |
| tt5537002  | Killers of the Flower Moon | Apple TV+ | https://tv.apple.com/movie/killers-of-the-flower-moon/...  |
| tt14561712 | La Chimera             | Prime Video | https://www.amazon.com/dp/B0D123XYZ                        |
| ...        | ...                    | ...         | ...                                                        |


`services_by_title.txt`

```markdown
## Peacock (9)
- Oppenheimer (tt15398776)
- Drive-Away Dolls (tt19356262)
- ...

## Netflix (7)
- The Holdovers (tt14849194)
- ...
```

---

## Selecting Streaming Services

By default, this script checks availability on a curated list of major subscription streaming services:

```python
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
```

But Watchmode indexes *200+ streaming services* worldwide — including niche and regional platforms. 

You can easily customize your list by editing `MAJOR_SERVICES` in the script to include any service name supported by Watchmode’s `/v1/sources/` endpoint. 

### About Aliases

Each streaming provider can appear under multiple names in Watchmode’s API (e.g., `Peacock Premium`, `Peacock`, `Peacock via X`). To keep counts correct, these are mapped back to a single canonical name via `SERVICE_ALIASES`.

If you add a new service to `MAJOR_SERVICES`, you should also extend `SERVICE_ALIASES` so that all variants are normalized. You can use `list_watchmode_sources.py` to print out all the name variants for each service and use this to populate the aliases. 