import urllib.request,urllib.error,gzip,json
B="https://site.api.espn.com/apis/site/v2/sports/soccer/ita.1/"
for u in [B+"scoreboard",B+"scoreboard?dates=20261218-20261221",B+"scoreboard?dates=20270102",B+"scoreboard?dates=202612",B+"scoreboard?dates=20261201-20261231&limit=100",B+"scoreboard?dates=2026",B+"scoreboard?dates=2027",B+"scoreboard?dates=20260801-20270630",B.replace('site.api','site.web.api')+"scoreboard?dates=20261201-20261231"]:
  for a in ("Mozilla/5.0 (SerieA2027)","curl/8.5.0"):
    try:
        f=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":a}),timeout=30);b=f.read();b=gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b
        d=json.loads(b);e=d.get('events',[]);print('OK',u[50:],a[:6],len(e),[(x['date'],x['name'],x['status']['type']['name'],[c.get('score') for c in x['competitions'][0]['competitors']]) for x in e[:1]+e[-1:]])
    except urllib.error.HTTPError as x:
        b=x.read();b=gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b;print(x.code,u[50:],a[:6],b[:200])
    except Exception as x:print('ERR',u[50:],repr(x)[:200])
