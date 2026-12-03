// Archivio «Come arrivare»: ricerca e filtri sulle card già nella pagina.
// Filtra solo le card già presenti nella pagina: non scarica mai indice.json.
// Niente librerie, niente richieste di rete. Senza JavaScript il form resta nascosto
// e le pillole restano link alle pagine di categoria.
(function () {
  "use strict";
  var form = document.querySelector("form.search");
  var input = document.getElementById("q");
  var count = document.querySelector(".count");
  var cards = Array.prototype.slice.call(document.querySelectorAll("li.card-luogo"));
  var pills = Array.prototype.slice.call(document.querySelectorAll(".filters a[data-categoria]"));
  if (!form || !input || !count || !cards.length) return;

  var categoria = "";
  var timer = null;

  function pulisci(s) {
    return s.toLowerCase().normalize("NFD").replace(/\p{Diacritic}/gu, "");
  }

  function aggiorna() {
    var parole = pulisci(input.value).split(/\s+/).filter(Boolean);
    var visibili = 0;
    cards.forEach(function (card) {
      var testo = card.getAttribute("data-cerca") || "";
      var linee = (card.getAttribute("data-linee") || "").split(" ");
      // Solo cifre (es. «4», «72»): deve essere proprio una linea della card, non un pezzo di testo.
      var ok = (!categoria || card.getAttribute("data-categoria") === categoria) &&
        parole.every(function (p) {
          return /^\d+$/.test(p) ? linee.indexOf(p) !== -1 : testo.indexOf(p) !== -1;
        });
      card.hidden = !ok;
      if (ok) visibili++;
    });
    var q = input.value.trim();
    if (visibili === 0) {
      count.textContent = q ? "Nessuna guida per “" + q + "”" : "Nessuna guida";
    } else {
      count.textContent = visibili === 1 ? "1 guida" : visibili + " guide";
    }
  }

  pills.forEach(function (pill) {
    pill.addEventListener("click", function (ev) {
      // Ctrl/Cmd/Maiusc o tasto centrale: il link si apre come sempre.
      if (ev.button !== 0 || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.altKey) return;
      ev.preventDefault();
      categoria = pill.getAttribute("data-categoria");
      pills.forEach(function (p) {
        if (p === pill) p.setAttribute("aria-current", "page");
        else p.removeAttribute("aria-current");
      });
      try {
        // La parola cercata resta nell'indirizzo insieme alla categoria.
        var url = new URL(pill.href, location.href);
        var q = input.value.trim();
        if (q) url.searchParams.set("q", q);
        history.replaceState(null, "", url.pathname + url.search + url.hash);
      } catch (e) { /* file:// o sandbox */ }
      aggiorna();
    });
  });

  form.addEventListener("submit", function (ev) {
    ev.preventDefault(); // la ricerca è già nella pagina: Invio aggiorna subito
    clearTimeout(timer);
    aggiorna();
  });

  input.addEventListener("input", function () {
    clearTimeout(timer);
    timer = setTimeout(aggiorna, 150); // il conteggio si annuncia quando smetti di scrivere
  });

  var iniziale = new URLSearchParams(location.search).get("q");
  if (iniziale) input.value = iniziale;
  form.hidden = false;
  aggiorna();
})();
