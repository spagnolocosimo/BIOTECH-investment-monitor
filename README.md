# Daily Investment Monitor with Catalyst Calendar

## GitHub installation
1. Create or open your **private personal** GitHub repository.
2. Extract the ZIP and upload its contents into the repository root, preserving `.github/workflows/daily.yml`.
3. Replace the old `monitor.py` with this version; keep `watchlist.csv`, `catalysts.csv`, `requirements.txt`, and `.github/workflows/daily.yml`.
4. Commit the changes. Go to **Actions > Daily Investment Monitor > Run workflow**.
5. Download the run artifact and open `latest.html`. The JSON report is also included.

## Files
- `monitor.py`: prices, news, catalyst validation, upcoming alerts, HTML/JSON output.
- `watchlist.csv`: six starter biotech stocks; edit as needed.
- `catalysts.csv`: manually curated *watch topics*, not verified scheduled events.
- `requirements.txt`: Python dependency.
- `.github/workflows/daily.yml`: weekday scheduled run and artifact upload.

## Catalyst CSV rules
- Columns: `ticker,catalyst,target_date,date_precision,category,impact,status,source_url`.
- `date_precision` is `Exact`, `Month`, `Quarter`, or `TBD`. Leave `target_date` blank unless precision is `Exact`; for an exact date use `YYYY-MM-DD`.
- `status` is `Expected`, `Confirmed`, `Completed`, `Delayed`, or `Cancelled`.
- `Confirmed` requires an exact date and a source URL; this checks completeness **only**, not whether the source actually verifies the claim.
- Upcoming alerts require a valid exact date within 30 days and status `Expected` or `Confirmed`.
- Update source URLs and event statuses manually after checking primary sources. The sample entries have unknown dates.

## Local run
```bash
python -m pip install -r requirements.txt
python monitor.py
```
Then open `reports/latest.html`.

## Notes
- Market data comes from unofficial `yfinance` and may be delayed, unavailable, or subject to provider terms.
- News comes from Google News RSS search and may be irrelevant or incomplete. Headlines do not establish catalyst outcomes.
- GitHub scheduled runs can be delayed. Workflow uses UTC triggers with an Amsterdam local-time guard.
- Reports are private workflow artifacts, not emails or public websites.
- No trades, automatic source verification, or investment recommendations.
