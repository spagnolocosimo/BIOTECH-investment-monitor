#!/usr/bin/env python3
"""Daily investment watchlist, headlines, and manually verified catalyst calendar.

Inputs (beside this script): watchlist.csv and optional catalysts.csv.
Outputs: reports/latest.{html,json} and reports/YYYY-MM-DD.{html,json}.
No trades, predictions, or automatic verification of clinical events.
"""
import csv
import datetime as dt
import html
import json
import pathlib
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / 'reports'
LOCAL_TZ = ZoneInfo('Europe/Amsterdam')
VALID_STATUSES = {'Expected', 'Confirmed', 'Completed', 'Delayed', 'Cancelled'}
VALID_PRECISIONS = {'Exact', 'Month', 'Quarter', 'TBD'}


def esc(value):
    return html.escape(str(value), quote=True)


def safe_url(value):
    url = (value or '').strip()
    parsed = urllib.parse.urlparse(url)
    return url if parsed.scheme in ('https', 'http') and parsed.netloc else ''


def read_watchlist():
    with (ROOT / 'watchlist.csv').open(newline='', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file)
        required = {'ticker', 'company'}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError('watchlist.csv must have ticker and company columns')
        return [row for row in reader if (row.get('ticker') or '').strip()]


def fetch_quote(ticker):
    import yfinance as yf
    frame = yf.Ticker(ticker).history(period='7d', interval='1d', auto_adjust=False)
    frame = frame.dropna(subset=['Close'])
    if len(frame) < 2:
        raise ValueError('Fewer than two daily closing prices returned')
    latest, prior = frame.iloc[-1], frame.iloc[-2]
    price, previous = float(latest['Close']), float(prior['Close'])
    if price <= 0 or previous <= 0:
        raise ValueError('Invalid nonpositive closing price')
    return {'price': round(price, 4), 'previous_close': round(previous, 4),
            'change_pct': round((price / previous - 1) * 100, 2),
            'as_of': frame.index[-1].date().isoformat(), 'currency': 'USD'}


def fetch_news(company, ticker, limit=3):
    # Headlines are unverified search results, not verified clinical events.
    query = urllib.parse.quote(f'"{company}" stock OR {ticker} when:3d')
    url = f'https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en'
    request = urllib.request.Request(
        url, headers={'User-Agent': 'Mozilla/5.0 InvestmentResearchMonitor/1.0'})
    with urllib.request.urlopen(request, timeout=18) as response:
        root = ET.fromstring(response.read())
    return [{'title': item.findtext('title', ''),
             'url': item.findtext('link', ''),
             'published': item.findtext('pubDate', '')}
            for item in root.findall('./channel/item')[:limit]]


def load_catalysts(today=None):
    """Validate manually curated catalysts; never infer an exact date."""
    path = ROOT / 'catalysts.csv'
    if not path.exists():
        print('Warning: catalysts.csv missing; calendar will be empty', file=sys.stderr)
        return []
    today = today or dt.datetime.now(LOCAL_TZ).date()
    required = {'ticker', 'catalyst', 'target_date', 'date_precision',
                'category', 'impact', 'status', 'source_url'}
    catalysts = []
    with path.open(newline='', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file)
        if not required.issubset(reader.fieldnames or []):
            raise ValueError('catalysts.csv missing columns: ' +
                             ', '.join(sorted(required - set(reader.fieldnames or []))))
        for line_number, row in enumerate(reader, start=2):
            item = {key: (value or '').strip() for key, value in row.items() if key}
            item['ticker'] = item['ticker'].upper()
            item['days_remaining'] = None
            item['validation_errors'] = []
            item['source_verified'] = False  # Cannot be determined from a URL alone.
            precision_raw = item['date_precision'].strip()
            precision = 'TBD' if precision_raw.upper() == 'TBD' or not precision_raw else precision_raw.title()
            status = item['status'].title() or 'Expected'
            item['date_precision'], item['status'] = precision, status
            if not item['ticker'] or not item['catalyst']:
                item['validation_errors'].append('Ticker and catalyst are required')
            if precision not in VALID_PRECISIONS:
                item['validation_errors'].append('Unsupported date precision')
            if status not in VALID_STATUSES:
                item['validation_errors'].append('Unsupported status')
            date_string = item['target_date']
            if precision == 'Exact':
                if not date_string:
                    item['validation_errors'].append('Exact date is missing')
                else:
                    try:
                        target = dt.date.fromisoformat(date_string)
                        if target.isoformat() != date_string:
                            raise ValueError('Use YYYY-MM-DD')
                        item['days_remaining'] = (target - today).days
                    except ValueError:
                        item['validation_errors'].append('Invalid exact date; use YYYY-MM-DD')
            elif date_string:
                # For Month/Quarter, the target_date must remain blank: no fake day.
                item['validation_errors'].append('Only Exact precision supports target_date')
            url = item['source_url']
            if url and not safe_url(url):
                item['validation_errors'].append('Invalid source URL')
            if status == 'Confirmed':
                if precision != 'Exact' or item['days_remaining'] is None:
                    item['validation_errors'].append('Confirmed requires an exact date')
                if not safe_url(url):
                    item['validation_errors'].append('Confirmed requires a source URL')
            if item['validation_errors']:
                print(f'Catalyst CSV line {line_number}: ' +
                      '; '.join(item['validation_errors']), file=sys.stderr)
            catalysts.append(item)
    return sorted(catalysts, key=lambda item: (
        item['days_remaining'] is None,
        item['days_remaining'] if item['days_remaining'] is not None else float('inf'),
        item['ticker']))


