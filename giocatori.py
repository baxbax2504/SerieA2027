"""Voti dei giocatori dalle statistiche ESPN. Lo chiama aggiorna.py.

giocatori.json: "lette" = partite già elaborate (giornata-casa-ospite); "giocatori" = [id, nome, ruolo, squadra];
"voti" = per giornata [giocatore, voto, gol, assist, ammonito, espulso, autogol, rigori sbagliati, rigori parati, gol subiti dal portiere].
"""
import json, re, time
from collections import Counter
from datetime import timedelta
from pathlib import Path

FILE = Path(__file__).parent / "giocatori.json"
BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer/ita.1/"
STAT = ["totalGoals", "goalAssists", "yellowCards", "redCards", "ownGoals", "saves", "goalsConceded",
        "shotsOnTarget", "foulsCommitted", "foulsSuffered"]


def ruolo(p):
    if p in ("G", "GK"):
        return "P"
    if not p or p == "SUB":
        return None
    if p.startswith(("CD", "LB", "RB", "D")) and not p.startswith("DM"):
        return "D"
    return "A" if p.startswith(("F", "LF", "RF", "CF", "S")) else "C"


def estrai(s):
    """Dal riepilogo ESPN: {home/away: giocatori in campo} ed eventi [tipo, minuto, id dei giocatori]."""
    lati, squadre = {}, {}
    for r in s.get("rosters", []):
        squadre[r["homeAway"]] = r["team"]["id"]
        lati[r["homeAway"]] = []
        for p in r.get("roster", []):
            if p.get("starter") or p.get("subbedIn"):
                t = {q["name"]: int(q.get("value") or 0) for q in p.get("stats", [])}
                lati[r["homeAway"]].append([int(p["athlete"]["id"]), p["athlete"]["displayName"],
                                            p.get("position", {}).get("abbreviation"), bool(p.get("starter"))] + [t.get(k, 0) for k in STAT])
    eventi = [[k["type"].get("type"), k.get("clock", {}).get("displayValue"),
               [int(a["athlete"]["id"]) for a in k["participants"] if a.get("athlete", {}).get("id")]]
              for k in s.get("keyEvents", []) if k.get("participants")]
    return lati, eventi, squadre


def minuto(c):
    m = re.match(r"(\d+)", c or "")
    return int(m[1]) if m else 90


def vota(lati, eventi, gol, ruoli):
    """{id: riga dei voti senza l'indice} per una partita; gol = (casa, ospite)."""
    cambi, segnati, sbagliati, parati, voti = {}, Counter(), Counter(), Counter(), {}
    lato_di = {x[0]: l for l, pl in lati.items() for x in pl}
    for tipo, c, ids in eventi:
        if tipo in ("substitution", "red-card"):
            for i in ids:
                cambi.setdefault(i, []).append((tipo, minuto(c)))
        if tipo == "penalty---scored" and ids:
            segnati[ids[0]] += 1
        if tipo in ("penalty---missed", "penalty---saved") and ids:
            sbagliati[ids[0]] += 1
        if tipo == "penalty---saved" and ids:
            altro = "away" if lato_di.get(ids[0], "home") == "home" else "home"
            portieri = [x[0] for x in lati[altro] if ruoli[x[0]] == "P"]
            if portieri:
                parati[portieri[0]] += 1
    for lato, (fatti, subiti) in (("home", gol), ("away", gol[::-1])):
        for i, _, _, tit, g, a, gi, ro, au, par, gs, tip, fc, fs in lati[lato]:
            k, ev = ruoli[i], cambi.get(i, [])
            ini = 0 if tit else next((m for t, m in ev if t == "substitution"), 90)
            fine = next((m for t, m in ev if m >= ini and (t == "red-card" or tit or m > ini)), 90)
            mn = max(1, min(90, fine) - min(90, ini))
            if mn < 15 and not (g or a or ro or au or sbagliati[i] or parati[i]) and not (k == "P" and mn >= 10):
                continue
            v = (6 + .75 * (g - segnati[i]) + .35 * segnati[i] + .45 * a + .12 * max(0, tip - g) - .2 * gi - 1.2 * ro - .9 * au
                 - .7 * sbagliati[i] + .12 * max(-3, min(3, fatti - subiti)) + .05 * fs - .06 * fc)
            inviolata = gs == 0 and mn >= 60
            if k == "P":
                v += .14 * par - .2 * gs + .8 * parati[i] + .25 * inviolata
            if k == "D":
                v += .4 * inviolata - .15 * max(0, gs - 1)
            voti[i] = [max(4, min(9, round(v * 2) / 2)), g, a, 0 if ro else min(1, gi), ro, au, sbagliati[i], parati[i], gs if k == "P" else 0]
    return voti


