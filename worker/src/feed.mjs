// Lettura dei due feed GTFS-Realtime di GTT (mezzi e previsioni) e riassunto per il sito.
// Pura: niente rete. La usano il Worker (worker/src/index.mjs) e tests/worker.test.mjs.
// Regole uguali all'app iOS (arrivaTO/LineMap/VehicleFeed.swift, arrivaTO/Reliability/TripUpdateFeed.swift).

class Lettore {
  constructor(bytes) {
    this.b = bytes;
    this.i = 0;
    this.dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  }
  get altro() { return this.i < this.b.length; }
  varint() {
    let v = 0, molt = 1;
    for (let n = 0; n < 10; n++) {
      if (this.i >= this.b.length) throw new Error("varint troncato");
      const x = this.b[this.i++];
      v += (x & 0x7f) * molt;
      if (x < 0x80) return v;
      molt *= 128;
    }
    throw new Error("varint troppo lungo");
  }
  tag() { const t = this.varint(); return { campo: Math.floor(t / 8), tipo: t % 8 }; }
  pezzo() {
    const n = this.varint();
    if (this.i + n > this.b.length) throw new Error("campo troncato");
    const p = this.b.subarray(this.i, this.i + n);
    this.i += n;
    return p;
  }
  testo() { return new TextDecoder().decode(this.pezzo()); }
  float() {
    if (this.i + 4 > this.b.length) throw new Error("float troncato");
    const v = this.dv.getFloat32(this.i, true);
    this.i += 4;
    return v;
  }
  salta(tipo) {
    if (tipo === 0) this.varint();
    else if (tipo === 1) this.i += 8;
    else if (tipo === 2) this.pezzo();
    else if (tipo === 5) this.i += 4;
    else throw new Error("tipo di campo sconosciuto " + tipo);
    if (this.i > this.b.length) throw new Error("campo troncato");
  }
}

// Ogni messaggio: { campo: funzione(lettore) }; i campi non elencati si saltano.
function leggi(bytes, campi) {
  const r = new Lettore(bytes);
  while (r.altro) {
    const t = r.tag();
    const f = campi[t.campo];
    if (f && f.tipo === t.tipo) f.leggi(r);
    else r.salta(t.tipo);
  }
}

const vuoto = (s) => (s ? s : null);

function corsa(bytes) {
  const c = { tripId: null, routeId: null };
  leggi(bytes, {
    1: { tipo: 2, leggi: (r) => { c.tripId = vuoto(r.testo()); } },
    5: { tipo: 2, leggi: (r) => { c.routeId = vuoto(r.testo()); } },
  });
  return c;
}

// Un mezzo del feed: { routeId, tripId, lat, lon } oppure null se manca la linea o l'ora (come l'app).
function mezzo(bytes) {
  const m = { routeId: null, tripId: null, lat: 0, lon: 0, ora: null };
  leggi(bytes, {
    1: { tipo: 2, leggi: (r) => Object.assign(m, corsa(r.pezzo())) },
    2: { tipo: 2, leggi: (r) => leggi(r.pezzo(), {
      1: { tipo: 5, leggi: (q) => { m.lat = q.float(); } },
      2: { tipo: 5, leggi: (q) => { m.lon = q.float(); } },
    }) },
    5: { tipo: 0, leggi: (r) => { m.ora = r.varint(); } },
  });
  return m.routeId && m.ora != null ? m : null;
}

export function leggiMezzi(bytes) {
  const mezzi = [];
  leggi(bytes, {
    2: { tipo: 2, leggi: (r) => leggi(r.pezzo(), {
      4: { tipo: 2, leggi: (q) => { const m = mezzo(q.pezzo()); if (m) mezzi.push(m); } },
    }) },
  });
  return mezzi;
}

export function leggiPrevisioni(bytes) {
  const corse = new Set();
  leggi(bytes, {
    2: { tipo: 2, leggi: (r) => leggi(r.pezzo(), {
      3: { tipo: 2, leggi: (q) => leggi(q.pezzo(), {
        1: { tipo: 2, leggi: (t) => { const c = corsa(t.pezzo()); if (c.tripId) corse.add(c.tripId); } },
      }) },
    }) },
  });
  return [...corse];
}

// Falso per i mezzi che GTT manda a latitudine e longitudine zero e per i valori che non sono un posto sulla Terra.
export function haPosizione(m) {
  return Number.isFinite(m.lat) && Number.isFinite(m.lon) && Math.abs(m.lat) <= 90 && Math.abs(m.lon) <= 180
    && (m.lat !== 0 || m.lon !== 0);
}

// Linea del feed «16CDU» → «16CD», confrontabile con la linea di Muoversi a Torino senza spazi e in maiuscolo.
export function lineaFeed(routeId) {
  const r = routeId.endsWith("U") ? routeId.slice(0, -1) : routeId;
  return r.replace(/\s+/g, "").toUpperCase();
}

// Quello che serve al sito, piccolo. alle* in secondi (epoch), null se quel feed non ha risposto.
export function riassunto(mezzi, mezziAlle, previste, previsioniAlle) {
  const inViaggio = new Set(), senzaPosizione = new Set(), lineeSenzaCorsa = new Set();
  for (const m of mezzi || []) {
    if (m.tripId) (haPosizione(m) ? inViaggio : senzaPosizione).add(m.tripId);
    else if (haPosizione(m)) lineeSenzaCorsa.add(lineaFeed(m.routeId));
  }
  for (const id of inViaggio) senzaPosizione.delete(id);
  const ok = mezzi != null && mezziAlle != null;
  return {
    mezziAlle: ok ? mezziAlle : null,
    corseInViaggio: ok ? [...inViaggio].sort() : [],
    corseSenzaPosizione: ok ? [...senzaPosizione].sort() : [],
    lineeSenzaCorsa: ok ? [...lineeSenzaCorsa].sort() : [],
    previsioniAlle: previste != null && previsioniAlle != null ? previsioniAlle : null,
    corsePreviste: previste != null && previsioniAlle != null ? [...previste].sort() : [],
  };
}
