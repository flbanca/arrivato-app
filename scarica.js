// Pulsanti per scaricare l'app adatti al telefono di chi legge, e una striscia in alto per chi arriva da Android
// (su iPhone ci pensa già Safari con il banner dell'App Store).
// Guarda solo il tipo di sistema dichiarato dal browser; non salva niente e non manda niente a nessuno.
(function () {
  var ua = navigator.userAgent || "";
  var ios = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  var os = /Android/i.test(ua) ? "android" : ios ? "ios" : "";
  if (!os) return;
  document.documentElement.setAttribute("data-os", os);

  var stile = document.createElement("style");
  stile.textContent =
    // Sul telefono si vede solo lo store giusto; dal computer restano tutti e due.
    '[data-os="android"] [data-store="apple"], [data-os="ios"] [data-store="play"] { display: none !important; }' +
    ".striscia-play { display: flex; align-items: center; gap: 12px; padding: 10px 14px; background: rgba(255,255,255,.92);" +
    " border-bottom: 1px solid rgba(12,18,32,.1); color: #0c1220; font-family: inherit; position: relative; z-index: 50; }" +
    ".striscia-play img { width: 40px; height: 40px; border-radius: 10px; flex: none; }" +
    ".striscia-play .t { flex: 1; min-width: 0; line-height: 1.25; }" +
    ".striscia-play .t b { display: block; font-size: 15px; font-weight: 800; }" +
    ".striscia-play .t span { display: block; font-size: 13px; color: #3a4050; }" +
    ".striscia-play a.vai { flex: none; display: inline-flex; align-items: center; min-height: 44px; padding: 0 18px; border-radius: 999px;" +
    " background: linear-gradient(180deg, #2b78ff, #1a56e0); color: #fff; font-weight: 800; font-size: 15px; text-decoration: none; }" +
    ".striscia-play button { flex: none; width: 44px; height: 44px; border: 0; background: none; color: #3a4050; font-size: 26px; line-height: 1; cursor: pointer; }";
  document.head.appendChild(stile);

  if (os !== "android" || /\/android\.html$/.test(location.pathname)) return;
  function striscia() {
    var s = document.createElement("div");
    s.className = "striscia-play";
    s.setAttribute("role", "region");
    s.setAttribute("aria-label", "arrivaTO per Android");
    s.innerHTML =
      '<img src="/icon.png" alt="">' +
      '<div class="t"><b>arrivaTO per Android</b><span>Gratis su Google Play</span></div>' +
      '<a class="vai" href="https://play.google.com/store/apps/details?id=it.flbanca.arrivato&amp;referrer=utm_source%3Darriva-to.it%26utm_campaign%3Dsito-striscia">Scarica</a>' +
      '<button type="button" aria-label="Chiudi">×</button>';
    s.querySelector("button").addEventListener("click", function () { s.remove(); });
    document.body.insertBefore(s, document.body.firstChild);
  }
  if (document.body) striscia(); else document.addEventListener("DOMContentLoaded", striscia);
})();
