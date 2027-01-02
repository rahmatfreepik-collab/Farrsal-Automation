"""Official releases, change history and separate market storage. Default is read-only."""
from pathlib import Path
import sys,sqlite3,hashlib,datetime as dt,subprocess,json,xml.etree.ElementTree as ET
def parse(b):
 if re.search(br'<!DOCTYPE|<!ENTITY',b,re.I):raise ValueError('Invalid XML')
 for node in ET.fromstring(b).iter():
  if node.tag.split('}')[-1] not in ('item','entry'):continue
  x={c.tag.split('}')[-1]:c for c in node}
  if 'link' not in x:continue
  url=(x['link'].get('href') or x['link'].text or '').strip()
  stamp=next((x[k].text for k in ['pubDate','published','updated'] if k in x),'')
  if url.startswith('https://') and stamp:
   yield url,stamp,x['title'].text,hashlib.sha256(ET.tostring(node)).hexdigest()

import calendar,re,os,urllib.request,urllib.parse
from zoneinfo import ZoneInfo
from update import get,cpb,gold
from email.utils import parsedate_to_datetime
feeds=json.loads(Path(__file__).with_name('feeds.json').read_text())
schedules={'fedcal':'https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm','blscal':'https://www.bls.gov/schedule/news_release/bls.ics'}
east=ZoneInfo('America/New_York')
def timetable(k,raw):
 s=raw.decode().replace('\r','')
 if k=='blscal':
  d={}
  for ev in s.split('BEGIN:VEVENT')[1:]:
   m=dict(re.findall(r'^(UID|DTSTART|SUMMARY)(?:;[^:\n]+)?:(.+)$',ev,re.M))
   if len(m)==3:d[m['UID']]=[m['DTSTART'],m['SUMMARY']]
  if len(d)<20:raise ValueError(k)
  return d
 from future import fed
 table={str(d):[str(d),'FOMC'] for d,t in fed(s)}
 if len(table)<8:raise ValueError(k)
 return table
def diff(k,old,new):
 if not old:return []
 out=[]
 for key in sorted(set(old)|set(new)):
  a=old.get(key);b=new.get(key)
  if a==b:continue
  kind='added' if not a else 'removed' if not b else 'earlier' if b[0]<a[0] else 'later' if b[0]>a[0] else 'changed'
  out.append([k,kind,a,b])
 return out
def verify(url,stamp,raw,now):
 m=re.fullmatch(r'https://www.federalreserve.gov/newsevents/pressreleases/monetary(\d{8})a.htm',url)
 if not m:return
 text=raw.decode()
 day=dt.datetime.strptime(m[1],'%Y%m%d')
 x=re.search(r'class="releaseTime">\s*For release at (\d+:\d+) ([ap])\.m\. (E[DS]T)',text)
 if not x or day.strftime('%B %d, %Y') not in text:return
 when=dt.datetime.strptime(m[1]+x[1]+x[2].upper()+'M','%Y%m%d%I:%M%p').replace(tzinfo=east)
 if when.tzname()==x[3] and when==parsedate_to_datetime(stamp) and now>=when:return when
def scan(state,public,now,fetch=get):
 stamp=now.isoformat();issues=[];news=[];changes=[];seen=state.setdefault('inbox',{})
 old=state.get('fedcal',{});last=state.get('fedcal_at')
 cards={x['url']:x for x in public.get('links',[])}
 for k,url in schedules.items():
  try:
   table=timetable(k,fetch(url))
   changes.extend(diff(k,state.get(k),table))
   state[k]=table;state[k+'_at']=stamp
  except Exception:issues.append(k)
 for k,url in feeds.items():
  try:
   entries=list(parse(fetch(url)))
   if not entries:raise ValueError(k)
   state[k+'_at']=stamp
   for u,date,title,digest in entries:
    if not title:continue
    key=hashlib.sha256((k+u+digest).encode()).hexdigest()
    if key not in seen:
     seen[key]=dict(url=u,feed=k,feedTime=date,first=stamp,review='HOLD',hash=digest)
     news.append((k,u))
    if k!='fed' or title.strip()!='Federal Reserve issues FOMC statement' or not re.fullmatch(r'https://www.federalreserve.gov/newsevents/pressreleases/monetary\d{8}a.htm',u):continue
    if u in cards and cards[u].get('digest')==digest:continue
    # Keep the last verified link if the revised document is unavailable.
    try:
     when=verify(u,date,fetch(u),now)
     if when:
      d=str(when.date())
      match='unknown'
      if last and dt.datetime.fromisoformat(last)<when and any(x.startswith(d[:4]) for x in old):
       match='listed' if d in old else 'unmatched'
      seen[key]['review']='link_verified'
      cards[u]=dict(date=d,title=title,url=u,time=when.isoformat(),match=match,digest=digest)
    except Exception:issues.append('fed_document')
  except Exception:issues.append(k)
 state['inbox']=dict(list(seen.items())[-800:])
 state['changes']=(state.get('changes',[])+[[stamp,*c] for c in changes])[-250:]
 public['health']={k:state.get(k+'_at') for k in [*feeds,*schedules]}
 public.update(seen=stamp,links=sorted(cards.values(),key=lambda x:x['date'],reverse=True)[:20],issues=sorted(set(issues)))
 return news,changes
