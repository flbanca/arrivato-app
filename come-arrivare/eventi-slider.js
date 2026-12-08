// «Prossimi eventi qui» nelle guide e «Questa settimana» nell'indice: mostra le frecce, scorre di una voce, nasconde la freccia che non serve
// e toglie la sfumatura alla fine. Senza questo file la fila scorre lo stesso.
(function () {
  var fermo = window.matchMedia("(prefers-reduced-motion: reduce)");
  document.querySelectorAll(".prossimi-eventi, .settimana").forEach(function (sezione) {
    var fila = sezione.querySelector(".eventi-qui, .agenda");
    var frecce = sezione.querySelector(".frecce");
    if (!fila || !frecce) return;
    var indietro = frecce.querySelector('[data-verso="-1"]');
    var avanti = frecce.querySelector('[data-verso="1"]');

    function passo() {
      var card = fila.querySelector("li");
      var gap = parseFloat(getComputedStyle(fila).columnGap) || 0;
      return card ? card.getBoundingClientRect().width + gap : fila.clientWidth * 0.8;
    }

    function aggiorna() {
      var max = fila.scrollWidth - fila.clientWidth;
      var prima = fila.scrollLeft > 2;
      var dopo = fila.scrollLeft < max - 2;
      fila.classList.toggle("con-prima", prima);
      fila.classList.toggle("alla-fine", !dopo);
      frecce.hidden = max <= 2;
      [[indietro, prima], [avanti, dopo]].forEach(function (c) {
        var b = c[0], serve = c[1];
        if (!serve && document.activeElement === b) {
          var altra = b === indietro ? avanti : indietro;
          if (!frecce.hidden) altra.focus();
        }
        // visibility:hidden (CSS): fuori dal Tab e dai lettori di schermo, senza spostare l'altra freccia.
        b.classList.toggle("spenta", !serve);
      });
    }

    frecce.addEventListener("click", function (ev) {
      var b = ev.target.closest("button[data-verso]");
      if (!b || b.classList.contains("spenta")) return;
      fila.scrollBy({ left: Number(b.dataset.verso) * passo(), behavior: fermo.matches ? "auto" : "smooth" });
    });
    fila.addEventListener("scroll", aggiorna, { passive: true });
    window.addEventListener("resize", aggiorna);
    sezione.classList.add("con-js");
    aggiorna();
  });
})();
