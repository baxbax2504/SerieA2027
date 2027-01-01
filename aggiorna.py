"""Aggiorna dati.json: risultati, date e orari della Serie A 2026-27.

Fonte principale: calendario pubblico di ESPN. Di riserva, solo per i risultati: football-data.co.uk.
Lo lancia GitHub Actions; a mano: python aggiorna.py
Una partita: [giornata, casa, ospite, data, gol casa, gol ospite, ora italiana, TV]. Senza gol = da giocare.
"""
import csv, io, json, re, urllib.error, urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import giocatori

FILE = Path(__file__).parent / "dati.json"
ESPN = "https://site.api.espn.com/apis/site/v2/sports/soccer/ita.1/scoreboard?dates="
CSV = "https://www.football-data.co.uk/mmz4281/2627/I1.csv"
ROMA = ZoneInfo("Europe/Rome")


def leggi(url):
    r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (SerieA2027)"})
    try:
        with urllib.request.urlopen(r, timeout=40) as f:
            return f.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{e.code} da {url}: {e.read()[:200]!r}") from e


def indice(nome, squadre):
    nome = re.sub(r"\bInter\w*", "Inter", nome)
    trovate = [i for i, s in enumerate(squadre) if re.search(rf"\b{s[0]}\b", nome, re.I)]
    if len(trovate) != 1:
        raise ValueError(f"Squadra non riconosciuta: {nome}")
    return trovate[0]


def da_espn(squadre):
    """{(casa, ospite): {quando, gol, rinviata}} per tutta la stagione, un mese alla volta."""
    partite = {}
    for anno, mese in [(2026, m) for m in range(8, 13)] + [(2027, m) for m in range(1, 7)]:
        for e in json.loads(leggi(f"{ESPN}{anno}{mese:02}")).get("events", []):
            g = e["competitions"][0]
            lati = {c["homeAway"]: c for c in g["competitors"]}
            try:
                k = tuple(indice(lati[x]["team"]["displayName"], squadre) for x in ("home", "away"))
            except ValueError as err:
                print("::warning::" + str(err))
                continue
            st = e["status"]["type"]
            v = {"id": e["id"], "quando": datetime.strptime(e["date"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc).astimezone(ROMA),
                 "rinviata": bool(re.search("POSTPONED|CANCEL|ABANDON|SUSPEND", st.get("name", "")))}
            if st.get("completed") and not v["rinviata"]:
                v["gol"] = [int(lati[x]["score"]) for x in ("home", "away")]
            partite[k] = v
    return partite


def da_csv(squadre):
    partite = {}
    for r in csv.DictReader(io.StringIO(leggi(CSV).decode("utf-8-sig", "replace"))):
        if r.get("FTHG") and r.get("FTAG"):
            partite[indice(r["HomeTeam"], squadre), indice(r["AwayTeam"], squadre)] = {"gol": [int(r["FTHG"]), int(r["FTAG"])]}
    return partite


def applica(dati, nuove, adesso):
    """Aggiorna le partite sul posto e restituisce l'elenco delle novità."""
    novita, nomi = [], [s[0] for s in dati["squadre"]]
    orari = defaultdict(set)
    for p in dati["partite"]:
        v = nuove.get((p[1], p[2]), {})
        if "quando" in v:
            orari[p[0]].add(v["quando"])
    for p in dati["partite"]:
        v = nuove.get((p[1], p[2]))
        if not v:
            continue
        prima = list(p)
        p += [None] * (8 - len(p))
        if "gol" in v:
            p[4], p[5] = v["gol"]
        if p[4] is None and v.get("rinviata"):
            p[6] = p[7] = None
        elif p[4] is None and "quando" in v:
            q = v["quando"]
            # Prima degli anticipi ufficiali ESPN mette la stessa ora a tutta la giornata: in quel caso non è un orario vero
            if len(orari[p[0]]) >= 4 or q - adesso < timedelta(days=6):
                nuovo = [q.date().isoformat(), q.strftime("%H:%M")]
                if [p[3], p[6]] != nuovo:
                    p[3], p[6], p[7] = *nuovo, p[7] or "DAZN+?"  # se cambia solo l'orario, il canale resta
        while p[-1] is None:
            p.pop()
        if p != prima:
            novita.append(f"{nomi[p[1]]}-{nomi[p[2]]}: {prima[3:]} -> {p[3:]}")
    return novita


def scrivi(dati):
    j = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    FILE.write_text('{"aggiornato":%s,"squadre":%s,\n"partite":[\n%s],\n"storia":[\n%s]}\n' % (
        j(dati["aggiornato"]), j(dati["squadre"]), ",\n".join(map(j, dati["partite"])), ",\n".join(map(j, dati["storia"]))), "utf-8")


def main():
    dati = json.loads(FILE.read_text("utf-8"))
    adesso = datetime.now(ROMA)
    try:
        nuove = da_espn(dati["squadre"])
        if len(nuove) < 300:
            raise RuntimeError(f"solo {len(nuove)} partite")
    except Exception as e:
        print(f"::warning::ESPN non disponibile ({e}): uso la fonte di riserva")
        nuove = da_csv(dati["squadre"])
    print(len(nuove), "partite lette,", sum("gol" in v for v in nuove.values()), "con risultato")
    novita = applica(dati, nuove, adesso)
    print("\n".join(novita) or "Nessuna novità")
    # Una modifica almeno ogni 25 giorni: GitHub sospende gli aggiornamenti automatici dei progetti fermi da 60
    if novita or (adesso.date() - date.fromisoformat(dati["aggiornato"])).days >= 25:
        dati["aggiornato"] = adesso.date().isoformat()
        scrivi(dati)
    try:
        giocatori.aggiorna(dati, nuove, adesso, leggi, indice)
    except Exception as e:  # i voti non devono mai bloccare i risultati
        print(f"::warning::Voti non aggiornati: {e!r}")


if __name__ == "__main__":
    main()
