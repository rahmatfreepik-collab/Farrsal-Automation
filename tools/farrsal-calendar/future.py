"""Additional official forward schedules. No future result is inferred."""
import calendar, datetime as dt, html, re
from zoneinfo import ZoneInfo

urls = {
    'ecb.cal':'https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html',
    'retail.cal':'https://www.census.gov/retail/release_schedule.html',
    'energy.cal':'https://www.eia.gov/petroleum/supply/weekly/schedule.php',
}
def text(s):
    s = re.sub(r'<(script|style)\b.*?</\1>', ' ', s, flags=re.S|re.I)
    return ' '.join(html.unescape(re.sub('<[^>]+>', ' ', s)).split())

def stamp(day,clock,zone='America/New_York'):
    return dt.datetime.combine(day,dt.time.fromisoformat(clock),ZoneInfo(zone)).astimezone(dt.timezone.utc).isoformat()

def fed(s):
    parts = re.split(r'(\d{4}) FOMC Meetings',s)
    for year,section in zip(parts[1::2],parts[2::2]):
        for row in re.split(r'(?=fomc-meeting__month)',section)[1:]:
            m=re.search(r'<strong>([^<]+)</strong>.*?fomc-meeting__date[^>]*>\s*(\d+)\s*[-–]\s*(\d+)\*?\s*<',row,re.S)
            if not m or re.search(r'strategy meeting|conference call|unscheduled|cancelled|canceled',row,re.I):
                continue
            month=m[1].split('/')[-1].strip()
            if month not in calendar.month_name[1:]:continue
            day=dt.date(int(year),list(calendar.month_name).index(month),int(m[3]))
            yield day,stamp(day,'14:00')

def ecb(s):
    chunks=re.split(r'\b(\d\d/\d\d/20\d\d)\b',text(s))
    for date,desc in zip(chunks[1::2],chunks[2::2]):
        if re.search(r'ECB\s*:\s*monetary policy meeting',desc,re.I) and 'followed by press conference' in desc.lower():
            day=dt.datetime.strptime(date,'%d/%m/%Y').date()
            yield day,stamp(day,'14:15','Europe/Berlin')

def retail(s):
    t=text(s).split('Advance Monthly Retail Trade Report',1)[1].split('Historical Release Dates',1)[0]
    if not re.search('Release Date at 8:30 am',t,re.I):raise ValueError('Retail time')
    for date in re.findall(r'\b[A-Z][a-z]+ \d{1,2}, 20\d\d\b',t):
        day=dt.datetime.strptime(date,'%B %d, %Y').date()
        yield day,stamp(day,'08:30')

def energy(s,today):
    t=text(s)
    if not re.search(r'10:30 a\.m\. eastern time on Wednesday',t,re.I):raise ValueError('EIA time')
    date=r'([A-Z][a-z]+ \d{1,2}, 20\d\d)'
    exceptions={}
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',s,re.S|re.I):
        line=text(row)
        if not re.search(date,line):continue
        m=re.search(date+' '+date+r' (\w+) (\d{1,2}:\d\d) ([ap])\.?m\.?',line,re.I)
        if not m:raise ValueError('EIA exception')
        fri,d=[dt.datetime.strptime(x,'%B %d, %Y').date() for x in m.groups()[:2]]
        if fri.weekday()!=4 or d.strftime('%A')!=m[3] or not 1<=(d-fri).days<=8:raise ValueError('EIA date')
        exceptions[fri+dt.timedelta(days=5)]=(d,dt.datetime.strptime(m[4]+m[5]+'m','%I:%M%p').strftime('%H:%M'))
    if len(exceptions)<3:raise ValueError('EIA coverage')
    for n in range(-3,92):
        w=today+dt.timedelta(days=n)
        if w.weekday()==2 and w.year<=max(exceptions).year:
            day,clock=exceptions.get(w,(w,'10:30'))
            yield day,stamp(day,clock)

def additional(read,today):
    jobs={'FOMC':lambda:fed(read('fed.a')),'Retail':lambda:retail(read('retail.cal')),
          'ECB':lambda:ecb(read('ecb.cal')),'EIA':lambda:energy(read('energy.cal'),today)}
    for key,parse in jobs.items():
        try:
            dates={str(day):t for day,t in parse() if today<=day<=today+dt.timedelta(days=550)}
            if not dates:raise ValueError('empty')
            yield key,dates
        except Exception as e:
            print('::warning::Schedule unavailable',key,type(e).__name__)

