// Arrivi affidabili sul sito: gli stessi casi dei test dell'app iOS 1.7
// (arrivaTOTests/ArrivalVerdictTests.swift e StopHeroChoiceTests.swift), più il lettore dei feed del Worker.
// In CI girano con TZ=America/New_York.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dettaglioNessunMezzo, passaggi, primoAffidabile, verdetto } from "../arrivi/logica.mjs";
import { haPosizione, leggiMezzi, leggiPrevisioni, lineaFeed, riassunto } from "../worker/src/feed.mjs";

// 12 dicembre 2026, 9:00 a Torino = 8:00 UTC.
const ADESSO = Date.UTC(2026, 11, 12, 8, 0, 0) / 1000;
const CORSA = "28568429U";

function arrivo({ live = false, minuti = 5, linea = "16 CD", corsa = CORSA, id = "a" } = {}) {
  return { id, linea, direzione: "Piazza Sabotino", arrivo: ADESSO + minuti * 60, live, corsa };
}

function mezzo({ route = "16CDU", trip = CORSA, inStrada = true } = {}) {
  return { routeId: route, tripId: trip, lat: inStrada ? 45.07 : 0, lon: inStrada ? 7.68 : 0, ora: ADESSO };
}

// Tutti e due i feed letti `eta` secondi fa.
function prove(mezzi = [], previste = [], { etaMezzi = 10, etaPrevisioni = 10 } = {}) {
  return riassunto(mezzi, ADESSO - etaMezzi, previste, ADESSO - etaPrevisioni);
}

const v = (a, p) => verdetto(a, ADESSO, p);

// Regole
test("in arrivo: il mezzo della corsa ha la posizione", () => assert.equal(v(arrivo(), prove([mezzo()])), "inArrivo"));
test("in arrivo vince su live", () => assert.equal(v(arrivo({ live: true }), prove([mezzo()])), "inArrivo"));
test("live: tempo reale senza mezzo", () => assert.equal(v(arrivo({ live: true }), prove()), "live"));
test("live: anche senza nessuna prova", () => assert.equal(v(arrivo({ live: true }), null), "live"));
test("previsto: mezzo della corsa senza posizione", () => assert.equal(v(arrivo(), prove([mezzo({ inStrada: false })])), "previsto"));
test("previsto: corsa nelle previsioni", () => assert.equal(v(arrivo(), prove([], [CORSA])), "previsto"));
test("previsto: bastano le previsioni anche senza il feed dei mezzi", () => {
  assert.equal(v(arrivo(), riassunto(null, null, [CORSA], ADESSO)), "previsto");
});
test("nessun mezzo: la corsa non è in nessuno dei due feed", () => {
  assert.equal(v(arrivo(), prove([mezzo({ trip: "99999999U" })], ["11111111U"])), "nessunMezzo");
});
test("nessun mezzo: proprio a 12 minuti", () => assert.equal(v(arrivo({ minuti: 12 }), prove()), "nessunMezzo"));
test("nessun mezzo: un feed un po' nel futuro conta come fresco", () => {
  assert.equal(v(arrivo(), prove([], [], { etaMezzi: -60 })), "nessunMezzo");
});
test("nessun mezzo: un mezzo anonimo della linea senza posizione non protegge", () => {
  assert.equal(v(arrivo(), prove([mezzo({ trip: null, inStrada: false })])), "nessunMezzo");
});
test("nessun mezzo: un mezzo anonimo di un'altra linea non protegge", () => {
  assert.equal(v(arrivo(), prove([mezzo({ route: "16U", trip: null })])), "nessunMezzo");
});
test("solo orario: negli altri casi", () => assert.equal(v(arrivo({ minuti: 30 }), prove()), "soloOrario"));

// Senza prove valide il sito fa come prima
test("prudenza: manca il feed dei mezzi", () => assert.equal(v(arrivo(), riassunto(null, null, [], ADESSO)), "soloOrario"));
test("prudenza: feed dei mezzi vecchio di 91 secondi", () => assert.equal(v(arrivo(), prove([], [], { etaMezzi: 91 })), "soloOrario"));
test("prudenza: a 90 secondi è ancora fresco", () => assert.equal(v(arrivo(), prove([], [], { etaMezzi: 90 })), "nessunMezzo"));
test("prudenza: mancano le previsioni", () => assert.equal(v(arrivo(), riassunto([], ADESSO, null, null)), "soloOrario"));
test("prudenza: previsioni vecchie di 91 secondi", () => assert.equal(v(arrivo(), prove([], [], { etaPrevisioni: 91 })), "soloOrario"));
test("prudenza: nessuna prova", () => assert.equal(v(arrivo(), null), "soloOrario"));
test("un feed dei mezzi vecchio non dà «in arrivo»", () => {
  assert.equal(v(arrivo({ live: true }), prove([mezzo()], [], { etaMezzi: 91 })), "live");
  assert.equal(v(arrivo(), prove([mezzo()], [], { etaMezzi: 91 })), "soloOrario");
});
test("previsioni vecchie non danno «previsto»", () => {
  assert.equal(v(arrivo(), prove([], [CORSA], { etaPrevisioni: 91 })), "soloOrario");
});

