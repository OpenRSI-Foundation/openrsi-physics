/* Topic pages: copy buttons, block map, and one hero animation per topic (drawn in the palette of the Yang–Mills hero). */
(function () {
  "use strict";
  var still = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.querySelectorAll("[data-copy-text]").forEach(function (b) { b.onclick = function () {
    var t = b.dataset.copyText, lab = b.innerHTML, ok = function () { b.textContent = b.dataset.ok || "Copied. Paste it into your agent"; setTimeout(function () { b.innerHTML = lab; }, 1800); };
    try { navigator.clipboard.writeText(t).then(ok, function () { prompt("Copy this line", t); }); } catch (e) { prompt("Copy this line", t); } }; });

  var svg = document.querySelector(".ym-svgwrap"), tip = document.getElementById("ym-tip");
  if (svg) {
    var nodes = [].slice.call(svg.querySelectorAll(".ymn[data-id]")), edges = [].slice.call(svg.querySelectorAll(".yme")), filt = "";
    var open = function (g) { location.href = g.dataset.id + "/"; };
    var hide = function () { tip.hidden = true; edges.forEach(function (e) { e.classList.remove("hi"); }); };
    var show = function (g) { var id = g.dataset.id, n = 0;
      edges.forEach(function (e) { var on = e.dataset.a === id || e.dataset.b === id; n += on; e.classList.toggle("hi", on); });
      tip.textContent = ""; var b = document.createElement("b"), s = document.createElement("span"), m = document.createElement("small");
      b.textContent = id + " · " + g.dataset.s; s.textContent = g.dataset.t; m.textContent = (+g.dataset.n ? g.dataset.n + (g.dataset.n === "1" ? " accepted result · " : " accepted results · ") : "") + "Related to " + n + (n === 1 ? " block" : " blocks"); tip.append(b, s, m); tip.hidden = false;
      var r = g.getBoundingClientRect(), W = svg.getBoundingClientRect(), y = r.top - W.top;
      tip.style.left = Math.max(8, Math.min(W.width - tip.offsetWidth - 8, r.left - W.left + r.width / 2 - tip.offsetWidth / 2)) + "px";
      tip.style.top = (y - tip.offsetHeight - 10 < 0 ? r.bottom - W.top + 10 : y - tip.offsetHeight - 10) + "px"; };
    nodes.forEach(function (g) { g.addEventListener("mouseenter", function () { show(g); }); g.addEventListener("mouseleave", hide); g.addEventListener("focus", function () { show(g); }); g.addEventListener("blur", hide);
      g.addEventListener("click", function () { open(g); }); g.addEventListener("keydown", function (e) { if (e.key === "Enter") open(g); }); });
    document.querySelectorAll("[data-f]").forEach(function (b) { b.onclick = function () { filt = filt === b.dataset.f ? "" : b.dataset.f;
      document.querySelectorAll("[data-f]").forEach(function (x) { x.classList.toggle("on", x.dataset.f === filt); });
      nodes.forEach(function (g) { g.classList.toggle("dim", !!filt && !g.classList.contains("ys-" + filt)); }); edges.forEach(function (e) { e.classList.toggle("dim", !!filt); }); }; });
  }

  document.querySelectorAll("[data-tp-f]").forEach(function (b) { b.onclick = function () { var f = b.dataset.tpF;
    document.querySelectorAll("[data-tp-f]").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
    document.querySelectorAll(".tp-c").forEach(function (c) { c.classList.toggle("tp-hide", !!f && (f === "res" ? !c.hasAttribute("data-res") : c.dataset.st !== f)); });
    document.querySelectorAll(".tp-grid").forEach(function (g) { var none = !g.querySelector(".tp-c:not(.tp-hide)"), h = g.previousElementSibling; g.classList.toggle("tp-hide", none); if (h && h.matches("h3.tp-g")) h.classList.toggle("tp-hide", none); }); }; });

  var cv = document.getElementById("tp-canvas"); if (!cv) return;
  var ctx = cv.getContext("2d"), D = 24, w = 0, h = 0, nx = 0, ny = 0, vis = true, last = 0, t0 = performance.now(), rnd = function (a, b) { return a + Math.random() * (b - a); };
  var size = function () { var r = cv.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1); w = r.width; h = r.height; cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); nx = Math.ceil(w / D) + 1; ny = Math.ceil(h / D) + 1; };
  var lines = function () { ctx.strokeStyle = "hsla(215,80%,70%,.16)"; ctx.lineWidth = 1; ctx.beginPath();
    for (var i = 0; i <= nx; i++) { ctx.moveTo(i * D, 0); ctx.lineTo(i * D, h); } for (var j = 0; j <= ny; j++) { ctx.moveTo(0, j * D); ctx.lineTo(w, j * D); } ctx.stroke(); };
  var draw;

  if (cv.dataset.hero === "ising") {
    // Wolff cluster Monte Carlo of the 3D Ising model at K_c on a periodic 48^3 lattice; the canvas shows the slice z = 0.
    var L = 48, N = L * L * L, P = 1 - Math.exp(-2 * 0.221654626), s = new Int8Array(N), st = new Int32Array(N), inC = new Uint8Array(N), glow = new Float32Array(L * L), acc = 0;
    for (var q = 0; q < N; q++) s[q] = Math.random() < .5 ? 1 : -1;
    var nb = function (i, k) { var x = i % L, y = (i / L | 0) % L, z = i / (L * L) | 0; switch (k) { case 0: return y * L + z * L * L + (x + 1) % L; case 1: return y * L + z * L * L + (x + L - 1) % L; case 2: return x + ((y + 1) % L) * L + z * L * L; case 3: return x + ((y + L - 1) % L) * L + z * L * L; case 4: return x + y * L + ((z + 1) % L) * L * L; default: return x + y * L + ((z + L - 1) % L) * L * L; } };
    var wolff = function () { var a = Math.random() * N | 0, sp = s[a], t = 0, n = 0, c = [a]; st[t++] = a; inC[a] = 1; s[a] = -sp;
      while (t) { var i = st[--t]; for (var k = 0; k < 6; k++) { var j = nb(i, k); if (!inC[j] && s[j] === sp && Math.random() < P) { inC[j] = 1; s[j] = -sp; st[t++] = j; c.push(j); } } }
      for (n = 0; n < c.length; n++) inC[c[n]] = 0; return c.length; };
    var maj = 0, major = function () { var m = 0; for (var i = 0; i < L * L; i++) m += s[i]; if (!maj || m * maj < -.3 * L * L) maj = m >= 0 ? 1 : -1; return maj; };
    for (var b0 = 0; b0 < 400; b0++) wolff();
    for (var g0 = 0, m0 = major(); g0 < L * L; g0++) glow[g0] = s[g0] === m0 ? 0 : 1;
    draw = function (now) { if (now - acc > 2400) { var n = 0; while (n < N * .15) n += wolff(); acc = now; }
      var m = major();
      for (var j = 0; j < ny; j++) for (var i = 0; i < nx; i++) { var k = i % L + (j % L) * L, x = i * D, y = j * D;
        if (i < L && j < L) glow[k] += ((s[k] === m ? 0 : 1) - glow[k]) * .12;
        var e = glow[k]; ctx.fillStyle = "hsla(" + (205 + (i * 7 + j * 13) % 30) + ",70%,48%," + (.1 + .1 * ((i * 5 + j * 11) % 7) / 7) + ")"; ctx.fillRect(x + 1, y + 1, D - 2, D - 2);
        if (e > .02) { ctx.fillStyle = "hsla(34,100%,62%," + .62 * e + ")"; ctx.fillRect(x + 1, y + 1, D - 2, D - 2); } }
      lines(); };
  } else {
    // Schematic, not a simulation: antiferromagnetic domains, hole stripes every eight columns, and d-wave pairs that appear and fade.
    var pairs = [];
    draw = function (now) { var t = (now - t0) / 1000, shift = 4 + .7 * Math.sin(t * .22);
      for (var j = 0; j < ny; j++) for (var i = 0; i < nx; i++) { var x = i * D, y = j * D, u = i + .35 * Math.sin(j * .55 + t * .6) - shift, c = Math.round(u / 8), d = u - 8 * c, hole = Math.exp(-d * d / .55), dom = Math.floor(u / 8), up = (i + j + dom) % 2 === 0;
        ctx.fillStyle = up ? "hsla(190,75%,52%," + (.34 * (1 - hole) + .03) + ")" : "hsla(232,70%,56%," + (.3 * (1 - hole) + .03) + ")"; ctx.fillRect(x + 1, y + 1, D - 2, D - 2);
        if (hole > .04) { ctx.fillStyle = "hsla(34,100%,60%," + .42 * hole * (.85 + .15 * Math.sin(t * 2 + j)) + ")"; ctx.fillRect(x + 1, y + 1, D - 2, D - 2); } }
      lines();
      if (still && !pairs.length) for (var a = 0; a < 7; a++) pairs.push({ i: Math.floor(nx * .5) + a * 3, j: 3 + a * 5 % 11, t: t - 1.4 });
      if (!still && pairs.length < 9 && Math.random() < .07) pairs.push({ i: Math.floor(rnd(nx * .46, nx - 2)), j: Math.floor(rnd(2, ny - 3)), t: t });
      pairs = pairs.filter(function (p) { return still || t - p.t < 4; });
      ctx.lineCap = "round"; ctx.lineWidth = 5;
      pairs.forEach(function (p) { var al = still ? 1 : Math.sin(Math.PI * (t - p.t) / 4), x = p.i * D + D / 2, y = p.j * D + D / 2;
        ctx.strokeStyle = "rgba(255,190,110," + .95 * al + ")"; ctx.beginPath(); ctx.moveTo(x - D, y); ctx.lineTo(x + D, y); ctx.stroke();
        ctx.strokeStyle = "rgba(124,196,255," + .95 * al + ")"; ctx.beginPath(); ctx.moveTo(x, y - D); ctx.lineTo(x, y + D); ctx.stroke();
        ctx.fillStyle = "rgba(255,255,255," + al + ")"; ctx.beginPath(); ctx.arc(x, y, 4.5, 0, 6.29); ctx.fill(); }); };
  }
  var frame = function (now) { if (!still) requestAnimationFrame(frame); if (!still && (!vis || document.hidden || now - last < 40)) return; last = now; ctx.clearRect(0, 0, w, h); draw(now); };
  size(); if ("ResizeObserver" in window) new ResizeObserver(function () { size(); if (still) requestAnimationFrame(frame); }).observe(cv);
  if ("IntersectionObserver" in window) new IntersectionObserver(function (es) { vis = es[0].isIntersecting; }).observe(cv);
  requestAnimationFrame(frame);
})();
