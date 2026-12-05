// .github/scripts/social-promemoria.mjs
// Promemoria dei post da approvare e dei post saltati: una sola issue «Post da approvare» in questo repository.
// Gira dopo social-publish (workflow «Pubblica social»). Non modifica social/posts.json.
// Uso: node .github/scripts/social-promemoria.mjs [--dry] [--now=ISO]
import fs from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

export const TITOLO = "Post da approvare";
const ORA = 3600e3;
const SEGNAPOSTO = /\{\{[^}]*\}\}/;
const MAX_LATE_H = 6; // come social-publish: oltre, il post viene saltato

export function inAttesa(posts, now) {
  const attesa = [];
  const saltati = [];
  for (const p of posts) {
    const at = new Date(p.publish_at);
    if (p.publish === "automatica" && p.status === "scheduled" && at - now <= 48 * ORA && now - at <= MAX_LATE_H * ORA) {
      const motivi = [];
      if (p.check_before?.length && p.approved !== true) motivi.push(...p.check_before);
      if (SEGNAPOSTO.test(p.caption ?? "")) motivi.push("segnaposto {{…}} nella didascalia");
      if (motivi.length) {
        const immagine = (p.images ?? [p.image ?? p.cover ?? p.video]).filter(Boolean)[0];
        attesa.push({ id: p.id, at: p.publish_at, motivi, ...(immagine ? { immagine } : {}) });
      }
    }
    if (p.status === "skipped" && p.error && now >= at && now - at <= 7 * 24 * ORA) {
      saltati.push({ id: p.id, at: p.publish_at, motivi: [p.error] });
    }
  }
  const ordina = (a, b) => new Date(a.at) - new Date(b.at);
  return { attesa: attesa.sort(ordina), saltati: saltati.sort(ordina) };
}

const fmt = new Intl.DateTimeFormat("it-IT", {
  timeZone: "Europe/Rome", weekday: "short", day: "numeric", month: "numeric", hour: "2-digit", minute: "2-digit",
});
export const quando = (iso) => fmt.format(new Date(iso));

export const chiavi = (stato) => [...stato.attesa.map((p) => `a:${p.id}`), ...stato.saltati.map((p) => `s:${p.id}`)];

export function testo(stato, base) {
  const r = [];
  if (stato.attesa.length) {
    r.push("## Da approvare", "", "Questi post escono solo dopo l'approvazione (`approved: true` in `social/posts.json`) e senza segnaposto.", "");
    for (const p of stato.attesa) r.push(`- **${p.id}**, ${quando(p.at)}: ${p.motivi.join("; ")}${p.immagine ? ` ([immagine](${base}${p.immagine}))` : ""}`);
    r.push("");
  }
  if (stato.saltati.length) {
    r.push("## Saltati negli ultimi 7 giorni", "");
    for (const p of stato.saltati) r.push(`- **${p.id}**, previsto ${quando(p.at)}: ${p.motivi.join("; ")}`);
    r.push("");
  }
  r.push(`<!-- ids: ${chiavi(stato).join(",")} -->`);
  return r.join("\n");
}

const segnati = (corpo) => new Set((/<!-- ids: ([^>]*) -->/.exec(corpo ?? "")?.[1] ?? "").split(",").filter(Boolean));

export function decidi(ultima, stato, corpo) {
  const ora = chiavi(stato);
  if (!ora.length) return ultima?.state === "OPEN" ? { azione: "chiudi", numero: ultima.number } : { azione: "niente" };
  const vecchie = segnati(ultima?.body);
  const nuove = ora.filter((k) => !vecchie.has(k));
  if (!ultima || ultima.state !== "OPEN") return nuove.length ? { azione: "crea" } : { azione: "niente" };
  if (ultima.body.trim() === corpo.trim()) return { azione: "niente" };
  const r = { azione: "aggiorna", numero: ultima.number };
  if (nuove.length) {
    r.commento = nuove.map((k) => (k.startsWith("a:") ? `da approvare: ${k.slice(2)}` : `saltato: ${k.slice(2)}`)).join("\n");
  }
  return r;
}

const gh = (args, input) => execFileSync("gh", args, { encoding: "utf8", input });

function main() {
  const args = process.argv.slice(2);
  const opt = (n) => (args.find((a) => a.startsWith(`--${n}=`)) || "").split("=").slice(1).join("=") || null;
  const now = opt("now") ? new Date(opt("now")) : new Date();
  const base = (process.env.IMAGE_BASE || "https://arriva-to.it/social/").replace(/\/?$/, "/");
  const stato = inAttesa(JSON.parse(fs.readFileSync("social/posts.json", "utf8")).posts, now);
  const corpo = testo(stato, base);
  if (args.includes("--dry")) {
    console.log(chiavi(stato).length ? corpo : "Niente da segnalare.");
    return;
  }
  // Elenco normale (non la ricerca, che arriva in ritardo): l'ultima issue con questo titolo, aperta o chiusa.
  const issue = JSON.parse(gh(["issue", "list", "--state", "all", "--limit", "100", "--json", "number,title,state,body"]))
    .filter((i) => i.title === TITOLO)
    .sort((a, b) => b.number - a.number)[0] ?? null;
  const d = decidi(issue, stato, corpo);
  console.log(`promemoria: ${d.azione}${d.numero ? ` #${d.numero}` : ""}`);
  if (d.azione === "crea") gh(["issue", "create", "--title", TITOLO, "--body-file", "-"], corpo);
  if (d.azione === "chiudi") gh(["issue", "close", String(d.numero), "--comment", "Niente da approvare e nessun post saltato."]);
  if (d.azione === "aggiorna") {
    gh(["issue", "edit", String(d.numero), "--body-file", "-"], corpo);
    if (d.commento) gh(["issue", "comment", String(d.numero), "--body-file", "-"], d.commento);
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) main();