def database_host(url):
 host=url.strip().replace('libsql://','https://',1).rstrip('/')
 pattern=r'https://savofinance-raw-rahmatfreepik-collab(\.[a-z0-9-]+)*\.turso\.io'
 if not re.fullmatch(pattern,host):raise ValueError('Unexpected Radar database')
 return host

def db(sql,args=()):
 host=database_host(os.environ['TURSO_DATABASE_URL'])
 body={'requests':[{'type':'execute','stmt':{'sql':sql,'args':[{'type':'text','value':v} for v in args]}},{'type':'close'}]}
 req=urllib.request.Request(host+'/v2/pipeline',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+os.environ['TURSO_AUTH_TOKEN']})
 with urllib.request.urlopen(req,timeout=30) as r:result=json.load(r)['results'][0]
 if result['type']!='ok':raise RuntimeError('Turso query failed')
 return result['response']['result']['rows']
def run(write=False):
 now=dt.datetime.now(dt.timezone.utc);data={}
 if write:
  if db("SELECT name FROM sqlite_master WHERE type='table' AND name='farrsal_market_v6'"):
   data={r[0]['value']:json.loads(r[1]['value']) for r in db('SELECT name,body FROM farrsal_market_v6')}
   if data and set(data)!={'public','private'}:raise ValueError('Unexpected Radar state')
 state=data.get('private',{});public=data.get('public',{});initial=not state
 news,changes=scan(state,public,now)
 today=now.date()
 for k in ('gold','cpb'):
  if state.get(k+'_at')==str(today):continue
  try:
   if k=='gold':
    g=gold(today.year-1,today-dt.timedelta(days=1))
    if not g or (today-dt.date.fromisoformat(max(g))).days>10:raise ValueError('Stale gold')
    prev=public.get(k,{})
    for d,x in g.items():
     if len(x)==3 or d not in prev:prev[d]=x
    public[k]=prev
   else:
    c=cpb()
    if max(c['industry'])<max(public.get(k,{}).get('industry',{'2000-01':0})):raise ValueError(k)
    public[k]=c
   state[k+'_at']=str(today)
  except Exception:public['issues'].append(k)
 public['health']={k:state.get(k+'_at') for k in [*feeds,*schedules,'gold','cpb']}
 if public['issues'] and initial:raise RuntimeError('Initial scan incomplete '+str(public['issues']))
 if set(feeds).issubset(public['issues']):raise RuntimeError('All feeds unavailable')
 if write:
  db('CREATE TABLE IF NOT EXISTS farrsal_market_v6(name TEXT PRIMARY KEY, body TEXT NOT NULL)')
  db("INSERT INTO farrsal_market_v6(name,body) VALUES('private',?),('public',?) ON CONFLICT(name) DO UPDATE SET body=excluded.body",[json.dumps(x,separators=(',',':')) for x in [state,public]])
  saved={r[0]['value']:json.loads(r[1]['value']) for r in db('SELECT name,body FROM farrsal_market_v6')}
  if saved.get('public')!=public or saved.get('private')!=state:raise RuntimeError('Market readback mismatch')
  print('Market readback verified')
 print('Initial',initial,'new versions',len(news),'schedule differences',len(changes),'verified Fed',len(public['links']),'failures',public['issues'])
 if not initial:
  for k,u in news:
   if re.fullmatch(r'https://[a-zA-Z0-9./_?&=%~-]+',u):print('::notice::Review',k,u)
  if changes:print('::warning::Schedule changed. Review private changes.')
 if os.getenv('GITHUB_STEP_SUMMARY') and __name__=='__main__':
  with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as log:
   print('## Radar (UTC)\n\n|Source|Last successful check|\n|---|---|',file=log)
   for k,d in public['health'].items():print('|',k,'|',d or 'unavailable','|',file=log)
   print('\nLatest gold observation',max(public.get('gold',{}),default='—'),'· CPB',max(public.get('cpb',{}).get('industry',{}),default='—'),file=log)
 if public['issues']:raise RuntimeError('Partial update. Previous observations retained.')
if __name__=='__main__':run(sys.argv[1:]==['--write'])

