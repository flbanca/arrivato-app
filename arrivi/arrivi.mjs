// Arrivi in fermata sul sito: la casella, i suggerimenti e i passaggi in tempo reale.
// Vale per ogni <section data-arrivi> della pagina (home, /arrivi/ e /fermate/<numero>/).
// Regole come nell'app: dati di Muoversi a Torino tenuti 25 secondi, aggiornamento ogni 30 secondi
// solo con la pagina visibile. Insieme ai passaggi chiediamo al Worker arrivato-mezzi quali corse hanno un mezzo
// (regola «Nessun mezzo in vista» dell'app 1.7): al massimo due richieste per volta. Niente cookie, niente salvato.
import {
  AGGIORNA, CACHE, ENDPOINT, MEZZI, TESTO_VERDETTO, cerca, codiceDaIndirizzo, corpoRichiesta, daMostrare, fermata, minuti,
  oraTorino, passaggi, primoAffidabile, verdetto,
} from "./logica.mjs";

const INDICE = "/arrivi/fermate.json";
let indice = null; // Promise di { attivo, fermate }

function caricaIndice() {
  if (!indice) {
    indice = fetch(INDICE).then((r) => {
      if (!r.ok) throw new Error("indice " + r.status);
      return r.json();
    });
    indice.catch(() => { indice = null; });
  }
  return indice;
}

const cache = new Map(); // codice → { quando, righe }

async function chiediPassaggi(codice, segnale) {
  const tenuto = cache.get(codice);
  const adesso = Date.now() / 1000;
  if (tenuto && adesso - tenuto.quando < CACHE) return tenuto;
  const r = await fetch(ENDPOINT, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: corpoRichiesta(codice), signal: segnale,
  });
  if (!r.ok) throw new Error("servizio " + r.status);
  const dati = await r.json();
  const stop = dati && dati.data && dati.data.stop;
  if (!stop) throw new Error("risposta senza fermata");
  const esito = { quando: Date.now() / 1000, righe: stop.stoptimesWithoutPatterns || [] };
  cache.set(codice, esito);
  return esito;
}

let prove = null; // { quando, dati } dal Worker

// Se il Worker non risponde, null: nessuna riga diventa «Nessun mezzo in vista» e il sito fa come prima.
async function chiediProve(segnale) {
  const adesso = Date.now() / 1000;
  if (prove && adesso - prove.quando < CACHE) return prove.dati;
  try {
    const r = await fetch(MEZZI, { signal: segnale });
    if (!r.ok) return null;
    prove = { quando: Date.now() / 1000, dati: await r.json() };
    return prove.dati;
  } catch {
    return null;
  }
}

function el(tag, classe, testo) {
  const n = document.createElement(tag);
  if (classe) n.className = classe;
  if (testo != null) n.textContent = testo;
  return n;
}

function badge(linea) {
  return el("span", "badge", linea);
}

