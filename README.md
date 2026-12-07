# Daily Investment Monitor (Python + GitHub Actions)

## What it does
- Reads `watchlist.csv` (currently BEAM, CRSP, RXRX, ALNY, BMRN, VRTX).
- Fetches the last two available daily closing prices with `yfinance` and computes the close-to-close change.
- Retrieves up to three recent Google News RSS headlines per company.
- Produces `reports/latest.html`, `reports/latest.json`, and date-stamped copies.
- Uploads reports as **GitHub Actions artifacts**. No email or public website is configured.

## Quick start: GitHub
1. Create a **private** GitHub repository on your personal account, not a company account.
2. Upload the contents of this ZIP, **including** `.github/workflows/daily.yml` (hidden folder).
3. Open repository **Actions** > **Daily Investment Monitor** > **Run workflow**.
4. After completion, open the workflow run and download the `investment-report-...` artifact ZIP.
5. Open `latest.html` locally. Scheduled runs occur weekdays at approximately **08:00 Netherlands time**; GitHub schedules may be delayed.

## Run locally
```bash
python -m pip install -r requirements.txt
python monitor.py
```
Then open `reports/latest.html`.

## Edit watchlist
Edit `watchlist.csv`; keep the header `ticker,company,sector,priority`.

## Limitations / data quality
- `yfinance` is an unofficial Yahoo Finance interface; data can be delayed, corrected, rate-limited, or unavailable. It may require a review of terms for your intended use.
- RSS search results are headlines, not independently verified company announcements. Some headlines may be irrelevant or missing.
- No market caps, valuation models, catalyst calendar, AI analysis, probability forecasts, or email delivery are implemented yet. This is a reliable *first-stage data collector* with visible failures, not a full analyst system.
- Prices are the latest available daily **closes**. At 08:00 in the Netherlands, the latest US close normally belongs to the prior US trading day.
- The workflow exits nonzero when no quotes are available, but still uploads any report artifacts.
- Do not store employer documents, credentials, or proprietary research in this repository.
