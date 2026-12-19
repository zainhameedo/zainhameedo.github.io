// Shared page chrome. Light/dark toggle (vellum / blueprint), and the drafting-sheet
// details: border with zone markers, title block, CAD-style cursor readout.
// Same theme convention as js/maze.js: data-theme on <html>, "theme" in localStorage.
(function () {
  var root = document.documentElement;

  function stored() {
    try { return localStorage.getItem("theme"); } catch (e) { return null; }
  }
  function store(v) {
    try { localStorage.setItem("theme", v); } catch (e) { /* private mode */ }
  }
  function isDark() {
    var t = root.getAttribute("data-theme");
    if (t) return t === "dark";
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  }
  function label(btn) { btn.textContent = isDark() ? "Vellum" : "Blueprint"; }

  var t = stored();
  if (t === "dark" || t === "light") root.setAttribute("data-theme", t);

  // Drawing numbers and revisions for each sheet. Keyed by the last path segment.
  var SHEETS = {
    "": ["ZH-000", "C", "2026-12-19"],
    "plains-builders.html": ["ZH-01", "A", "2026-12-19"],
    "materiel": ["ZH-02", "A", "2026-10-26"],
    "money-and-prices.html": ["ZH-03", "A", "2026-10-26"],
    "great-stagnation.html": ["ZH-04", "A", "2026-10-26"],
    "learning-curves.html": ["ZH-05", "A", "2026-10-26"],
    "economic-forecasting.html": ["ZH-06", "B", "2026-10-26"],
    "us-pop-density.html": ["ZH-07", "B", "2026-10-26"],
    "pathfinding-maze.html": ["ZH-08", "B", "2026-10-26"]
  };

  function el(tag, cls, html) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html != null) e.innerHTML = html;
    return e;
  }

  function frame() {
    var f = el("div", "sheet-frame");
    f.setAttribute("aria-hidden", "true");
    var cols = 8, rows = "ABCDEF";
    for (var i = 0; i < cols; i++) {
      var x = (100 * (i + 0.5) / cols).toFixed(2) + "%";
      var top = el("span", "z", String(i + 1)); top.style.left = x; top.style.top = "3px";
      var bot = el("span", "z", String(i + 1)); bot.style.left = x; bot.style.bottom = "3px";
      f.appendChild(top); f.appendChild(bot);
    }
    for (var j = 0; j < rows.length; j++) {
      var y = (100 * (j + 0.5) / rows.length).toFixed(2) + "%";
      var l = el("span", "z", rows[j]); l.style.top = y; l.style.left = "3px";
      var r = el("span", "z", rows[j]); r.style.top = y; r.style.right = "3px";
      f.appendChild(l); f.appendChild(r);
    }
    document.body.insertBefore(f, document.body.firstChild);
  }

  function titleBlock() {
    var seg = location.pathname.replace(/\/index\.html$/, "/").replace(/\/$/, "").split("/").pop();
    if (!(seg in SHEETS)) seg = /\.html$/.test(seg) ? seg : (document.querySelector(".intro") ? "" : seg);
    var s = SHEETS[seg] || SHEETS[""];
    var h1 = document.querySelector("h1");
    var name = h1 ? h1.textContent.trim() : document.title;
    var tb = el("div", "title-block");
    tb.innerHTML =
      '<table aria-label="Title block"><tr>' +
      '<td colspan="3" class="t"><span>Title</span>' + name + '</td></tr><tr>' +
      '<td><span>Drawn</span>Z. Hameed</td><td><span>Dwg no.</span>' + s[0] + '</td><td><span>Rev</span>' + s[1] + '</td></tr><tr>' +
      '<td><span>Date</span>' + s[2] + '</td><td><span>Scale</span>Not to scale</td><td><span>Sheet</span>1 of 1</td></tr></table>';
    var footer = document.querySelector("footer.site-footer");
    document.body.insertBefore(tb, footer || null);
  }

  // Faint crosshair and a coordinate readout, in millimetres at 96 dpi, with the sheet zone.
  function cursor() {
    if (!window.matchMedia || !window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    var h = el("div", "xhair-h"), v = el("div", "xhair-v"), c = el("div", "coords");
    [h, v, c].forEach(function (n) { n.setAttribute("aria-hidden", "true"); document.body.appendChild(n); });
    var raf = 0, mx = 0, my = 0;
    document.addEventListener("mousemove", function (e) {
      mx = e.clientX; my = e.clientY;
      if (raf) return;
      raf = requestAnimationFrame(function () {
        raf = 0;
        h.style.transform = "translateY(" + my + "px)";
        v.style.transform = "translateX(" + mx + "px)";
        var zone = "ABCDEF".charAt(Math.min(5, Math.floor(6 * my / window.innerHeight))) +
          (1 + Math.min(7, Math.floor(8 * mx / window.innerWidth)));
        var mm = function (px) { return (px * 25.4 / 96).toFixed(1).padStart(6, "0"); };
        c.textContent = "X " + mm(mx + window.scrollX) + "  Y " + mm(my + window.scrollY) + "  ZONE " + zone;
        document.body.classList.add("xhair-on");
      });
    });
    document.addEventListener("mouseleave", function () { document.body.classList.remove("xhair-on"); });
  }

  // A small joke for people who wander off to another tab.
  function tabTitle() {
    var original = document.title;
    document.addEventListener("visibilitychange", function () {
      document.title = document.hidden ? "Sheet left on the drafting table" : original;
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    var btn = document.querySelector(".mode");
    if (btn) {
      label(btn);
      btn.setAttribute("aria-label", "Switch between vellum and blueprint");
      btn.addEventListener("click", function () {
        var next = isDark() ? "light" : "dark";
        root.setAttribute("data-theme", next);
        store(next);
        label(btn);
      });
    }
    frame();
    titleBlock();
    cursor();
    tabTitle();
  });
})();
