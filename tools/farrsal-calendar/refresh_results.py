"""Add verified results to the existing snapshot before uploading. No DB access here."""
import datetime as dt
import json, pathlib, re, subprocess, sys
from functools import lru_cache
from results import BLS, parse, plain
from release_periods import period_map

def download(url):
    if not url.startswith('https://www.bea.gov/news/archive?field_related_product_target_id=All&created_1=All&page=') and not re.fullmatch(r'https://(?:www(?:2)?\.(?:bea|bls|federalreserve|census)\.gov|www\.ecb\.europa\.eu)/[a-zA-Z0-9_./~%-]+',url):
        raise ValueError('Unknown source')
    return subprocess.check_output(['curl','-fsSL','--proto','=https','--proto-redir','=https',
        '--max-filesize','7000000','--max-time','20','--user-agent','FarrsalCalendar/1.0 (+https://farrsal.com/)',url],timeout=25)

def bea_archive(data):
    result={}
    for row in re.findall(r'<tr\b[^>]*>.*?</tr>',data,re.S|re.I):
        link=re.search(r'href="(/(?:index\.php/)?news/20[0-9]{2}/[a-zA-Z0-9-]+)"',row)
        date=re.search(r'datetime="([0-9]{4}-[0-9]{2}-[0-9]{2})T',row)
        if not link or not date:continue
        u=link[1];d=date[1]
        k='GDP' if '/gdp-' in u or '/gross-domestic-product-' in u else 'Trade' if 'international-trade-goods' in u else 'PCE' if 'personal-income-and-outlays' in u else None
        if k and 'annual-revision' not in u:result[k,d]='https://www.bea.gov'+u
    return result

def gdp_pdf(d,calendar):
    t=d.replace('-','')+'T'
    for block in calendar.replace('\n ','').split('BEGIN:VEVENT'):
        if not re.search(r'^DTSTART(?:;[^:\n]+)?:'+t,block,re.M):continue
        title=block.split('SUMMARY:')[-1].split('\n')[0].replace('\\','')
        m=re.search(r'^GDP \((Advance|Second|Third) Estimate\).*?([1-4])(?:st|nd|rd|th) Quarter (20[0-9]{2})',title,re.I)
        if m:
            stage={'advance':'adv','second':'2nd','third':'3rd'}[m[1].lower()]
            return 'https://www.bea.gov/sites/default/files/'+d[:7]+'/gdp'+m[2]+'q'+m[3][-2:]+'-'+stage+'.pdf'
    return None

