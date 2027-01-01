# SerieA2027

La Serie A 2026-27: classifica, quanto manca allo scudetto, schedina 1X2, orari e canali TV, difficoltà del calendario e cose strane.

Pagina amatoriale, non ufficiale e non collegata alla Lega Serie A o alle squadre.

| File | A cosa serve |
|---|---|
| `index.html` | La pagina |
| `motore.js` | I conti: classifica, probabilità, scudetto, catene di vittorie |
| `dati.json` | Partite, risultati, orari e storia degli ultimi 13 campionati |
| `giocatori.json` | Giocatori, ruoli e voti calcolati, giornata per giornata |
| `giocatori.py` | Calcola i voti dalle statistiche ESPN delle partite finite |
| `aggiorna.py` | Aggiorna risultati, date e orari; lo lancia GitHub Actions |

## Canali TV

DAZN trasmette tutte le partite. Le tre a giornata anche su Sky e NOW si segnano a mano in `dati.json`: l'ultimo valore della partita passa da `"DAZN+?"` a `"DAZN+Sky"` oppure a `"DAZN"`.

## Voti dei giocatori

Sono calcolati da noi e non sono quelli ufficiali del fantacalcio. Per correggere un ruolo cambia la lettera (P, D, C, A) del giocatore in `giocatori.json`: gli aggiornamenti la conservano.

## Fonti

Risultati e calendario: [openfootball](https://github.com/openfootball/italy) (pubblico dominio), ESPN, [Football Web Pages](https://www.footballwebpages.co.uk/italian-serie-a) e, di riserva, [football-data.co.uk](https://www.football-data.co.uk).
