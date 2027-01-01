import urllib.request,json,time,collections
B="https://site.api.espn.com/apis/site/v2/sports/soccer/ita.1/"
def g(u):
    for k in range(3):
        try:return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0 (SerieA2027)"}),timeout=40).read())
        except Exception as e:print('QE',u[-40:],repr(e)[:100]);time.sleep(2)
    return {}
J=lambda v:json.dumps(v,ensure_ascii=False,separators=(',',':'))
ev=[x for m in('202608','202609','202610','202611','202612') for x in g(B+"scoreboard?dates="+m).get('events',[]) if x['status']['type']['completed']]
print('QN',len(ev));tipi=collections.Counter();sq={}
K=['totalGoals','goalAssists','yellowCards','redCards','ownGoals','saves','goalsConceded','shotsOnTarget','totalShots','foulsCommitted','foulsSuffered']
for x in ev:
    s=g(B+"summary?event="+x['id']);time.sleep(.15)
    R=s.get('rosters',[]);out=[]
    for r in R:
        sq[r['team']['id']]=r['team']['displayName'];pl=[]
        for p in r.get('roster',[]):
            t={q['name']:int(q.get('value') or 0) for q in p.get('stats',[])}
            if not(p.get('starter') or p.get('subbedIn')):continue
            pl.append([int(p['athlete']['id']),p['athlete'].get('displayName'),p.get('position',{}).get('abbreviation'),int(bool(p.get('starter'))),*[t.get(k,0) for k in K]])
        out.append([r.get('homeAway'),r['team']['displayName'],pl])
    E=[]
    for k in s.get('keyEvents',[]):
        y=k['type'].get('type') or k['type'].get('text');tipi[y]+=1
        if y!='kickoff' and k.get('participants'):E.append([y,k.get('clock',{}).get('displayValue'),[int(a['athlete']['id']) for a in k['participants'] if a.get('athlete',{}).get('id')]])
    print('QM',J([x['date'],out,E]))
print('QT',J(tipi))
for i,n in sq.items():
    r=g(B+f"teams/{i}/roster").get('athletes',[]);print('QR',J([n,[[int(a['id']),a.get('displayName'),a.get('position',{}).get('abbreviation')] for a in r]]))
