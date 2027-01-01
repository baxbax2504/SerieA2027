// Conti del campionato: classifica, serie, previsioni, catene. Nessun accesso alla pagina.
// Una partita: [giornata, casa, ospite, data, golCasa, golOspite, ora]; senza gol = da giocare.
const Motore = (() => {
  const giocata = p => p[4] != null;

  function riga(t) { return { t, g: 0, v: 0, n: 0, s: 0, gf: 0, gs: 0, p: 0 } }

  function somma(r, f, s) {
    r.g++; r.gf += f; r.gs += s;
    if (f > s) { r.v++; r.p += 3 } else if (f === s) { r.n++; r.p++ } else r.s++;
  }

  // Ordine Serie A: punti, poi scontri diretti (solo se già giocati tutti), differenza reti, gol fatti
  function ordina(righe, partite) {
    const base = (a, b) => b.p - a.p || (b.gf - b.gs) - (a.gf - a.gs) || b.gf - a.gf || a.t - b.t;
    righe.sort(base);
    for (let i = 0; i < righe.length;) {
      let j = i + 1;
      while (j < righe.length && righe[j].p === righe[i].p) j++;
      const k = j - i;
      if (k > 1) {
        const ids = new Set(righe.slice(i, j).map(r => r.t));
        const sd = partite.filter(p => giocata(p) && ids.has(p[1]) && ids.has(p[2]));
        if (sd.length === k * (k - 1)) {
          const m = new Map([...ids].map(t => [t, riga(t)]));
          for (const p of sd) { somma(m.get(p[1]), p[4], p[5]); somma(m.get(p[2]), p[5], p[4]) }
          const d = r => m.get(r.t);
          righe.splice(i, k, ...righe.slice(i, j).sort((a, b) => d(b).p - d(a).p || (d(b).gf - d(b).gs) - (d(a).gf - d(a).gs) || base(a, b)));
        }
      }
      i = j;
    }
    return righe;
  }

  // dove: 'tutte' | 'casa' | 'fuori'; fino: ultima giornata da contare
  function classifica(partite, n, dove = 'tutte', fino = 99) {
    const r = Array.from({ length: n }, (_, t) => riga(t));
    const usate = partite.filter(p => giocata(p) && p[0] <= fino);
    for (const p of usate) {
      if (dove !== 'fuori') somma(r[p[1]], p[4], p[5]);
      if (dove !== 'casa') somma(r[p[2]], p[5], p[4]);
    }
    return ordina(r, dove === 'tutte' ? usate : []);
  }

  const perData = (a, b) => a[3] < b[3] ? -1 : a[3] > b[3] ? 1 : a[0] - b[0];

  // Risultati di una squadra in ordine di data: {e:'V'|'N'|'P', gf, gs, avv, casa, p}
  function cammino(partite, t) {
    return partite.filter(p => giocata(p) && (p[1] === t || p[2] === t)).sort(perData).map(p => {
      const casa = p[1] === t, gf = casa ? p[4] : p[5], gs = casa ? p[5] : p[4];
      return { e: gf > gs ? 'V' : gf === gs ? 'N' : 'P', gf, gs, avv: casa ? p[2] : p[1], casa, p };
    });
  }

  function caso(seme) { // generatore ripetibile: stessi dati, stessa previsione
    let a = seme >>> 0;
    return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 };
  }

  // Forza in attacco e in difesa, avvicinata alla media come se ogni squadra avesse K partite "normali" in più
  function forze(partite, n, K = 8) {
    const g = partite.filter(giocata);
    const mc = (g.reduce((s, p) => s + p[4], 0) + 1.45 * 40) / (g.length + 40);
    const mo = (g.reduce((s, p) => s + p[5], 0) + 1.2 * 40) / (g.length + 40);
    let att = Array(n).fill(1), dif = Array(n).fill(1);
    for (let giro = 0; giro < 12; giro++) {
      const fa = Array(n).fill(0), aa = Array(n).fill(0), fd = Array(n).fill(0), ad = Array(n).fill(0);
      for (const p of g) {
        const [, c, o, , x, y] = p;
        fa[c] += x; aa[c] += mc * dif[o]; fd[o] += x; ad[o] += mc * att[c];
        fa[o] += y; aa[o] += mo * dif[c]; fd[c] += y; ad[c] += mo * att[o];
      }
      const k = K * (mc + mo) / 2;
      att = fa.map((v, i) => (v + k) / (aa[i] + k)); dif = fd.map((v, i) => (v + k) / (ad[i] + k));
    }
    return { mc, mo, att, dif };
  }

  function unoXdue(f, c, o) {
    const a = f.mc * f.att[c] * f.dif[o], b = f.mo * f.att[o] * f.dif[c];
    const P = l => { const r = [Math.exp(-l)]; for (let i = 1; i < 11; i++) r.push(r[i - 1] * l / i); return r };
    const A = P(a), B = P(b); let u = 0, x = 0, d = 0;
    for (let i = 0; i < 11; i++) for (let j = 0; j < 11; j++) { const q = A[i] * B[j]; if (i > j) u += q; else if (i === j) x += q; else d += q }
    const s = u + x + d; return [u / s, x / s, d / s];
  }

  // Gioca il resto del campionato "giri" volte. Restituisce pos[t][posto] = quota, punti medi, punti di 1ª, 4ª e 17ª
  function simula(partite, n, { giri = 4000, K = 8, sigma = .2, seme = 2027, f = forze(partite, n, K) } = {}) {
    const r = caso(seme);
    const base = classifica(partite, n).sort((a, b) => a.t - b.t);
    const resto = partite.filter(p => !giocata(p));
    const pos = Array.from({ length: n }, () => Array(n).fill(0)), media = Array(n).fill(0);
    const gauss = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(6.283185307 * r());
    const pois = l => { const e = Math.exp(-l); let k = 0, q = r(); while (q > e) { k++; q *= r() } return k };
    const primi = [], quarti = [], salvi = [];
    const a = Array(n), d = Array(n), id = Array.from({ length: n }, (_, i) => i);
    const pt = Array(n), dr = Array(n), gf = Array(n), sp = Array(n);
    for (let z = 0; z < giri; z++) {
      for (let i = 0; i < n; i++) {
        a[i] = f.att[i] * Math.exp(sigma * gauss()); d[i] = f.dif[i] * Math.exp(sigma * gauss());
        pt[i] = base[i].p; dr[i] = base[i].gf - base[i].gs; gf[i] = base[i].gf; sp[i] = r();
      }
      for (const p of resto) {
        const c = p[1], o = p[2], x = pois(f.mc * a[c] * d[o]), y = pois(f.mo * a[o] * d[c]);
        if (x > y) pt[c] += 3; else if (x < y) pt[o] += 3; else { pt[c]++; pt[o]++ }
        dr[c] += x - y; dr[o] += y - x; gf[c] += x; gf[o] += y;
      }
      id.sort((i, j) => pt[j] - pt[i] || dr[j] - dr[i] || gf[j] - gf[i] || sp[j] - sp[i]);
      // A pari punti per il primo posto c'è lo spareggio: qui si tira a sorte
      if (resto.length && pt[id[0]] === pt[id[1]] && r() < .5) { const t = id[0]; id[0] = id[1]; id[1] = t }
      id.forEach((t, i) => { pos[t][i]++; media[t] += pt[t] });
      primi.push(pt[id[0]]); quarti.push(pt[id[3]]); salvi.push(pt[id[n - 4]]);
    }
    const med = v => v.sort((x, y) => x - y)[v.length >> 1];
    return { pos: pos.map(v => v.map(x => x / giri)), media: media.map(x => x / giri), primi: med(primi), quarti: med(quarti), salvi: med(salvi), giri };
  }

  // Quanto manca alla prima: punti (suoi + persi dalle altre) per la certezza, e prima giornata possibile
  function scudetto(partite, n, tot = 38) {
    const c = classifica(partite, n), a = c[0], max = r => r.p + 3 * (tot - r.g);
    const riv = c.slice(1).reduce((m, r) => max(r) > max(m) ? r : m, c[1]);
    const manca = Math.max(0, max(riv) + 1 - a.p);
    let k = 0;
    while (k < tot - a.g && c.slice(1).some(r => r.p + 3 * (tot - r.g - Math.min(k, tot - r.g)) >= a.p + 3 * k)) k++;
    return { c, prima: a, rivale: riv, manca, fra: k, restano: tot - a.g, deciso: manca === 0 };
  }

  // "Proprietà transitiva": la catena di vittorie più corta che porta da una squadra all'altra
  function catena(partite, da, a) {
    const vinte = new Map();
    for (const p of partite) if (giocata(p) && p[4] !== p[5]) {
      const [v, l] = p[4] > p[5] ? [p[1], p[2]] : [p[2], p[1]];
      if (!vinte.has(v)) vinte.set(v, []); vinte.get(v).push([l, p]);
    }
    const prec = new Map([[da, null]]), coda = [da];
    while (coda.length) {
      const t = coda.shift();
      if (t === a) { const r = []; let q = a; while (prec.get(q)) { const [x, p] = prec.get(q); r.unshift({ v: x, l: q, p }); q = x } return r }
      for (const [l, p] of vinte.get(t) || []) if (!prec.has(l)) { prec.set(l, [t, p]); coda.push(l) }
    }
    return null;
  }

  return { giocata, classifica, cammino, perData, forze, unoXdue, simula, scudetto, catena, caso };
})();
if (typeof module !== 'undefined') module.exports = Motore;