function avvia(box) {
  const input = box.querySelector("input");
  const lista = box.querySelector("[role=listbox]");
  const esito = box.querySelector(".arrivi-esito");
  const annuncio = box.querySelector(".arrivi-annuncio");
  const dopo = box.querySelector(".arrivi-dopo");
  const paginaIntera = box.hasAttribute("data-pagina");
  const propria = box.dataset.fermata || null; // nella pagina di una fermata: il suo numero
  if (!input || !lista || !esito) return;

  let suggeriti = [];
  let scelto = -1;
  let attuale = null; // { codice, nome, via, linee }
  let timer = null;
  let controllo = null;
  let ultimaRichiesta = 0;

  function chiudi() {
    lista.hidden = true;
    lista.replaceChildren();
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
    scelto = -1;
  }

  function evidenzia(i) {
    const voci = lista.querySelectorAll("[role=option]");
    voci.forEach((v, j) => v.setAttribute("aria-selected", j === i ? "true" : "false"));
    scelto = i;
    if (voci[i]) {
      input.setAttribute("aria-activedescendant", voci[i].id);
      voci[i].scrollIntoView({ block: "nearest" });
    }
  }

  function sospeso() {
    box.classList.add("spento");
    esito.replaceChildren(el("p", "arrivi-msg", "In questo momento gli arrivi sul sito sono sospesi. Li trovi nell’app."));
    if (dopo) dopo.hidden = false;
  }

  async function suggerisci() {
    let dati;
    try {
      dati = await caricaIndice();
    } catch {
      esito.replaceChildren(el("p", "arrivi-msg", "Non riusciamo a caricare l’elenco delle fermate. Riprova tra poco."));
      return;
    }
    if (!dati.attivo) return sospeso();
    if (attuale && input.value === etichetta(attuale)) return chiudi();
    suggeriti = cerca(dati.fermate, input.value);
    lista.replaceChildren();
    if (!input.value.trim()) return chiudi();
    if (!suggeriti.length) {
      const vuoto = el("li", "arrivi-nessuna", "Nessuna fermata con questo nome o numero");
      vuoto.setAttribute("role", "presentation");
      lista.append(vuoto);
    }
    suggeriti.forEach((f, i) => {
      const li = el("li", "arrivi-sug");
      li.id = input.id + "-opz-" + i;
      li.setAttribute("role", "option");
      li.setAttribute("aria-selected", "false");
      const riga1 = el("span", "arrivi-sug-nome");
      riga1.append(el("b", null, f.nome), " ", el("span", "num", "fermata " + f.codice));
      const riga2 = el("span", "arrivi-sug-info", [f.via, f.linee.join(" · ")].filter(Boolean).join(" — "));
      li.append(riga1, riga2);
      li.addEventListener("mousedown", (ev) => ev.preventDefault());
      li.addEventListener("click", () => scegli(f));
      lista.append(li);
    });
    lista.hidden = false;
    input.setAttribute("aria-expanded", "true");
  }

  // Invio prima che compaiano i suggerimenti: se è il numero esatto di una fermata, la apre.
  async function apriNumero() {
    const testo = input.value.trim();
    if (!/^\d+$/.test(testo)) return suggerisci();
    try {
      const dati = await caricaIndice();
      if (!dati.attivo) return sospeso();
      const f = fermata(dati.fermate, testo);
      if (f) scegli(f);
      else esito.replaceChildren(el("p", "arrivi-msg", "Non troviamo la fermata " + testo + ". Prova a cercarla per nome."));
    } catch {
      errore();
    }
  }

  function etichetta(f) {
    return f.nome + " (" + f.codice + ")";
  }

  function scegli(f) {
    clearTimeout(input._attesa);
    chiudi();
    input.value = etichetta(f);
    mostra(f, true);
  }

  function disegna(passati, evidenze, annuncia) {
    const adesso = Date.now() / 1000;
    const { vicini, primoDopo } = daMostrare(passaggi(passati, adesso), adesso);
    const testa = el("div", "arrivi-fermata");
    const nome = el("div");
    nome.append(el("b", null, attuale.nome), " ", el("span", "num", "fermata " + attuale.codice));
    testa.append(nome);
    if (attuale.via) testa.append(el("span", "via", attuale.via));
    const parti = [testa];
    if (vicini.length) {
      const primo = primoAffidabile(vicini, adesso, evidenze);
      if (primo !== vicini[0]) {
        parti.push(el("p", "arrivi-prossimo", primo
          ? "Il prossimo con un mezzo in vista: " + primo.linea + " tra " + minuti(primo.arrivo, adesso) + "."
          : "Nessun mezzo in vista per i prossimi passaggi."));
      }
      const ul = el("ul", "arrivi-lista");
      ul.setAttribute("aria-label", "Prossimi passaggi alla fermata " + attuale.nome);
      vicini.forEach((p) => {
        const v = verdetto(p, adesso, evidenze);
        const li = el("li", v === "nessunMezzo" ? "fantasma" : null);
        const tempo = el("span", "min");
        const verde = v === "live" || v === "inArrivo";
        tempo.append(el("b", null, minuti(p.arrivo, adesso)), el("i", verde ? "live" : null, TESTO_VERDETTO[v] || "live"));
        li.append(badge(p.linea), el("span", "dir", p.direzione || " "), tempo);
        ul.append(li);
      });
      parti.push(ul);
      if (attuale.codice !== propria && (attuale.linee || []).length) {
        // Ogni fermata con linee ha la sua pagina: lì ci sono tutti i passaggi, le linee e le fermate vicine.
        const tutti = el("a", "arrivi-tutti", paginaIntera ? "Pagina della fermata" : "Vedi tutti i passaggi");
        tutti.href = "/fermate/" + encodeURIComponent(attuale.codice) + "/";
        parti.push(tutti);
      }
    } else if (primoDopo) {
      parti.push(el("p", "arrivi-msg", "Nessun passaggio nella prossima ora. Il primo è il " + primoDopo.linea + " alle " + oraTorino(primoDopo.arrivo) + "."));
    } else {
      parti.push(el("p", "arrivi-msg", "Nessun passaggio nelle prossime tre ore."));
    }
    esito.replaceChildren(...parti);
    if (dopo) dopo.hidden = false;
    if (annuncia && annuncio) {
      const primo = primoAffidabile(vicini, adesso, evidenze);
      const quanti = vicini.length + (vicini.length === 1 ? " passaggio" : " passaggi") + " alla fermata " + attuale.nome + ". ";
      annuncio.textContent = !vicini.length
        ? "Nessun passaggio nella prossima ora alla fermata " + attuale.nome
        : primo ? quanti + "Il primo: " + primo.linea + " tra " + minuti(primo.arrivo, adesso)
          : quanti + "Nessun mezzo in vista per i prossimi passaggi.";
    }
  }

  function errore() {
    const p = el("p", "arrivi-msg", "Gli arrivi non sono disponibili in questo momento. Riprova tra poco.");
    const b = el("button", "arrivi-riprova", "Riprova");
    b.type = "button";
    b.addEventListener("click", () => attuale && mostra(attuale, true));
    esito.replaceChildren(p, b);
    if (annuncio) annuncio.textContent = "Gli arrivi non sono disponibili in questo momento.";
  }

  async function mostra(f, annuncia) {
    attuale = f;
    clearTimeout(timer);
    if (controllo) controllo.abort();
    controllo = new AbortController();
    if (annuncia) esito.replaceChildren(el("p", "arrivi-msg", "Carico i passaggi…"));
    if (paginaIntera && history.replaceState) history.replaceState(null, "", "?fermata=" + encodeURIComponent(f.codice));
    try {
      const [{ righe }, evidenze] = await Promise.all([chiediPassaggi(f.codice, controllo.signal), chiediProve(controllo.signal)]);
      if (attuale !== f) return;
      ultimaRichiesta = Date.now();
      disegna(righe, evidenze, annuncia);
    } catch (e) {
      if (e && e.name === "AbortError") return;
      errore();
    }
    programma();
  }

  function programma() {
    clearTimeout(timer);
    if (attuale && document.visibilityState === "visible") {
      timer = setTimeout(() => mostra(attuale, false), AGGIORNA * 1000);
    }
  }

  document.addEventListener("visibilitychange", () => {
    if (!attuale) return;
    if (document.visibilityState !== "visible") {
      clearTimeout(timer);
      return;
    }
    if (Date.now() - ultimaRichiesta > CACHE * 1000) mostra(attuale, false);
    else programma();
  });

  input.addEventListener("focus", () => { caricaIndice().catch(() => {}); });
  input.addEventListener("input", () => {
    clearTimeout(input._attesa);
    input._attesa = setTimeout(suggerisci, 120);
  });
  input.addEventListener("keydown", (ev) => {
    const n = lista.hidden ? 0 : suggeriti.length;
    if (ev.key === "ArrowDown" && n) { ev.preventDefault(); evidenzia((scelto + 1) % n); }
    else if (ev.key === "ArrowUp" && n) { ev.preventDefault(); evidenzia((scelto - 1 + n) % n); }
    else if (ev.key === "Enter") {
      ev.preventDefault();
      if (n) scegli(suggeriti[scelto >= 0 ? scelto : 0]);
      else apriNumero();
    } else if (ev.key === "Escape") chiudi();
  });
  input.addEventListener("blur", () => setTimeout(chiudi, 150));

  // /arrivi/?fermata=376: si apre già sulla fermata.
  const codice = propria || (paginaIntera ? codiceDaIndirizzo(location.search) : null);
  if (codice) {
    caricaIndice().then((dati) => {
      if (!dati.attivo) return sospeso();
      const f = fermata(dati.fermate, codice);
      if (!f) {
        esito.replaceChildren(el("p", "arrivi-msg", "Non troviamo la fermata " + codice + ". Prova a cercarla per nome."));
        return;
      }
      input.value = etichetta(f);
      mostra(f, true);
    }).catch(() => errore());
  }
}

document.querySelectorAll("[data-arrivi]").forEach(avvia);
