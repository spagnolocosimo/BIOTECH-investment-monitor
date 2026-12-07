# Biotech Investment Monitor V3

Upload the files to the root of your GitHub repository, preserving `.github/workflows/daily.yml`.

1. In **Settings > Pages**, select **GitHub Actions** as source.
2. In **Actions > Daily Investment Monitor**, click **Run workflow**.
3. Once both jobs succeed, open your GitHub Pages URL.
4. Edit `watchlist.csv` to add companies. Sponsor matching is conservative and may omit subsidiary-sponsored studies.

## Scope and limitations
- Automated: latest daily stock closes, news RSS headlines, ClinicalTrials.gov registry primary and study completion dates, 30-day calendar alerts, HTML/JSON output and GitHub Pages deployment.
- NOT implemented: automated FDA decision dates, clinical readout announcements, SEC filing interpretation, company IR verification, probability models, or automatic historical change detection. These require separate connectors and evidence classification.
- Registry completion dates are **not** guaranteed clinical readout dates. Date precision and estimated/actual status are shown.
- News results are unverified and may contain irrelevant items.
- Data source errors appear in the dashboard; an empty result is not proof that no catalyst exists.
- The site is PUBLIC. Do not include credentials or private notes.
- GitHub schedule can run late. It triggers twice in UTC around DST transitions but only publishes when the local hour is 08.

Run locally: `pip install -r requirements.txt && python monitor.py`.
