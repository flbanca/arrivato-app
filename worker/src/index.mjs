// Worker «arrivato-mezzi»: legge i due feed aperti di GTT (mezzi e previsioni) e dà al sito un riassunto
// in JSON, con CORS. Il browser non può leggere i feed GTT da solo: non hanno Access-Control-Allow-Origin.
// Una lettura ogni 25 secondi al massimo per ogni copia del Worker, condivisa da tutti i visitatori.
// Decisione: flbanca/arrivato docs/decisions/2026-12-13-worker-mezzi-sito.md
import { leggiMezzi, leggiPrevisioni, riassunto } from "./feed.mjs";

const MEZZI = "https://percorsieorari.gtt.to.it/das_gtfsrt/vehicle_position.aspx";
const PREVISIONI = "https://percorsieorari.gtt.to.it/das_gtfsrt/trip_update.aspx";
const UA = "arrivaTO-site/1.0 (Cloudflare Worker; unofficial; +https://arriva-to.it/)";
const CACHE_MS = 25000;
const ATTESA_MS = 8000;
const ORIGINI = new Set(["https://arriva-to.it", "https://www.arriva-to.it", "http://localhost:8765"]);

let ultimo = null; // { quando, corpo }
let inCorso = null;

async function scarica(url) {
  try {
    const r = await fetch(url, { headers: { "User-Agent": UA }, signal: AbortSignal.timeout(ATTESA_MS) });
    if (!r.ok) return null;
    return new Uint8Array(await r.arrayBuffer());
  } catch {
    return null;
  }
}

async function leggiTutto() {
  const [bm, bp] = await Promise.all([scarica(MEZZI), scarica(PREVISIONI)]);
  const adesso = Math.floor(Date.now() / 1000);
  let mezzi = null, previste = null;
  try { if (bm) mezzi = leggiMezzi(bm); } catch { mezzi = null; }
  try { if (bp) previste = leggiPrevisioni(bp); } catch { previste = null; }
  return JSON.stringify(riassunto(mezzi, mezzi ? adesso : null, previste, previste ? adesso : null));
}

async function corpo() {
  if (ultimo && Date.now() - ultimo.quando < CACHE_MS) return ultimo.corpo;
  if (!inCorso) {
    inCorso = leggiTutto().then((c) => { ultimo = { quando: Date.now(), corpo: c }; return c; })
      .finally(() => { inCorso = null; });
  }
  return inCorso;
}

export default {
  async fetch(richiesta) {
    const origine = richiesta.headers.get("Origin");
    const cors = ORIGINI.has(origine) ? { "Access-Control-Allow-Origin": origine, "Vary": "Origin" } : {};
    if (richiesta.method === "OPTIONS") return new Response(null, { status: 204, headers: { ...cors, "Access-Control-Allow-Methods": "GET" } });
    if (richiesta.method !== "GET") return new Response("Solo GET", { status: 405 });
    const url = new URL(richiesta.url);
    if (url.pathname !== "/" && url.pathname !== "/mezzi.json") return new Response("Non trovato", { status: 404 });
    return new Response(await corpo(), {
      headers: { ...cors, "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=20" },
    });
  },
};
