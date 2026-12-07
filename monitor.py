#!/usr/bin/env python3
"""V3 daily monitor: prices, registry milestones, news and public HTML."""
import csv, datetime as dt, html, json, pathlib, urllib.parse, urllib.request, xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo
ROOT=pathlib.Path(__file__).resolve().parent
TODAY=dt.datetime.now(ZoneInfo('Europe/Amsterdam')).date()
SPONSORS={'BEAM':'Beam Therapeutics','CRSP':'CRISPR Therapeutics','RXRX':'Recursion Pharmaceuticals','ALNY':'Alnylam Pharmaceuticals','BMRN':'BioMarin Pharmaceutical','VRTX':'Vertex Pharmaceuticals'}
ACTIVE={'RECRUITING','NOT_YET_RECRUITING','ACTIVE_NOT_RECRUITING','ENROLLING_BY_INVITATION','SUSPENDED'}
def get_json(url):
    req=urllib.request.Request(url,headers={'User-Agent':'PersonalInvestmentMonitor/3.0','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=25) as response:return json.load(response)
def quote(ticker):
    import yfinance as yf
    frame=yf.Ticker(ticker).history(period='7d',interval='1d',auto_adjust=False).dropna(subset=['Close'])
    if len(frame)<2:raise ValueError('Insufficient closing prices')
    a,b=float(frame.iloc[-1]['Close']),float(frame.iloc[-2]['Close'])
    return {'close':round(a,4),'change_pct':round((a/b-1)*100,2),'date':frame.index[-1].date().isoformat()}
def news(company,ticker):
    q=urllib.parse.quote(f'"{company}" stock when:3d')
    req=urllib.request.Request(f'https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en',headers={'User-Agent':'Mozilla/5.0'})
    with urllib.request.urlopen(req,timeout=20) as r:root=ET.fromstring(r.read())
    return [{'title':i.findtext('title',''),'url':i.findtext('link','')} for i in root.findall('./channel/item')[:3]]
def trials(ticker,sponsor):
    results=[]; seen=set(); token=None
    for _ in range(3):
        params={'query.spons':f'"{sponsor}"','pageSize':100,'format':'json'}
        if token:params['pageToken']=token
        data=get_json('https://clinicaltrials.gov/api/v2/studies?'+urllib.parse.urlencode(params))
        for study in data.get('studies',[]):
            p=study.get('protocolSection',{}); ident=p.get('identificationModule',{}); status=p.get('statusModule',{}); sc=p.get('sponsorCollaboratorsModule',{})
            orgs=[sc.get('leadSponsor',{}).get('name','')]+[x.get('name','') for x in sc.get('collaborators',[])]
            if not any(sponsor.casefold() in name.casefold() for name in orgs):continue
            nct=ident.get('nctId','')
            if not nct or nct in seen or status.get('overallStatus') not in ACTIVE:continue
            seen.add(nct)
            for label,key in [('Primary completion','primaryCompletionDateStruct'),('Study completion','completionDateStruct')]:
                ds=status.get(key,{}) or {}; raw=ds.get('date','')
                precision='TBD'; days=None
                try:
                    if len(raw)==10:
                        date=dt.date.fromisoformat(raw);days=(date-TODAY).days;precision='Day'
                    elif len(raw)==7 and raw[4]=='-' and 1<=int(raw[5:])<=12:precision='Month'
                    else:continue
                except (ValueError,TypeError):continue
                if raw[:4].isdigit() and int(raw[:4])<TODAY.year-1:continue
                results.append({'ticker':ticker,'title':label+': '+ident.get('briefTitle',nct),'date':raw,'precision':precision,'days_remaining':days,'nct':nct,'date_type':ds.get('type','UNKNOWN'),'status':status.get('overallStatus',''),'source':'https://clinicaltrials.gov/study/'+nct,'note':'Registry completion milestone, NOT a readout/FDA decision'})
        token=data.get('nextPageToken')
        if not token:break
    return results
def esc(x):return html.escape(str(x),quote=True)
def safe_link(url):
    p=urllib.parse.urlparse(url)
    return url if p.scheme=='https' and p.netloc else ''
def render(data):
    s=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Biotech Investment Monitor</title><style>body{font:16px system-ui;max-width:1150px;margin:30px auto;padding:0 20px;color:#203044}table{border-collapse:collapse;width:100%}td,th{padding:9px;border-bottom:1px solid #ddd;text-align:left}th{background:#eaf0f7}.muted{color:#607080}section{margin:25px 0}a{color:#165d9c}.wrap{overflow-x:auto}</style></head><body><h1>Biotech Investment Monitor V3</h1>',f'<p class="muted">Updated UTC: {esc(data["generated_utc"])}. Latest available daily closes, not live quotes.</p>','<h2>Market</h2><div class="wrap"><table><tr><th>Ticker</th><th>Company</th><th>Close USD</th><th>Change</th><th>As of</th><th>Data status</th></tr>']
    for r in data['stocks']:
        q=r.get('quote',{});s.append('<tr>'+''.join(f'<td>{esc(x)}</td>' for x in [r['ticker'],r['company'],q.get('close','N/A'),str(q.get('change_pct','N/A'))+'%' if q else 'N/A',q.get('date','N/A'),r.get('quote_error','OK')])+'</tr>')
    s.append('</table></div><h2>ClinicalTrials.gov milestones</h2><p class="muted">Dates are registry estimates or actual completion dates, NOT clinical readouts, trial success, or FDA decisions. "Day" indicates registry date precision, not event certainty.</p>')
    s.append('<p>Exact-date milestones in next 30 days: <b>'+str(len(data['upcoming']))+'</b></p><div class="wrap"><table><tr><th>Ticker</th><th>Trial / milestone</th><th>Date</th><th>Precision</th><th>Estimate/actual</th><th>Days</th><th>Source</th></tr>')
    for c in data['catalysts']:
        s.append('<tr>'+''.join(f'<td>{esc(x)}</td>' for x in [c['ticker'],c['title'],c['date'],c['precision'],c['date_type'],c['days_remaining'] if c['days_remaining'] is not None else 'N/A'])+f'<td><a href="{esc(c["source"])}">Trial</a></td></tr>')
    s.append('</table></div><h2>News headlines (unverified)</h2>')
    for r in data['stocks']:
        s.append(f'<section><h3>{esc(r["ticker"])}: {esc(r["company"])}</h3><ul>')
        for n in r.get('news',[]):
            url=safe_link(n['url'])
            if url:s.append(f'<li><a href="{esc(url)}">{esc(n["title"])}</a></li>')
        if not r.get('news'):s.append('<li>No headlines retrieved</li>')
        s.append('</ul></section>')
    s.append('<h2>Data quality</h2><p class="muted">'+esc(json.dumps(data['errors']))+'</p><p class="muted">Public market research only. Data may be incomplete or delayed. No automatic regulatory-decision discovery or source verification is claimed.</p></body></html>')
    return ''.join(s)
def main():
    with (ROOT/'watchlist.csv').open(newline='',encoding='utf-8-sig') as f:watchlist=list(csv.DictReader(f))
    rows=[]; all_trials=[]; errors={}
    for w in watchlist:
        ticker=w['ticker'].strip().upper(); company=w['company']; r={'ticker':ticker,'company':company}
        try:r['quote']=quote(ticker)
        except Exception as e:r['quote_error']=str(e);errors[ticker+'_quote']=str(e)
        try:r['news']=news(company,ticker)
        except Exception as e:r['news']=[];errors[ticker+'_news']=str(e)
        try:all_trials.extend(trials(ticker,SPONSORS.get(ticker,company)))
        except Exception as e:errors[ticker+'_trials']=str(e)
        rows.append(r)
    all_trials.sort(key=lambda c:(c['days_remaining'] is None,c['days_remaining'] if c['days_remaining'] is not None else 999999,c['ticker']))
    upcoming=[c for c in all_trials if c['days_remaining'] is not None and 0<=c['days_remaining']<=30]
    data={'generated_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'stocks':rows,'catalysts':all_trials,'upcoming':upcoming,'errors':errors}
    out=ROOT/'reports';out.mkdir(exist_ok=True)
    for stem in ('latest',TODAY.isoformat()):
        (out/(stem+'.json')).write_text(json.dumps(data,indent=2),encoding='utf-8')
        (out/(stem+'.html')).write_text(render(data),encoding='utf-8')
    print('Quotes:',sum('quote' in r for r in rows),'Trials:',len(all_trials),'Upcoming:',len(upcoming),'Errors:',errors)
    return 0 if any('quote' in r for r in rows) else 2
if __name__=='__main__':raise SystemExit(main())