def get_upcoming_catalysts(catalysts, days=30):
    return sorted((item for item in catalysts
                   if not item['validation_errors']
                   and item['status'] in {'Expected', 'Confirmed'}
                   and item['days_remaining'] is not None
                   and 0 <= item['days_remaining'] <= days),
                  key=lambda item: item['days_remaining'])


def catalyst_timing(item):
    remaining = item['days_remaining']
    if item['validation_errors']:
        return 'Invalid record'
    if remaining is None:
        return item['date_precision'] if item['date_precision'] != 'TBD' else 'Date TBD'
    if item['status'] in {'Cancelled', 'Completed', 'Delayed'}:
        return item['status']
    if remaining < 0:
        return 'Past target date (outcome unverified)'
    if remaining <= 7:
        return 'Imminent (0-7 days)'
    if remaining <= 30:
        return 'Upcoming (8-30 days)'
    return 'Scheduled (>30 days)'


def render_html(data):
    blocks = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Daily Investment Monitor</title><style>'
        'body{font:16px system-ui;max-width:1100px;margin:35px auto;padding:0 20px;color:#1c2937}'
        'table{border-collapse:collapse;width:100%}td,th{padding:10px;border-bottom:1px solid #ddd;text-align:left;vertical-align:top}'
        'th{background:#eef3f9}.up{color:#087a41}.down{color:#b52c36}'
        '.note{color:#586778;font-size:.9em}section{margin-top:30px}a{color:#1264a3}'
        '.scroll{overflow-x:auto}</style></head><body>',
        '<h1>Daily Investment Monitor</h1>',
        f'<p class="note">Generated UTC: {esc(data["generated_utc"])}. '
        'Prices are latest available daily closes, not live quotes.</p>',
        '<h2>Stock prices</h2><div class="scroll"><table><thead><tr>'
        '<th>Ticker</th><th>Company</th><th>Close (USD)</th><th>Daily change</th>'
        '<th>Price date</th><th>Status</th></tr></thead><tbody>'
    ]
    for row in data['stocks']:
        quote = row.get('quote')
        change = quote.get('change_pct') if quote else None
        change_text = f'{change:+.2f}%' if change is not None else 'N/A'
        css = 'up' if change is not None and change >= 0 else 'down'
        blocks.append(
            f'<tr><td>{esc(row["ticker"])}</td><td>{esc(row["company"])}</td>'
            f'<td>{esc(quote["price"] if quote else "N/A")}</td>'
            f'<td class="{css}">{esc(change_text)}</td>'
            f'<td>{esc(quote["as_of"] if quote else "N/A")}</td>'
            f'<td>{esc(row.get("quote_error", "OK"))}</td></tr>')
    blocks.append('</tbody></table></div>')
    upcoming = data['upcoming_catalysts']
    blocks.append(f'<h2>Upcoming catalysts (next 30 days): {len(upcoming)}</h2>')
    if upcoming:
        blocks.append('<ul>')
        for item in upcoming:
            blocks.append(f'<li>{esc(item["ticker"])}: {esc(item["catalyst"])} '
                          f'({esc(item["target_date"])}, {item["days_remaining"]} days; '
                          f'{esc(item["status"])})</li>')
        blocks.append('</ul>')
    else:
        blocks.append('<p>No valid exact-date catalysts within 30 days. '
                      'Undated milestones are not included in alerts.</p>')
    blocks.append('<h2>Catalyst calendar (manually curated)</h2><p class="note">'
                  'Confirmed means the CSV records a confirmed status, not that the script '
                  'independently verified the underlying source. Month/quarter labels are '
                  'not exact dates.</p>')
    blocks.append('<div class="scroll"><table><thead><tr><th>Ticker</th><th>Catalyst</th>'
                  '<th>Target date</th><th>Precision</th><th>Category</th><th>Impact</th>'
                  '<th>Status</th><th>Timing</th><th>Source</th><th>Validation</th>'
                  '</tr></thead><tbody>')
    if not data['catalysts']:
        blocks.append('<tr><td colspan="10">No catalyst records available.</td></tr>')
    for item in data['catalysts']:
        url = safe_url(item.get('source_url'))
        source = f'<a href="{esc(url)}" rel="noopener noreferrer">Source</a>' if url else 'Not provided'
        validation = '; '.join(item['validation_errors']) or 'OK (not independently verified)'
        blocks.append('<tr>' + ''.join(f'<td>{esc(value)}</td>' for value in (
            item['ticker'], item['catalyst'], item['target_date'] or 'TBD',
            item['date_precision'], item['category'], item['impact'], item['status'],
            catalyst_timing(item))) + f'<td>{source}</td><td>{esc(validation)}</td></tr>')
    blocks.append('</tbody></table></div><h2>Company headlines (unverified)</h2>')
    for row in data['stocks']:
        blocks.append(f'<section><h3>{esc(row["ticker"])}: {esc(row["company"])}</h3><ul>')
        if not row['news']:
            blocks.append('<li>No headlines retrieved; this does not mean no developments occurred.</li>')
        for item in row['news']:
            url = safe_url(item['url'])
            if url:
                blocks.append(f'<li><a href="{esc(url)}" rel="noopener noreferrer">'
                              f'{esc(item["title"])}</a> '
                              f'<span class="note">{esc(item["published"])}</span></li>')
        blocks.append('</ul></section>')
    blocks.append('<p class="note">Source: Yahoo Finance data via unofficial yfinance; '
                  'Google News RSS for headlines. Prices and news may be delayed or incomplete. '
                  'Catalysts are manually entered and not automatically verified. '
                  'Verify primary sources before making decisions. No investment recommendations '
                  'or probabilities are generated.</p></body></html>')
    return ''.join(blocks)


