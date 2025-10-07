# Crawler

A small Python tool to crawl company links from a constant URL, parse details from each company page, and write the results to a CSV file.

## Setup

1. Install Python 3.9+.
2. Create and activate a virtual environment.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Optional: create a `.env` with configuration.
   - `BASE_URL`: The constant search URL that contains `div.search-result` blocks.
   - `OUTPUT_CSV`: Output CSV path (default `output.csv` in current folder).
   - `REQUEST_DELAY_MIN_SECONDS` / `REQUEST_DELAY_MAX_SECONDS`: Polite delay range between requests.
   - `MAX_ITEMS`: Limit number of detail pages to crawl (0 = no limit).

## Run

- Using env vars only:
```bash
python -m crawler.cli
```

- Or override via flags:
```bash
python -m crawler.cli --url "https://www.tratencongty.com/your-search-url" --output "output.csv" --max-items 100
```

### Extract digits from an image URL using Gemini

Requires `GEMINI_API_KEY` in environment. Optionally set `GEMINI_MODEL` (default `gemini-1.5-flash`).

```bash
set GEMINI_API_KEY=your_key_here  # Windows PowerShell: $Env:GEMINI_API_KEY="your_key_here"
python -m crawler.cli --image-url "https://example.com/plate-or-invoice.png"
```

This prints only the digit sequence found in the image.

### Transform a CSV in place by extracting digits from image URLs

Put your Gemini credentials in `.env`:

```
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-1.5-flash
HCM_CSV=hcm.csv  # optional default CSV path
```

Run either with a flag or rely on `HCM_CSV`/fallback to `hcm.csv`:

```bash
# Using explicit path
python -m crawler.cli --transform-csv E:\\Workspace\\Crawler\\hcm.csv

# Or if HCM_CSV is set in .env (or hcm.csv exists in cwd)
python -m crawler.cli --transform-csv
```

The tool scans all fields; whenever a cell looks like an image URL (including `data:image/...`), it calls Gemini to extract digits and replaces the cell value with the digit sequence. A backup `<file>.bak` is created.

## What it does

- Fetches the search page and extracts links within `div.search-result`.
- Visits each link and parses `div.jumbotron` into key/value pairs.
- The `<h4>` text is stored as `Company Name`.
- For fields whose value is an `<img>`, stores the image `src` (data URL or absolute URL).
- Writes all rows to a CSV file with a header row derived from collected fields.
- Adds random delays and retry logic to be polite and resilient.
 - New: Can extract digits from an image URL via Gemini when `--image-url` is provided.
