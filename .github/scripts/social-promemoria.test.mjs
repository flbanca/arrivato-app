// .github/scripts/social-promemoria.test.mjs
// TZ=America/New_York node --test .github/scripts/social-promemoria.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { inAttesa, quando, testo, chiavi, decidi } from "./social-promemoria.mjs";

const now = new Date("2026-12-05T08:00:00+01:00");
const post = (o) => ({ publish: "automatica", status: "scheduled", type: "feed", image: "img/x.jpg", caption: "ok", ...o });

test("post da approvare entro 48 ore", () => {
  const s = inAttesa([post({ id: "a", publish_at: "2026-12-06T10:00:00+01:00", check_before: ["data"], approved: false })], now);
  assert.deepEqual(s.attesa.map((p) => p.id), ["a"]);
  assert.deepEqual(s.attesa[0].motivi, ["data"]);
  assert.equal(s.attesa[0].immagine, "img/x.jpg");
});

test("approvato, troppo lontano o già troppo in ritardo: niente", () => {
  const s = inAttesa([
    post({ id: "ok", publish_at: "2026-12-06T10:00:00+01:00", check_before: ["data"], approved: true }),
    post({ id: "lontano", publish_at: "2026-12-08T10:00:00+01:00", check_before: ["data"] }),
    post({ id: "tardi", publish_at: "2026-12-04T12:00:00+01:00", check_before: ["data"] }),
  ], now);
  assert.deepEqual(s.attesa, []);
});

test("segnaposto nella didascalia anche se approvato", () => {
  const s = inAttesa([post({ id: "tag", publish_at: "2026-12-05T11:00:00+01:00", caption: "ciao @{{profilo}}", approved: true })], now);
  assert.deepEqual(s.attesa[0].motivi, ["segnaposto {{…}} nella didascalia"]);
});

test("saltati negli ultimi 7 giorni, solo con un errore", () => {
  const s = inAttesa([
    post({ id: "s1", status: "skipped", error: "in ritardo, non pubblicato", publish_at: "2026-12-04T12:30:00+01:00" }),
    post({ id: "voluto", status: "skipped", note: "sostituito dal reel", publish_at: "2026-12-04T12:30:00+01:00" }),
    post({ id: "vecchio", status: "skipped", error: "in ritardo, non pubblicato", publish_at: "2026-11-20T12:30:00+01:00" }),
  ], now);
  assert.deepEqual(s.saltati.map((p) => p.id), ["s1"]);
});

test("ore di Torino anche su un Mac americano", () => {
  assert.match(quando("2026-12-05T18:15:00+01:00"), /18:15/);
});

test("testo con sezioni, link immagine e marcatore", () => {
  const s = { attesa: [{ id: "a", at: "2026-12-06T10:00:00+01:00", motivi: ["data"], immagine: "img/x.jpg" }], saltati: [{ id: "b", at: "2026-12-04T12:30:00+01:00", motivi: ["in ritardo, non pubblicato"] }] };
  const t = testo(s, "https://arriva-to.it/social/");
  assert.match(t, /## Da approvare/);
  assert.match(t, /\(https:\/\/arriva-to\.it\/social\/img\/x\.jpg\)/);
  assert.match(t, /## Saltati negli ultimi 7 giorni/);
  assert.match(t, /<!-- ids: a:a,s:b -->$/);
  assert.deepEqual(chiavi(s), ["a:a", "s:b"]);
});

const s1 = { attesa: [{ id: "a", at: "2026-12-06T10:00:00+01:00", motivi: ["data"] }], saltati: [] };
const vuoto = { attesa: [], saltati: [] };

test("decidi: nessuna issue e qualcosa da dire, la crea", () => {
  assert.deepEqual(decidi(null, s1, "corpo"), { azione: "crea" });
});

test("decidi: niente da dire e issue aperta, la chiude", () => {
  assert.deepEqual(decidi({ number: 7, state: "OPEN", body: "x" }, vuoto, ""), { azione: "chiudi", numero: 7 });
});

test("decidi: issue chiusa dalla owner e niente di nuovo, la lascia chiusa", () => {
  assert.deepEqual(decidi({ number: 7, state: "CLOSED", body: "<!-- ids: a:a -->" }, s1, "corpo"), { azione: "niente" });
});

test("decidi: issue chiusa e un post nuovo, ne crea una nuova", () => {
  assert.deepEqual(decidi({ number: 7, state: "CLOSED", body: "<!-- ids: a:z -->" }, s1, "corpo"), { azione: "crea" });
});

test("decidi: issue aperta, aggiorna e commenta solo le novità", () => {
  const r = decidi({ number: 7, state: "OPEN", body: "<!-- ids: a:a -->" }, { attesa: s1.attesa, saltati: [{ id: "a", at: "2026-12-06T10:00:00+01:00", motivi: ["in ritardo"] }] }, "nuovo corpo");
  assert.equal(r.azione, "aggiorna");
  assert.equal(r.numero, 7);
  assert.match(r.commento, /saltato: a/);
});

test("decidi: issue aperta e stesso contenuto, niente", () => {
  assert.deepEqual(decidi({ number: 7, state: "OPEN", body: "corpo" }, s1, "corpo"), { azione: "niente" });
});
