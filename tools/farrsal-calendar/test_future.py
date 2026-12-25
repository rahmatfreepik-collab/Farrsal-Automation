"""Regression fixtures for schedule rules. Never used by collection."""
from future import *
from pathlib import Path
from tempfile import TemporaryDirectory
from refresh_results import refresh

d=dt.date(2026,12,25)
assert stamp(dt.date(2027,1,27),'14:00')=='2027-01-27T19:00:00+00:00'
assert stamp(dt.date(2027,6,9),'14:00')=='2027-06-09T18:00:00+00:00'
meeting='<div class="fomc-meeting__month"><strong>October</strong></div><div class="fomc-meeting__date">26-27</div>'
assert list(fed('2027 FOMC Meetings'+meeting+'Monetary Policy Strategy Meeting'))==[]
assert len(list(fed('2027 FOMC Meetings'+meeting)))==1
assert list(ecb('03/02/2027 ECB: monetary policy meeting (Day 1) 04/02/2027 ECB: monetary policy meeting (Day 2), followed by press conference 24/02/2027 ECB: non-monetary policy meeting'))==[(dt.date(2027,2,4),'2027-02-04T13:15:00+00:00')]
assert list(retail('Advance Monthly Retail Trade Report Release Date at 8:30 am January 15, 2027 Historical Release Dates January 16, 2027'))==[(dt.date(2027,1,15),'2027-01-15T13:30:00+00:00')]
exceptions='10:30 a.m. eastern time on Wednesday'+''.join('<tr><td>'+fri+', 2027</td><td>'+thu+', 2027</td><td>Thursday</td><td>12:00 p.m.</td></tr>' for fri,thu in [('January 15','January 21'),('February 12','February 18'),('May 28','June 3')])
dates=dict(energy(exceptions,d))
assert dt.date(2027,1,20) not in dates
assert dates[dt.date(2027,1,21)]=='2027-01-21T17:00:00+00:00'
assert dates[dt.date(2027,1,13)]=='2027-01-13T15:30:00+00:00'
with TemporaryDirectory() as tmp:
    (Path(tmp)/"fed.a").write_text("")
    def fixture(url):
        return b'January 27, 2027 decided to lower the target range for the federal funds rate by 1/4 percentage point to 3-3/4 to 4 percent'
    data=refresh(dict(asof='2027-01-28',events={'FOMC':['2027-01-27']}),Path(tmp),fixture)
    assert data['results']['FOMC']['2027-01-27']['step']==-25
print('PASS time zones, holidays, strategic meetings, policy rate parser')


# Check real archive HTML structure with variable whitespace and an index.php URL.
from refresh_results import bea_archive,gdp_pdf
row='<tr><td><a href="/index.php/news/2026/gdp-third-estimate-3rd-quarter-2026">GDP</a></td>'+(' '*400)+'<td><time datetime="2026-12-23T08:30:00-05:00">December 23</time></td></tr>'
assert bea_archive(row)=={('GDP','2026-12-23'):'https://www.bea.gov/index.php/news/2026/gdp-third-estimate-3rd-quarter-2026'}
event='BEGIN:VEVENT\nSUMMARY:GDP (Third Estimate)\\, Industries\\, 3rd Quarter 2026\nDTSTART:20261223T133000Z\nEND:VEVENT'
assert gdp_pdf('2026-12-23',event)=='https://www.bea.gov/sites/default/files/2026-12/gdp3q26-3rd.pdf'
assert gdp_pdf('2026-12-24',event) is None
print('PASS BEA archive row and dated GDP PDF fallback')
