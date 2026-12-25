import re,datetime as dt
from results import BLS
def period_map(base):
 refs={}
 for k,slug in BLS.items():
  t=(base/('productivity.o' if k=='PROD' else 'arc'+slug+'.a')).read_text(errors='ignore')
  for stamp,title in re.findall(r'archives/'+slug+r'_(\d{8})\.htm"[^>]*>([^<]+)',t):
   day=dt.datetime.strptime(stamp,'%m%d%Y').date().isoformat()
   if k=='PROD':
    m=re.search(r'(20\d\d) (First|Second|Third|Fourth) Quarter',title,re.I)
    if m:refs[k+day]=m[1]+'-Q'+str(['first','second','third','fourth'].index(m[2].lower())+1)
   else:
    try:refs[k+day]=dt.datetime.strptime(' '.join(title.split()[:2]),'%B %Y').strftime('%Y-%m')
    except ValueError:pass
 return refs
