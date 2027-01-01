import urllib.request,json
B="https://site.api.espn.com/apis/site/v2/sports/soccer/ita.1/"
def g(u):return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0 (SerieA2027)"}),timeout=40).read())
e=[x for x in g(B+"scoreboard?dates=202612")['events'] if x['date'].startswith('2026-12-18')]
for x in e[:1]:
    s=g(B+"summary?event="+x['id']);print('QQ',x['name'],list(s))
    for r in s.get('rosters',[]):
        print('QQ',r.get('homeAway'),r['team']['displayName'],r.get('formation'),len(r.get('roster',[])))
        for p in r.get('roster',[])[:14]:
            print('QQ',json.dumps({'n':p['athlete'].get('displayName'),'id':p['athlete'].get('id'),'pos':p.get('position',{}).get('abbreviation'),'st':p.get('starter'),'in':p.get('subbedIn'),'out':p.get('subbedOut'),'s':{t['name']:t.get('value') for t in p.get('stats',[])}},ensure_ascii=False)[:900])
    print('QQ',json.dumps(s.get('keyEvents',[])[:5],ensure_ascii=False)[:2500])
