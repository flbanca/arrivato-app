// Arrivi in fermata sul sito: la parte di calcolo, senza pagina né rete.
// La usano arrivi.mjs (nel browser) e tests/arrivi.test.mjs (con node --test).
// Spec: docs/superpowers/specs/2026-12-13-arrivi-sito-design.md nel repo flbanca/arrivato.

export const ENDPOINT = "https://plan.muoversiatorino.it/otp/routers/mato/index/graphql";

// Passaggi delle prossime 3 ore: mostriamo quelli della prossima ora; se non ce ne sono,
// diciamo qual è il primo dopo.
export const QUERY = `query Arrivi($id: String!) {
  stop(id: $id) {
    code
    stoptimesWithoutPatterns(numberOfDepartures: 24, timeRange: 10800) {
      realtime realtimeState scheduledArrival realtimeArrival serviceDay headsign
      trip { route { shortName } }
    }
  }
}`;

export const MASSIMO = 12;
export const ORIZZONTE = 3600; // secondi: «la prossima ora»
export const CACHE = 25; // secondi: come l'app
export const AGGIORNA = 30; // secondi, solo con la pagina visibile

export function corpoRichiesta(codice) {
  return JSON.stringify({ query: QUERY, variables: { id: "gtt:" + codice } });
}

export function pulisci(s) {
  return String(s || "").toLowerCase().normalize("NFD").replace(/\p{Diacritic}/gu, "")
    .replace(/[^a-z0-9]+/g, " ").trim();
}

// fermate: [[codice, nome, via, [linee]], ...] da arrivi/fermate.json.
export function fermata(fermate, codice) {
  const c = String(codice || "").trim();
  const f = fermate.find((x) => x[0] === c);
  return f ? { codice: f[0], nome: f[1], via: f[2], linee: f[3] } : null;
}

// Suggerimenti per quello che si scrive: il numero esatto per primo, poi i numeri che iniziano così;
// per i nomi, ogni parola deve comparire nel nome o nella via, e vincono i nomi che iniziano così.
export function cerca(fermate, testo, massimo = 8) {
  const q = pulisci(testo);
  if (!q) return [];
  let trovate;
  if (/^\d+$/.test(q)) {
    trovate = fermate.filter((f) => f[0].startsWith(q))
      .sort((a, b) => (a[0] === q ? -1 : b[0] === q ? 1 : a[0].length - b[0].length || a[0].localeCompare(b[0])));
  } else {
    const parole = q.split(" ");
    trovate = fermate
      .map((f) => ({ f, nome: pulisci(f[1]), tutto: pulisci(f[1] + " " + f[2]) }))
      .filter((x) => parole.every((p) => x.tutto.split(" ").some((w) => w.startsWith(p))))
      .sort((a, b) => {
        const ia = a.nome.startsWith(q) ? 0 : 1;
        const ib = b.nome.startsWith(q) ? 0 : 1;
        return ia - ib || a.nome.length - b.nome.length || a.nome.localeCompare(b.nome) || a.f[0].localeCompare(b.f[0]);
      })
      .map((x) => x.f);
  }
  return trovate.slice(0, massimo).map((f) => ({ codice: f[0], nome: f[1], via: f[2], linee: f[3] }));
}

const MINUSCOLE = new Set(["di", "del", "della", "dei", "delle", "da", "dal", "e", "al", "alla"]);
const ACCENTI = { a: "à", e: "è", i: "ì", o: "ò", u: "ù" };

// «MIRAFIORI SUD, P.LE CAIO MARIO» → «Mirafiori Sud»; «CITTA' GIARDINO» → «Città Giardino».
export function direzione(grezza) {
  const prima = String(grezza || "").split(",")[0].trim().toLowerCase()
    .replace(/([aeiou])'(?=\s|$)/g, (_, v) => ACCENTI[v]);
  return prima.split(/\s+/).filter(Boolean)
    .map((w, i) => (i > 0 && MINUSCOLE.has(w) ? w : w.charAt(0).toUpperCase() + w.slice(1)))
    .join(" ");
}

// Righe di Muoversi a Torino → passaggi ordinati. adesso in secondi (epoch).
export function passaggi(righe, adesso) {
  return (righe || [])
    .map((r) => {
      const linea = r && r.trip && r.trip.route && r.trip.route.shortName;
      if (!linea || !r.serviceDay || r.scheduledArrival == null) return null;
      const arrivo = r.serviceDay + (r.realtimeArrival != null ? r.realtimeArrival : r.scheduledArrival);
      const live = r.realtime === true || String(r.realtimeState || "").toUpperCase() === "UPDATED";
      return { linea, direzione: direzione(r.headsign), arrivo, live };
    })
    .filter((p) => p && p.arrivo - adesso > -60)
    .sort((a, b) => a.arrivo - b.arrivo || a.linea.localeCompare(b.linea));
}

// Quello da mostrare: i passaggi della prossima ora (al massimo MASSIMO), oppure il primo dopo.
export function daMostrare(tutti, adesso) {
  const vicini = tutti.filter((p) => p.arrivo - adesso <= ORIZZONTE).slice(0, MASSIMO);
  return { vicini, primoDopo: vicini.length ? null : tutti[0] || null };
}

// «ora», «1′», «12′», come l'app.
export function minuti(arrivo, adesso) {
  const s = arrivo - adesso;
  if (s <= 0) return "ora";
  return Math.ceil(s / 60) + "′";
}

const ORA_TORINO = new Intl.DateTimeFormat("it-IT", { timeZone: "Europe/Rome", hour: "2-digit", minute: "2-digit" });

// Sempre l'ora di Torino, qualunque sia il fuso del telefono.
export function oraTorino(arrivo) {
  return ORA_TORINO.format(new Date(arrivo * 1000));
}

// ?fermata=376 → "376"; tutto il resto → null.
export function codiceDaIndirizzo(search) {
  const v = new URLSearchParams(search || "").get("fermata");
  return v && /^\d{1,6}$/.test(v.trim()) ? v.trim() : null;
}
