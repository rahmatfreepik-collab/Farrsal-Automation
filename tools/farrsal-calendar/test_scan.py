"""Synthetic boundary tests, no writes to Turso."""
from scan import *
def replay(day,time,zone,stamp,now):
 url='https://www.federalreserve.gov/newsevents/pressreleases/monetary'+day+'a.htm'
 date=dt.datetime.strptime(day,'%Y%m%d').strftime('%B %d, %Y')
 doc=(date+' <p class="releaseTime">For release at '+time+' '+zone+'</p>').encode()
 item=('<rss><channel><item><title>Federal Reserve issues FOMC statement</title><link>'+url+'</link><pubDate>'+stamp+'</pubDate></item></channel></rss>').encode()
 def fetch(u):
  if u==url:return doc
  if u in schedules.values():raise ValueError('offline')
  return item
 early=now-dt.timedelta(seconds=1)
 s={'fedcal':{'2020-03-18':['2020-03-18','FOMC']},'fedcal_at':'2020-02-15T00:00:00+00:00'};p={}
 scan(s,p,early,fetch);assert not p['links']
 scan(s,p,now,fetch);assert len(p['links'])==1 and p['links'][0]['match']=='unmatched'
 assert not scan(s,p,now,fetch)[0]
 assert len(p['links'])==1
replay('20200303','10:00 a.m.','EST','Tue, 03 Mar 2020 15:00:00 GMT',dt.datetime(2020,3,3,15,tzinfo=dt.timezone.utc))
replay('20200315','5:00 p.m.','EDT','Sun, 15 Mar 2020 21:00:00 GMT',dt.datetime(2020,3,15,21,tzinfo=dt.timezone.utc))
assert diff('blscal',{'one':['20260102T100000','CPI']},{'one':['20260102T083000','CPI']})[0][1]=='earlier'
print('PASS')

