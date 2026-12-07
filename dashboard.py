#!/usr/bin/env python3
"""V3.1 interactive, static GitHub Pages dashboard from V3 reports/latest.json."""
import datetime as dt
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / 'reports' / 'latest.json'

def esc(value):
    return html.escape(str(value if value is not None else ''), quote=True)

def main():
    data = json.loads(DATA.read_text(encoding='utf-8'))
    stocks = data.get('stocks', [])
    trials = data.get('catalysts', [])
    errors = data.get('errors', {})
    # Preserve original source data; derive UI fields without overwriting facts.
    normalized = []
    for t in trials:
        row = dict(t)
        raw_date = str(row.get('date', ''))
        days = row.get('days_remaining')
        try:
            days = int(days) if days is not None else None
        except (TypeError, ValueError):
            days = None
        row['days_remaining'] = days
        row['year'] = raw_date[:4] if len(raw_date) >= 4 else ''
        row['phase'] = 'Not supplied'  # V3 does not retrieve phases; do not infer.
        row['display_date'] = raw_date or 'Not available'
        normalized.append(row)
    # Escape embedded JSON to prevent HTML script termination by source titles.
    payload = json.dumps({'stocks': stocks, 'catalysts': normalized, 'errors': errors,
                          'generated_utc': data.get('generated_utc', '')}, ensure_ascii=False)
    payload = payload.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    template = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Biotech Investment Monitor | V3.1</title>