def scrivi(d):
    j = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    FILE.write_text('{"lette":%s,\n"giocatori":[\n%s],\n"voti":{\n%s}}\n' % (
        j(d["lette"]), ",\n".join(map(j, d["giocatori"])), ",\n".join(f'"{g}":{j(v)}' for g, v in d["voti"].items())), "utf-8")


def aggiorna(dati, nuove, adesso, leggi, indice):
    d = json.loads(FILE.read_text("utf-8"))
    dove = {g[0]: n for n, g in enumerate(d["giocatori"])}
    prima = json.dumps(d)
    # Le partite nuove, più quelle degli ultimi due giorni: ESPN corregge assist e cartellini anche dopo il fischio finale
    scelte = [(v["quando"], p, v["id"]) for p in dati["partite"] for v in [nuove.get((p[1], p[2]), {})]
              if "gol" in v and "id" in v and (f"{p[0]}-{p[1]}-{p[2]}" not in d["lette"] or adesso - v["quando"] < timedelta(days=2))]
    for _, p, ev in sorted(scelte, key=lambda x: x[0]):
        chiave, g = f"{p[0]}-{p[1]}-{p[2]}", str(p[0])
        try:
            lati, eventi, squadre = estrai(json.loads(leggi(f"{BASE}summary?event={ev}")))
        except Exception as e:
            print(f"::warning::{chiave}: {e!r}")
            continue
        time.sleep(.2)
        if len(lati.get("home", [])) < 11 or len(lati.get("away", [])) < 11:
            print(chiave, "formazioni non ancora complete")
            continue
        segnati = [sum(x[4] for x in lati[a]) + sum(x[8] for x in lati[b]) for a, b in (("home", "away"), ("away", "home"))]
        if segnati != p[4:6]:
            print(chiave, "i marcatori non tornano ancora con il risultato:", segnati, p[4:6])
            continue
        rose = {}
        for lato, t in (("home", p[1]), ("away", p[2])):
            for x in lati[lato]:
                if x[0] not in dove:
                    if lato not in rose:
                        try:
                            elenco = json.loads(leggi(f"{BASE}teams/{squadre[lato]}/roster")).get("athletes", [])
                            rose[lato] = {int(a["id"]): {"G": "P", "D": "D", "M": "C", "F": "A"}.get((a.get("position", {}).get("abbreviation") or "")[:1]) for a in elenco}
                        except Exception:
                            rose[lato] = {}
                    da_campo = ruolo(x[2])
                    dove[x[0]] = len(d["giocatori"])
                    d["giocatori"].append([x[0], x[1], "P" if da_campo == "P" else rose[lato].get(x[0]) or da_campo or "C", t])
                d["giocatori"][dove[x[0]]][3] = t
        voti = vota(lati, eventi, tuple(p[4:6]), {x[0]: d["giocatori"][dove[x[0]]][2] for l in lati.values() for x in l})
        in_campo = {dove[x[0]] for l in lati.values() for x in l}
        d["voti"][g] = [r for r in d["voti"].get(g, []) if r[0] not in in_campo] + [[dove[i], *v] for i, v in voti.items()]
        if chiave not in d["lette"]:
            d["lette"].append(chiave)
        print(chiave, len(voti), "voti")
    if json.dumps(d) != prima:
        scrivi(d)