def main():
    OUT.mkdir(exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc)
    today = now.astimezone(LOCAL_TZ).date().isoformat()
    catalysts = load_catalysts(today=dt.date.fromisoformat(today))
    rows = []
    for stock in read_watchlist():
        row = dict(stock)
        ticker = row['ticker'].strip().upper()
        row['ticker'] = ticker
        try:
            row['quote'] = fetch_quote(ticker)
            print(f'{ticker}: quote OK ({row["quote"]["as_of"]})')
        except Exception as exc:
            row['quote_error'] = f'{type(exc).__name__}: {exc}'
            print(f'{ticker}: quote unavailable: {exc}', file=sys.stderr)
        try:
            row['news'] = fetch_news(row['company'], ticker)
        except Exception as exc:
            row['news'] = []
            row['news_error'] = f'{type(exc).__name__}: {exc}'
            print(f'{ticker}: news unavailable: {exc}', file=sys.stderr)
        rows.append(row)
    data = {
        'generated_utc': now.isoformat(), 'stocks': rows,
        'catalysts': catalysts,
        'upcoming_catalysts': get_upcoming_catalysts(catalysts),
        'disclaimer': 'Informational research only; catalyst status and sources are not independently verified.'
    }
    json_text = json.dumps(data, indent=2, ensure_ascii=False)
    html_text = render_html(data)
    for stem in ('latest', today):
        (OUT / f'{stem}.json').write_text(json_text, encoding='utf-8')
        (OUT / f'{stem}.html').write_text(html_text, encoding='utf-8')
    print('Created reports/latest.html and reports/latest.json')
    if not any('quote' in row for row in rows):
        print('WARNING: no usable prices retrieved', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
