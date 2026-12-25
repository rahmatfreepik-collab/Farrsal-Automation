import datetime as dt,json,io,zipfile,csv,sys,os,re,subprocess,calendar,math,time
from urllib.parse import urlsplit
from pathlib import Path
def get(url):
 if (urlsplit(url).hostname or '').endswith('.bls.gov'):time.sleep(1)
 return subprocess.check_output(['curl','-fsSL','--compressed','--user-agent','FarrsalCalendar/1.0 (+https://farrsal.com/)','--proto','=https','--proto-redir','=https','--max-filesize','12000000','--connect-timeout','8','--max-time','25','--retry','1',url],timeout=55)
def gold(start,end,folder=None):
 ec='https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip'
 z=zipfile.ZipFile(io.BytesIO(get(ec) if not folder else Path('../raw/ecb.o').read_bytes()))
 fx={x['Date']:x for x in csv.DictReader(io.StringIO(z.read('eurofxref-hist.csv').decode()))}
 prices={}
 for y in range(start,end.year+1):
  last=min(end,dt.date(y,12,31))
  url=f'https://api.nbp.pl/api/cenyzlota/{y}-01-01/{last}/?format=json'
  try:ar=json.loads(get(url) if not folder else Path(str(y)).read_bytes())
  except subprocess.CalledProcessError:
   if last.month==1 and last.day<=7 and prices:continue
   raise
  if not ar and last.day>7:raise ValueError('empty NBP')
  for row in ar:
   day=row['data'];price=float(row['cena'])
   if not(0<price<100000 and dt.date.fromisoformat(day).year==y and day<=str(end)):raise ValueError(day)
   prices[day]=[price]
   try:
    x=fx[day];pln,usd,idr=[float(x[c]) for c in ['PLN','USD','IDR']]
    assert min(pln,usd,idr)>0
    prices[day]+=[round(price*usd/pln*31.1034768,6),round(price*idr/pln,6)]
   except (KeyError,ValueError):pass
 if not any(len(v)==3 for v in prices.values()):raise ValueError('no FX')
 return prices
def cpb(path=None):
 import openpyxl
 if path:
  url,src=[json.load(open('../radar/out/sources.json'))[k][0] for k in ('p202609','x202609')]
  raw=Path(path).read_bytes()
 else:
  links=re.findall(r'https://www.cpb.nl/en/[^<"\s]*world-trade-monitor-([a-z]+)-(\d{4})(?=[<"])',get('https://www.cpb.nl/sitemap.xml').decode())
  m,y=max(((m,y) for m,y in links if m.title() in calendar.month_name),key=lambda t:(t[1],list(calendar.month_name).index(t[0].title())))
  url=f'https://www.cpb.nl/en/world-trade-monitor/cpb-world-trade-monitor-{m}-{y}'
  page=get(url).decode()
  src=re.search('href="(/system/files/[^"]+[.]xlsx)"',page)[1]
  src='https://www.cpb.nl'+src;raw=get(src)
 book=openpyxl.load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
 obj={'url':url,'src':src}
 for sheet,code,key in [('inpro_out','ipz_w1_qnmi_sp','industry'),('trade_out','tgz_w1_qnmi_sn','trade')]:
  book[sheet].reset_dimensions()
  it=book[sheet].values
  for _ in range(4):head=next(it)
  line=next(r for r in it if len(r)>2 and str(r[2]).strip()==code)
  pairs=[(x.replace('m','-'),y) for x,y in zip(head,line) if re.fullmatch(r'\d{4}m\d\d',str(x)) and isinstance(y,(int,float)) and y>0]
  if len(pairs)<25 or not all(math.isfinite(v) for d,v in pairs):raise ValueError('CPB history')
  obj[key]=dict(pairs[-25:])
 if list(obj['industry'])!=list(obj['trade']):raise ValueError('CPB date mismatch')
 book.close()
 return obj