// Casi che devono restare «solo orario»
test("a 13 minuti resta solo orario", () => assert.equal(v(arrivo({ minuti: 13 }), prove()), "soloOrario"));
test("linea con un mezzo anonimo in strada resta solo orario", () => {
  assert.equal(v(arrivo(), prove([mezzo({ trip: null })])), "soloOrario");
});
test("mezzo anonimo: «9U» è la linea 9, «19U» no", () => {
  assert.equal(v(arrivo({ linea: "9" }), prove([mezzo({ route: "9U", trip: null })])), "soloOrario");
  assert.equal(v(arrivo({ linea: "9" }), prove([mezzo({ route: "19U", trip: null })])), "nessunMezzo");
  assert.equal(v(arrivo({ linea: "9" }), prove([mezzo({ route: "9", trip: null })])), "soloOrario");
});
test("senza corsa resta solo orario", () => assert.equal(v(arrivo({ corsa: null }), prove()), "soloOrario"));

// Il primo affidabile
test("il primo affidabile salta la riga senza mezzo", () => {
  const fantasma = arrivo({ minuti: 3, id: "fantasma" });
  const dopo = arrivo({ minuti: 8, corsa: "22222222U", id: "dopo" });
  assert.equal(primoAffidabile([fantasma, dopo], ADESSO, prove([], ["22222222U"])).id, "dopo");
});
test("nessun primo affidabile se sono tutte senza mezzo", () => {
  const righe = [arrivo({ minuti: 3, id: "a" }), arrivo({ minuti: 6, corsa: "33333333U", id: "b" })];
  assert.equal(primoAffidabile(righe, ADESSO, prove()), null);
});
test("il primo affidabile salta le righe già passate", () => {
  const passata = arrivo({ live: true, minuti: -2, id: "passata" });
  const dopo = arrivo({ live: true, minuti: 4, id: "dopo" });
  assert.equal(primoAffidabile([passata, dopo], ADESSO, null).id, "dopo");
});
test("senza prove il primo affidabile è il primo in arrivo", () => {
  const righe = [arrivo({ minuti: 3, id: "a" }), arrivo({ minuti: 6, id: "b" })];
  assert.equal(primoAffidabile(righe, ADESSO, null).id, "a");
});
test("dettaglio: orario di Torino e linea", () => {
  assert.equal(dettaglioNessunMezzo(arrivo({ minuti: 20 })), "Orario 09:20 · 16 CD");
});

// Muoversi a Torino → corsa senza «gtt:»
test("passaggi tiene la corsa senza il prefisso gtt:", () => {
  const riga = { realtime: false, scheduledArrival: 9 * 3600 + 300, serviceDay: ADESSO - 9 * 3600, headsign: "X",
    trip: { gtfsId: "gtt:28568429U", route: { shortName: "16 CD" } } };
  assert.equal(passaggi([riga], ADESSO)[0].corsa, CORSA);
});

// Lettore dei feed (campioni veri del 13/12/2026)
test("lettore: mezzi e previsioni dai campioni veri", () => {
  const mezzi = leggiMezzi(new Uint8Array(readFileSync(new URL("./gtt_dati/vehicle_position.pb", import.meta.url))));
  const previste = leggiPrevisioni(new Uint8Array(readFileSync(new URL("./gtt_dati/trip_update.pb", import.meta.url))));
  assert.ok(mezzi.length > 100);
  assert.ok(previste.length > 100);
  assert.deepEqual(mezzi[0], { routeId: "2U", tripId: "28610476U", lat: mezzi[0].lat, lon: mezzi[0].lon, ora: 1797152718 });
  assert.ok(haPosizione(mezzi[0]));
  const r = riassunto(mezzi, 1, previste, 1);
  assert.ok(r.lineeSenzaCorsa.includes("9"));
});
test("lettore: dati rotti danno errore, non un elenco a metà", () => {
  assert.throws(() => leggiMezzi(new Uint8Array([0x12, 0x40, 0x01])));
});
test("lineaFeed e posizione a zero", () => {
  assert.equal(lineaFeed("16CDU"), "16CD");
  assert.equal(lineaFeed("M1"), "M1");
  assert.equal(haPosizione({ lat: 0, lon: 0 }), false);
  assert.equal(haPosizione({ lat: NaN, lon: 7 }), false);
});
test("riassunto: una corsa vista con posizione non è anche senza posizione", () => {
  const r = riassunto([mezzo(), mezzo({ inStrada: false })], 1, [], 1);
  assert.deepEqual([r.corseInViaggio, r.corseSenzaPosizione], [[CORSA], []]);
});