<style>
:root{font-family:Inter,ui-sans-serif,system-ui,Arial;color:#e8eff9;background:#0b1424}*{box-sizing:border-box}body{margin:0}header{background:linear-gradient(120deg,#132b48,#10213a 65%,#173b49);border-bottom:1px solid #29445c;padding:34px max(24px,calc((100vw - 1260px)/2))}h1{font-size:clamp(25px,3vw,37px);margin:0 0 8px;letter-spacing:-.6px}h2{font-size:19px;margin:0 0 16px}p{line-height:1.5}.sub,.muted{color:#9fb3c9}.sub{font-size:14px;margin:0}main{max-width:1300px;margin:0 auto;padding:26px 22px 60px}.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:13px;margin-bottom:23px}.card,.panel{background:#142238;border:1px solid #2b405b;border-radius:15px;box-shadow:0 10px 22px #060d1933}.card{padding:18px}.label{color:#9fb3c9;font-size:12px;text-transform:uppercase;letter-spacing:.08em}.value{font-size:29px;font-weight:750;margin-top:7px}.panel{padding:21px;margin-bottom:20px}.panel-heading{display:flex;justify-content:space-between;align-items:center;gap:15px;flex-wrap:wrap}.note{font-size:12px;color:#a7b9ce}.pill{display:inline-block;padding:4px 9px;border-radius:99px;font-size:12px;background:#203c55;color:#cde8ff}.amber{color:#ffca83}.green{color:#76dfb4}.red{color:#ff939b}.controls{display:flex;gap:9px;flex-wrap:wrap;margin:12px 0 16px}select,input,button{background:#0e1a2d;color:#e8eff9;border:1px solid #3a526d;border-radius:8px;padding:9px 12px;font:inherit}button{cursor:pointer}button.active{background:#1c5a86;border-color:#59b6f2}input{min-width:220px;flex:1}table{border-collapse:collapse;width:100%;font-size:13px}th{text-align:left;color:#a8bdd2;font-weight:600;background:#1b2d45}th,td{padding:12px;border-bottom:1px solid #2a3b50;vertical-align:top}tbody tr:hover{background:#1a3049}a{color:#78c9ff;text-decoration:none}a:hover{text-decoration:underline}.scroll{overflow-x:auto}.scroll table{min-width:780px}.empty{padding:20px;color:#b2c5d8;background:#102037;border-radius:9px}.tag{font-size:11px;padding:3px 8px;border-radius:20px;background:#2c3e58;white-space:nowrap}.warning{background:#352b20;color:#f3d5a3;padding:13px 16px;border:1px solid #70552b;border-radius:10px;margin:15px 0}.hidden{display:none}.foot{color:#96abc2;font-size:12px;margin-top:24px}details summary{cursor:pointer;font-weight:650}#fullCount{color:#9fb3c9;font-weight:400}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.news-item{margin:9px 0;font-size:13px}.news-item a{overflow-wrap:anywhere}@media(max-width:800px){.stats{grid-template-columns:repeat(2,1fr)}.grid{grid-template-columns:1fr}.panel{padding:14px}}
</style></head><body><header><div class="pill">AUTOMATED RESEARCH DASHBOARD · V3.1</div><h1>Biotech Investment Monitor</h1><p class="sub">2027 focus · Clinical registry milestones, daily prices and research headlines</p><p class="note" id="updated"></p></header><main>
<div class="stats"><div class="card"><div class="label">Companies monitored</div><div class="value" id="nStocks">–</div></div><div class="card"><div class="label">Registry milestones · 2027</div><div class="value" id="n2027">–</div></div><div class="card"><div class="label">Next 90 days · exact dates</div><div class="value" id="n90">–</div></div><div class="card"><div class="label">Data retrieval warnings</div><div class="value" id="nErrors">–</div></div></div>
<section class="panel"><h2>Market snapshot</h2><p class="note">Latest available US daily close, not live market data.</p><div class="scroll"><table><thead><tr><th>Ticker</th><th>Company</th><th>Close (USD)</th><th>Daily change</th><th>Price date</th></tr></thead><tbody id="stocks"></tbody></table></div></section>
<section class="panel"><div class="panel-heading"><h2>2027 clinical milestone calendar</h2><span class="pill">Registry dates ≠ clinical readout dates</span></div><p class="note">Shows registry primary/study completion dates. Estimated dates can change; phase information is not available from the current V3 collector.</p><div class="controls"><select id="ticker"><option value="">All companies</option></select><select id="window"><option value="2027">2027 focus</option><option value="30">Next 30 days</option><option value="60">Next 60 days</option><option value="90">Next 90 days</option><option value="all">All dates</option></select><input id="query" type="search" placeholder="Search trial or NCT ID..."></div><div id="focus"></div></section>
<section class="panel"><details id="details"><summary>Full clinical trial database <span id="fullCount"></span></summary><p class="note">Includes all fetched registry milestones, including older and month-precision entries. Use filters to narrow results.</p><div class="controls"><select id="allTicker"><option value="">All companies</option></select><input id="allQuery" type="search" placeholder="Filter full database..."></div><div id="allTable"></div></details></section>
<section class="panel"><h2>Company headlines</h2><p class="note">Automatically retrieved search results; not independently verified.</p><div class="grid" id="news"></div></section>
<section class="panel"><h2>Data quality & limitations</h2><div id="errors"></div><p class="note">ClinicalTrials.gov registry completion dates are not FDA decisions, company-announced data readouts or evidence of trial success. Missing records may reflect sponsor matching or retrieval limitations. No automated valuation or probability estimates are generated.</p></section>
<p class="foot">Public research dashboard · Verify events at their primary source before making investment decisions.</p></main>
<script id="payload" type="application/json">__DATA__</script><script>
const D=JSON.parse(document.getElementById('payload').textContent);
const $=id=>document.getElementById(id);
const safe=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const validUrl=u=>{try{const x=new URL(u);return x.protocol==='https:'?x.href:''}catch{return ''}};
const nDays=x=>Number.isInteger(x.days_remaining)?x.days_remaining:null;
const upcoming=n=>D.catalysts.filter(x=>nDays(x)!==null&&nDays(x)>=0&&nDays(x)<=n);
const badge=x=>x===null?'Date precision: month':x<0?'Past registry date':x<=7?'Within 7 days':x<=30?'Within 30 days':x<=90?'Within 90 days':'Future';
$('updated').textContent='Generated UTC: '+D.generated_utc;
$('nStocks').textContent=D.stocks.length;
$('n2027').textContent=D.catalysts.filter(x=>x.year==='2027').length;
$('n90').textContent=upcoming(90).length;
$('nErrors').textContent=Object.keys(D.errors||{}).length;
$('stocks').innerHTML=D.stocks.map(s=>{let q=s.quote||{};let v=q.change_pct;return `<tr><td><b>${safe(s.ticker)}</b></td><td>${safe(s.company)}</td><td>${q.close==null?'Unavailable':'$'+safe(q.close)}</td><td class="${v>=0?'green':'red'}">${v==null?'N/A':(v>0?'+':'')+safe(v)+'%'}</td><td>${safe(q.date||'N/A')}</td></tr>`}).join('');
const companies=[...new Set(D.stocks.map(s=>s.ticker))];for(const id of ['ticker','allTicker']){$(id).innerHTML+=[...companies].map(t=>`<option value="${safe(t)}">${safe(t)}</option>`).join('')}
function table(rows){if(!rows.length)return '<div class="empty">No matching milestones. This does not establish that no clinical events are planned.</div>';return `<div class="scroll"><table><thead><tr><th>Company</th><th>Registry milestone / trial</th><th>Date</th><th>Type</th><th>Timing</th><th>Source</th></tr></thead><tbody>${rows.map(x=>`<tr><td><b>${safe(x.ticker)}</b></td><td>${safe(x.title)}</td><td>${safe(x.display_date)}</td><td><span class="tag">${safe(x.date_type||'Unknown')}</span></td><td>${safe(badge(nDays(x)))}</td><td>${validUrl(x.source)?`<a href="${safe(validUrl(x.source))}" target="_blank" rel="noopener noreferrer">Trial ↗</a>`:'Unavailable'}</td></tr>`).join('')}</tbody></table></div>`}
function renderFocus(){let rows=D.catalysts.filter(x=>!$('ticker').value||x.ticker===$('ticker').value);const w=$('window').value;if(w==='2027')rows=rows.filter(x=>x.year==='2027');else if(w!=='all')rows=rows.filter(x=>nDays(x)!==null&&nDays(x)>=0&&nDays(x)<=Number(w));const term=$('query').value.toLowerCase().trim();if(term)rows=rows.filter(x=>(x.title+' '+x.nct+' '+x.ticker).toLowerCase().includes(term));$('focus').innerHTML=`<p class="note">${rows.length} matching registry milestones. Only the first 35 are shown; refine the filters or open the full database.</p>`+table(rows.slice(0,35))}
function renderAll(){let rows=D.catalysts.filter(x=>(!$('allTicker').value||x.ticker===$('allTicker').value)&&((x.title+' '+x.nct).toLowerCase().includes($('allQuery').value.toLowerCase())));$('fullCount').textContent=`(${rows.length} matching records)`;$('allTable').innerHTML=table(rows.slice(0,250))+(rows.length>250?'<p class="note">Showing first 250. Narrow the search to see more.</p>':'')}
for(const id of ['ticker','window','query'])$(id).addEventListener('input',renderFocus);
for(const id of ['allTicker','allQuery'])$(id).addEventListener('input',renderAll);
renderFocus();renderAll();
$('news').innerHTML=D.stocks.map(s=>`<div class="card"><b>${safe(s.ticker)} · ${safe(s.company)}</b>${(s.news||[]).length?(s.news||[]).map(n=>validUrl(n.url)?`<div class="news-item"><a href="${safe(validUrl(n.url))}" target="_blank" rel="noopener noreferrer">${safe(n.title)}</a></div>`:'').join(''):'<p class="note">No headlines retrieved.</p>'}</div>`).join('');
$('errors').innerHTML=Object.keys(D.errors||{}).length?'<div class="warning">'+Object.entries(D.errors).map(([k,v])=>`<div><b>${safe(k)}</b>: ${safe(v)}</div>`).join('')+'</div>':'<p class="green">No retrieval errors reported in this run. Source completeness is not guaranteed.</p>';
</script></body></html>'''
    output = template.replace('__DATA__', payload)
    (ROOT / 'reports' / 'latest.html').write_text(output, encoding='utf-8')
    # Preserve date-stamped V3.1 HTML alongside the original JSON.
    today = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d')
    (ROOT / 'reports' / f'{today}.html').write_text(output, encoding='utf-8')
    print(f'Built V3.1 dashboard: {len(stocks)} stocks, {len(normalized)} registry milestones')

if __name__ == '__main__':
    main()
