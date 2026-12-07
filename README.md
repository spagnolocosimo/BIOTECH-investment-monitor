# V3.1 interactive dashboard upgrade

This is a **two-file upgrade** to your already-working V3 repository. Do not delete your existing `monitor.py`, `watchlist.csv`, or `requirements.txt`.

1. Upload `dashboard.py` to the repository root.
2. Replace `.github/workflows/daily.yml` with the version in this package (preserve the directory structure).
3. Commit changes, then go to **Actions > Daily Investment Monitor > Run workflow**.
4. After `monitor` and `deploy` succeed, refresh your existing GitHub Pages URL.

The new dashboard defaults to 2027, filters by company and 30/60/90-day windows, and hides the full trial list behind an expandable section. No new Python dependencies are required.

**Data quality:** Trial completion dates are registry milestones, not clinical readout/FDA dates. Phase is not shown because V3 does not supply it. The collector's existing limitations remain. The site is public.
