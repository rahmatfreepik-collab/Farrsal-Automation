"""Use prior validated observations only when a source fails its checks."""
import json,datetime as dt,math,csv,io,zipfile,re,xlrd
from future import additional

def combine(c,prev,events,future,refs,invalid):
    now=dt.datetime.now(dt.timezone.utc)
    good=now.isoformat()
    status={}
    old=prev.get('health',{})
    def note(key,ok,last=None):
        status[key]=dict(ok=bool(ok),checked=good,success=good if ok else old.get(key,{}).get('success'),latest=last)
        if not ok:print('::warning::Using prior observations or withholding unavailable data for '+key)
    for k in [*c.archive,'Trade','GDP','PCE','FOMC','Retail','ECB','EIA']:
        past=prev.get('events',{}).get(k,[])
        dates=events.get(k,[])
        ok=len(dates)>=18 and k not in invalid
        if k=='CPI' and any(refs.get(d)!=v for d,v in prev.get('refs',{}).items() if d in refs):ok=False
        if k in ('Trade','GDP','PCE','FOMC'):
            # BEA rolls older years out of its subscription feed.
            ok=bool(dates) and k not in invalid and (not past or max(dates)>=max(past))
        elif not set(past).issubset(dates):ok=False
        if not ok:dates=past
        if k=='CPI':
            refs={**prev.get('refs',{}),**(refs if ok else {})}
        events[k]=sorted(set(dates)|set(past))
        if len(events[k])<18:raise ValueError('No valid baseline for '+k)
        note('history.'+k,ok,events[k][-1])
    planned={k:{} for k in events}
    for d,k,t in future:planned[k][d]=t
    for k,dates in additional(c.read,c.today):planned[k]=dates
    out=[]
    for k,dates in planned.items():
        prior={d:t for d,name,t in prev.get('upcoming',[]) if k==name and d>=str(c.today)}
        ok=bool(dates)
        if k in c.archive and not (c.base/c.yearfiles(c.today.year+1)[0]).exists():
            y=str(c.today.year+1)
            if any(d.startswith(y) for d in prior):
                dates.update({d:t for d,t in prior.items() if d.startswith(y)})
                ok=False
        if not dates:dates=prior
        for d,t in dates.items():
            if dt.datetime.fromisoformat(t)>now and d not in events[k]:out.append([d,k,t])
        note('schedule.'+k,ok,max(dates,default=None))
    out.sort(key=lambda row:row[2])
    if len(out)<5:raise ValueError('Not enough future releases')
    data=dict(schema=1,asof=str(c.today),events=events,refs=refs,upcoming=out,health=status,prices={},weekly={},monthly={})
    def save(group,k,fn):
        past=prev.get(group,{}).get(k,{})
        try:
            a=fn()
            if k in c.cross:
                rows=csv.reader(c.read(c.cross[k]).splitlines())
                if next(rows)[0]!='observation_date':raise ValueError('FRED header')
                a=c.agree(k,a,{d:float(v) for d,v in rows if v and c.period(d)})
            if len(a)<=90 or not all(math.isfinite(v) and (group!='monthly' or v>0) for v in a.values()):raise ValueError(k)
            if (c.today-dt.date.fromisoformat(max(a))).days>=(100 if group=='monthly' else 26):raise ValueError('stale')
            # A provider may truncate the oldest year. Never remove it from the archive.
            if any(d>=min(a) and d not in a for d in past):raise ValueError('gaps')
            value={**past,**a}
            ok=True
        except Exception as exc:
            if not past:raise
            print('Source rejected',k,type(exc).__name__)
            value=past
            ok=False
        data[group][k]=value
        note(group+'.'+k,ok,max(value))
    def energy(k):
        book=xlrd.open_workbook(str(c.base/(k+('.m' if k=='ng' else '.a'))))
        sh=book.sheet_by_index(1)
        values={xlrd.xldate_as_datetime(a,book.datemode).date().isoformat():b for a,b in zip(sh.col_values(0,3),sh.col_values(1,3)) if type(a)==float and type(b)==float}
        return {d:v for d,v in values.items() if c.period(d)}
    for key in ('oil','brent','ng','gas','stocks'):
        save('weekly' if key in ('gas','stocks') else 'prices',key,lambda:energy(key))
    def treasury():
        a={}
        for y in range(2017,c.today.year+1):
            for r in csv.DictReader(c.read('t%d.v'%y).splitlines()):
                if r['10 Yr'] not in ('','N/A'):
                    a[dt.datetime.strptime(r['Date'],'%m/%d/%Y').date().isoformat()]=float(r['10 Yr'])
        return a
    save('prices','yield',treasury)
    codes={'CUUR0000'+v:k for k,v in c.series.items()}
    monthly={k:{} for k in c.series}
    try:
        with (c.base/'blsdata.o').open() as f:
            for line in f:
                if line[:16].strip() not in codes:continue
                i,y,m,v,*rest=line.split()
                if y>='2016' and m<'M13' and v!='-':monthly[codes[i]][y+'-'+m[1:]+'-01']=float(v)
    except Exception:monthly={}
    for k in c.series:save('monthly',k,lambda:monthly[k])
    def fx(k):
        with zipfile.ZipFile(c.base/'ecb.o') as z:
            return {r['Date']:float(r[k]) for r in csv.DictReader(z.read('eurofxref-hist.csv').decode().splitlines()) if c.period(r['Date']) and r[k] not in ('','N/A')}
    for k in ('USD','IDR'):save('prices','EUR'+k,lambda:fx(k))
    def wb(f):
        return {v['date']:v['value'] for v in json.loads(c.read(f))[1] if v['countryiso3code']=='IDN' and v['date']>='2017' and v['value'] is not None}
    try:
        a=wb('wbi.m')
        if len(a)<8 or a!=wb('wb2.x') or not all(math.isfinite(v) for v in a.values()):raise ValueError('WB')
        data['indonesia']={**prev.get('indonesia',{}),**a}
        ok=True
    except Exception:
        data['indonesia']=prev['indonesia']
        ok=False
    note('indonesia',ok,max(data['indonesia']))
    if not any(v['ok'] for v in status.values()):raise ValueError('No valid refresh')
    print('Next releases',[(k,next((d for d,name,t in out if name==k),None)) for k in sorted(events)])
    return data

