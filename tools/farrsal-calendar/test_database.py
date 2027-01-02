"""Offline SQL + HTTP request contract using local in-memory SQLite only."""
import io,sqlite3,json,scan
from unittest.mock import patch
con=sqlite3.connect(':memory:')
def query(req,timeout):
 msg=json.loads(req.data)['requests'][0]['stmt']
 cur=con.execute(msg['sql'],[v['value'] for v in msg['args']])
 rows=[[dict(type='text',value=value) for value in row] for row in cur]
 return io.BytesIO(json.dumps({'results':[{'type':'ok','response':{'result':{'rows':rows}}}]}).encode())
def fake(state,public,now):
 public.update(seen=now.isoformat(),links=[],issues=[])
 state['inbox']={'review_only':True}
 return [],[]
with patch.dict(scan.os.environ,{'TURSO_DATABASE_URL':'libsql://savofinance-raw-rahmatfreepik-collab.eu-west-1.turso.io','TURSO_AUTH_TOKEN':'offline'}),patch.object(scan.urllib.request,'urlopen',query),patch.object(scan,'scan',fake),patch.object(scan,'gold',lambda a,b:{str(b):[100]}),patch.object(scan,'cpb',lambda:{'industry':{'2026-09':1}}):
 scan.run(True);scan.run(True)
 d={k:json.loads(v) for k,v in con.execute('SELECT name,body FROM farrsal_market_v6')}
 assert set(d)=={'public','private'} and 'inbox' not in d['public'] and 'inbox' in d['private']
 print('PASS')

