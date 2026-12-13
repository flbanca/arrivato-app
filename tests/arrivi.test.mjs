// Prove della parte di calcolo degli arrivi sul sito. In CI girano con TZ=America/New_York:
// gli orari devono restare quelli di Torino.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  cerca, codiceDaIndirizzo, corpoRichiesta, daMostrare, direzione, fermata, minuti, oraTorino, passaggi, pulisci,
} from "../arrivi/logica.mjs";

const FERMATE = [
  ["376", "Politecnico", "C. Duca degli Abruzzi - Politecnico", ["10", "33", "58"]],
  ["3760", "Politecnico Nord", "", ["10"]],
  ["37", "Politecnico Sud", "", ["4"]],
  ["253", "Porta Nuova", "Porta Nuova - M1 - Stazione", ["4", "11"]],
  ["1294", "Piazza Solferino", "", ["13"]],
  ["600", "Porta Palazzo", "Piazza della Repubblica", ["4"]],
  ["9001", "Città Giardino", "", ["58/"]],
];

// 13 dicembre 2026, mezzanotte a Torino (CET, UTC+1) = 12 dicembre 23:00 UTC.
const GIORNO = Date.UTC(2026, 11, 12, 23, 0, 0) / 1000;

test("pulisci toglie accenti, maiuscole e segni", () => {
  assert.equal(pulisci("Città  Giardino!"), "citta giardino");
});

test("cerca per numero: prima il numero esatto, poi quelli che iniziano così", () => {
  assert.deepEqual(cerca(FERMATE, "37").map((f) => f.codice), ["37", "376", "3760"]);
  assert.deepEqual(cerca(FERMATE, " 376 ").map((f) => f.codice), ["376", "3760"]);
});

test("cerca per nome: tutte le parole, nomi che iniziano così per primi", () => {
  assert.deepEqual(cerca(FERMATE, "porta").map((f) => f.codice), ["253", "600"]);
  assert.deepEqual(cerca(FERMATE, "porta pal").map((f) => f.codice), ["600"]);
  assert.deepEqual(cerca(FERMATE, "citta").map((f) => f.codice), ["9001"]);
  assert.deepEqual(cerca(FERMATE, "stazione").map((f) => f.codice), ["253"]);
  assert.deepEqual(cerca(FERMATE, ""), []);
});

test("cerca si ferma al massimo", () => {
  assert.equal(cerca(FERMATE, "p", 2).length, 2);
});

test("fermata trova per codice esatto", () => {
  assert.equal(fermata(FERMATE, "376").nome, "Politecnico");
  assert.equal(fermata(FERMATE, "9999"), null);
});

test("direzione come nell'app, con gli accenti giusti", () => {
  assert.equal(direzione("MIRAFIORI SUD, P.LE CAIO MARIO"), "Mirafiori Sud");
  assert.equal(direzione("CITTA' GIARDINO, VIA GROSSO"), "Città Giardino");
  assert.equal(direzione("PIAZZA DELLA REPUBBLICA"), "Piazza della Repubblica");
  assert.equal(direzione(""), "");
});

function riga(linea, secondi, { live = false, ritardo = 0, testa = "COLLEGNO, STAZIONE" } = {}) {
  return { realtime: live, realtimeState: live ? "UPDATED" : "SCHEDULED", scheduledArrival: secondi,
    realtimeArrival: secondi + ritardo, serviceDay: GIORNO, headsign: testa, trip: { route: { shortName: linea } } };
}

test("passaggi ordinati, con live e direzione, e senza quelli passati da più di un minuto", () => {
  const adesso = GIORNO + 9 * 3600; // 9:00 a Torino
  const righe = [
    riga("10", 9 * 3600 + 600),
    riga("33", 9 * 3600 + 120, { live: true, ritardo: 60 }),
    riga("58", 9 * 3600 - 300),
    { headsign: "SENZA LINEA" },
  ];
  const p = passaggi(righe, adesso);
  assert.deepEqual(p.map((x) => x.linea), ["33", "10"]);
  assert.equal(p[0].live, true);
  assert.equal(p[0].arrivo, adesso + 180);
  assert.equal(p[0].direzione, "Collegno");
});

test("daMostrare: la prossima ora, al massimo 12", () => {
  const adesso = GIORNO + 9 * 3600;
  const tanti = Array.from({ length: 20 }, (_, i) => ({ linea: "4", direzione: "", arrivo: adesso + i * 120, live: false }));
  const r = daMostrare(tanti, adesso);
  assert.equal(r.vicini.length, 12);
  assert.equal(r.primoDopo, null);
});

test("daMostrare: niente nella prossima ora, ecco il primo dopo", () => {
  const adesso = GIORNO + 1 * 3600;
  const tardi = [{ linea: "N4", direzione: "", arrivo: adesso + 7200, live: false }];
  const r = daMostrare(tardi, adesso);
  assert.deepEqual(r.vicini, []);
  assert.equal(r.primoDopo.linea, "N4");
  assert.deepEqual(daMostrare([], adesso), { vicini: [], primoDopo: null });
});

test("minuti come l'app: ora, poi minuti arrotondati in su", () => {
  assert.equal(minuti(100, 100), "ora");
  assert.equal(minuti(90, 100), "ora");
  assert.equal(minuti(101, 100), "1′");
  assert.equal(minuti(100 + 61, 100), "2′");
});

test("oraTorino usa il fuso di Torino anche fuori dall'Italia", () => {
  assert.equal(oraTorino(GIORNO + 21 * 3600 + 5 * 60), "21:05");
  // Ora legale: 1 luglio 2026, 8:30 a Torino = 6:30 UTC.
  assert.equal(oraTorino(Date.UTC(2026, 6, 1, 6, 30) / 1000), "08:30");
});

test("codiceDaIndirizzo accetta solo numeri di fermata", () => {
  assert.equal(codiceDaIndirizzo("?fermata=376"), "376");
  assert.equal(codiceDaIndirizzo("?fermata=abc"), null);
  assert.equal(codiceDaIndirizzo("?fermata=1234567"), null);
  assert.equal(codiceDaIndirizzo(""), null);
});

test("corpoRichiesta chiede la fermata con il prefisso gtt:", () => {
  const corpo = JSON.parse(corpoRichiesta("376"));
  assert.equal(corpo.variables.id, "gtt:376");
  assert.match(corpo.query, /stoptimesWithoutPatterns/);
});
