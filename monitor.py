#!/usr/bin/env python3
"""Daily investment watchlist monitor. Research only, no trade execution."""
import csv, datetime as dt, html, json, os, pathlib, sys, urllib.parse, urllib.request, xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / 'reports'
OUT.mkdir(exist_ok=True)


def read_watchlist():
    with (ROOT / 'watchlist.csv').open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def fetch_quote(ticker):
    import yfinance as yf
    frame = yf.Ticker(ticker).history(period='7d', interval='1d', auto_adjust=False)
    frame = frame.dropna(subset=['Close'])
    if len(frame) < 2:
        raise ValueError('Fewer than two daily closing prices returned')
    latest, prior = frame.iloc[-1], frame.iloc[-2]
    date = frame.index[-1].date().isoformat()
    price, previous = float(latest['Close']), float(prior['Close'])
    return {'price': round(price, 4), 'previous_close': round(previous, 4),
            'change_pct': round((price / previous - 1) * 100, 2) if previous else None,
            'as_of': date, 'currency': 'USD'}


def fetch_news(company, ticker, limit=3):
    query = urllib.parse.quote(f'"{company}" stock OR {ticker} when:3d')
    url = f'https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 InvestmentResearchMonitor/1.0'})
    with urllib.request.urlopen(req, timeout=18) as response:
        root = ET.fromstring(response.read())
    items = []
    for item in root.findall('./channel/item')[:limit]:
        items.append({'title': item.findtext('title', ''), 'url': item.findtext('link', ''),
                      'published': item.findtext('pubDate', '')})
    return items


def main():
    today = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d')
    rows = []
    for stock in read_watchlist():
        row = dict(stock)
        ticker = row['ticker'].strip().upper()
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
    data = {'generated_utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'stocks': rows,
            'disclaimer': 'Informational monitoring only. News headlines are not verified catalyst outcomes. Quotes may be delayed.'}
    (OUT / 'latest.json').write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    (OUT / f'{today}.json').write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    esc = lambda s: html.escape(str(s), quote=True)
    blocks = ['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
              '<title>Daily Investment Monitor</title><style>body{font:16px system-ui;max-width:1050px;margin:35px auto;padding:0 20px;color:#1c2937}table{border-collapse:collapse;width:100%}td,th{padding:10px;border-bottom:1px solid #ddd;text-align:left}th{background:#eef3f9}.up{color:#087a41}.down{color:#b52c36}.note{color:#586778;font-size:.9em}section{margin-top:30px}a{color:#1264a3}</style>',
              f'<h1>Daily Investment Monitor</h1><p class="note">Generated UTC: {esc(data["generated_utc"])}. Prices are latest available daily closes, not live quotes.</p>',
              '<table><thead><tr><th>Ticker</th><th>Company</th><th>Close (USD)</th><th>Daily change</th><th>Price date</th><th>Status</th></tr></thead><tbody>']
    for row in rows:
        q = row.get('quote')
        change = q.get('change_pct') if q else None
        change_str = f'{change:+.2f}%' if change is not None else 'N/A'
        css = 'up' if change is not None and change >= 0 else 'down'
        blocks.append(f'<tr><td>{esc(row["ticker"])}</td><td>{esc(row["company"])}</td><td>{esc(q["price"] if q else "N/A")}</td><td class="{css}">{esc(change_str)}</td><td>{esc(q["as_of"] if q else "N/A")}</td><td>{esc(row.get("quote_error", "OK"))}</td></tr>')
    blocks.append('</tbody></table><h2>Company headlines (unverified)</h2>')
    for row in rows:
        blocks.append(f'<section><h3>{esc(row["ticker"])}: {esc(row["company"])}</h3><ul>')
        if not row['news']:
            blocks.append('<li>No headlines retrieved; this does not mean there were no developments.</li>')
        for n in row['news']:
            url = n['url']
            if urllib.parse.urlparse(url).scheme not in ('http', 'https'):
                continue
            blocks.append(f'<li><a href="{esc(url)}">{esc(n["title"])}</a> <span class="note">{esc(n["published"])}</span></li>')
        blocks.append('</ul></section>')
    blocks.append('<p class="note">Source: Yahoo Finance data accessed via the unofficial yfinance library; Google News RSS for headlines. Provider availability, corrections and usage terms may change. Verify prices and events at primary sources before decisions. No model probabilities or investment recommendations are generated.</p></html>')
    page = ''.join(blocks)
    (OUT / 'latest.html').write_text(page, encoding='utf-8')
    (OUT / f'{today}.html').write_text(page, encoding='utf-8')
    print('Created reports/latest.html and reports/latest.json')
    if not any('quote' in row for row in rows):
        print('WARNING: no usable prices retrieved', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