def refresh(payload,base,get=download,start='2026-12-22'):
    def read(f):return (base/f).read_text(errors='ignore')
    @lru_cache(maxsize=1)
    def bea():
        data=' '.join(get('https://www.bea.gov/news/archive?field_related_product_target_id=All&created_1=All&page='+str(i)).decode('utf8','ignore') for i in (0,1))
        return bea_archive(data)
    try:refs=period_map(base)
    except (OSError,ValueError):refs={}
    notes={}
    issues=[]
    for k,days in payload['events'].items():
        if k=='EIA':continue
        for d in reversed(days):
            if d<=start or (dt.date.fromisoformat(payload['asof'])-dt.date.fromisoformat(d)).days>70:break
            t=d.replace('-','')
            try:
                if k in BLS:
                    u=f'https://www.bls.gov/news.release/archives/{BLS[k]}_{t[4:]+t[:4]}.htm'
                elif k=='FOMC':
                    u=f'https://www.federalreserve.gov/newsevents/pressreleases/monetary{t}a.htm'
                elif k=='ECB':
                    link=re.search(r'isoDate="'+d+r'".{1,200}?href="([^"]+)"[^>]*>\s*Monetary policy decisions',read('eu'+d[:4]+'.z'),re.I|re.S)[1]
                    u='https://www.ecb.europa.eu'+link
                elif k=='Retail':
                    period=re.search(r'Advance Monthly Sales for Retail and Food Services</a></td>\s*<td sorttable_customkey="'+t+r'\d+">[^<]+</td>\s*<td>[^<]*</td>\s*<td>([^<]+)',read('r'+d[:4]+'.v'))[1]
                    mo=dt.datetime.strptime(period.strip(),'%B %Y')
                    u='https://www2.census.gov/retail/releases/historical/marts/adv'+mo.strftime('%y%m')+'.pdf'
                else:
                    try:u=bea().get((k,d))
                    except (OSError,subprocess.SubprocessError,ValueError):u=None
                    if not u:
                        for block in read('bea.v').replace('\n ','').split('BEGIN:VEVENT'):
                            if t+'T' not in block:continue
                            title=block.split('SUMMARY:')[-1].split('\n')[0].replace('\\','')
                            if k=='Trade' and title.startswith('U.S. International Trade in Goods and Services, '):
                                u='https://www.bea.gov/news/'+d[:4]+'/us-international-trade-goods-and-services-'+title.split(', ')[-1].lower().replace(' ','-')
                            if k=='PCE' and title.startswith('Personal Income and Outlays, '):
                                u='https://www.bea.gov/news/'+d[:4]+'/personal-income-and-outlays-'+title.split(', ')[-1].lower().replace(' ','-')
                        if not u and k=='GDP':u=gdp_pdf(d,read('bea.v'))
                        if not u:raise ValueError('BEA release not indexed yet')
                try:
                    body=plain(get(u))
                except (OSError,subprocess.SubprocessError):
                    if k=='GDP':
                        fallback=gdp_pdf(d,read('bea.v'))
                        if not fallback or fallback==u:raise
                        u=fallback;body=plain(get(u))
                    elif k=='Retail':
                        body=plain(get('https://www.census.gov/retail/marts/www/marts_current.pdf'))
                        u='https://www.census.gov/retail/marts/historic_releases.html'
                    else:raise
                try:z=parse(k,d,u,body)
                except ValueError:
                    if k!='GDP':raise
                    fallback=gdp_pdf(d,read('bea.v'))
                    if not fallback or fallback==u:raise
                    u=fallback;body=plain(get(u));z=parse(k,d,u,body)
                if k=='FOMC':
                    m=re.search(r'href="(/monetarypolicy/fomcpres+conf'+t+r'\.htm)"',read('fed.a'))
                    if m:z['conf']='https://www.federalreserve.gov'+m[1]
                    if z['action']=='maintain':z['step']=0
                    else:
                        n=re.search(r'funds rate by ([\d./-]+)\s+percentage point',body.replace('‑','-'),re.I)
                        if not n:raise ValueError('No explicit size')
                        from results import num
                        pts=num(n[1])*100
                        if not 0<pts<=300 or pts!=int(pts):raise ValueError('Unexpected policy change')
                        z['step']=int(pts)*(1 if z['action']=='raise' else -1)
                if k in BLS:
                    z.pop('ref',None)
                    ref=refs.get(k+d) or (payload.get('refs',{}).get(d,'')[:7] if k=='CPI' else None)
                    if ref:z['ref']=ref
                if k=='Retail':z['ref']=mo.strftime('%Y-%m')
                if k in ('Trade','PCE'):
                    q=re.search(r'(january|february|march|april|may|june|july|august|september|october|november|december)(?: and annual)? (20\d\d)\b',body[950:1640],re.I)
                    if q:z['ref']=dt.datetime.strptime(q[1]+' '+q[2],'%B %Y').strftime('%Y-%m')
                if k=='GDP':
                    q=re.search(r'([1-4])(?:st|nd|rd|th) Quarter (20\d\d)',body,re.I)
                    if q:z['ref']=q[2]+'-Q'+q[1]
                notes.setdefault(k,{})[d]=z
            except (OSError,subprocess.SubprocessError,KeyError,TypeError,IndexError,ValueError,ZeroDivisionError) as exc:
                issues.append([k,d])
                print(f'::warning::Unverified result {k} {d} ({type(exc).__name__}).')
    payload['unverified']=issues
    if notes:payload['results']=notes
    print('Verified results:',sum(map(len,notes.values())))
    return payload

if __name__=='__main__':
    file=pathlib.Path(sys.argv[1])
    s=refresh(json.loads(file.read_text()),file.parent)
    tmp=file.with_suffix('.pending')
    tmp.write_text(json.dumps(s,separators=(',',':'),sort_keys=True,allow_nan=False))
    tmp.replace(file)
