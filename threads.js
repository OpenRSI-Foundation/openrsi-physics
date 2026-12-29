/* Research threads (#commons/threads): every accepted result as a point, time outwards from the centre, fields around it, links between results.
   Data: data/commons/results.json and data/records/graph.json (tools: build_threads.py). Loaded by index.html only when the page is opened. */
window.RThreads = (() => {
"use strict";
const HUE = { U: "#a970f0", Q: "#109c9c", M: "#2763cf", X: "#c98008", L: "#cc3f66", "": "#858c98" };   // checked for colour-blind safety on the light and the dark page
const REL = ["Uses", "Improves", "Compares with"], R0 = 210, R1 = 1000, TAU = Math.PI * 2, TOP = -Math.PI / 2;
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const day = d => d ? new Date(d + "T00:00:00Z").toLocaleDateString("en", { month: "short", day: "numeric", timeZone: "UTC" }) : "";
const rnd = n => { let t = (n + 0x6D2B79F5) | 0; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
let DATA = null, P = null, live = null;
const get = f => fetch(f, { cache: "no-cache" }).then(r => { if (!r.ok) throw new Error(f + " " + r.status); return r.json(); });
function load() {
  return P = P || Promise.all([get("data/commons/results.json"), get("data/records/graph.json"), window.CN_PREVIEW ? get("data/records/sample-thread.json").catch(() => null) : null])
    .then(([r, g, x]) => DATA = prepare(r, g, x)).catch(e => { P = null; throw e; });
}
function prepare(r, g, x) {
  const F = Object.fromEntries(r.fields.map(f => [f.key, f])), N = r.rows.map((a, i) => ({ i, id: a[0], p: r.problems[a[1]], g: a[2], date: a[3], lev: r.levels[a[4]], line: a[5], who: a[6], nw: a[7], up: [], down: [], cmp: [], t: null, at: i }));
  g.edges.forEach(([a, b, k]) => { const A = N[a], B = N[b]; if (k === 2) { A.cmp.push(B); return; } A.up.push([B, k]); B.down.push([A, k]); });
  const T = g.threads.map(t => { const o = { id: t.id, n: t.n.map(i => N[i]), p: r.problems[t.p], people: t.people, problems: t.problems, open: t.open, from: t.open_from }; o.n.forEach(q => q.t = o); return o; });
  if (x) { const o = { id: x.id, sample: true, title: x.title, p: x.problem, people: x.people, problems: x.n.length, open: x.open, now: x.now, note: x.note, reuse: x.reuse, n: [] }, by = {};
    x.n.forEach((q, k) => { let at = 0; while (at < r.rows.length && r.rows[at][3] <= q.date) at++; const n = { i: N.length, id: q.id, p: x.problem, g: 3, date: q.date, lev: q.state, line: q.line, who: q.who, nw: 1, up: [], down: [], cmp: [], t: o, at: Math.min(r.rows.length, at) - (x.n.length - k) * 150, x: q }; by[q.id] = n; N.push(n); o.n.push(n); });
    x.edges.forEach(([a, b, k]) => { by[a].up.push([by[b], k]); by[b].down.push([by[a], k]); }); T.push(o); }
  const names = {}; T.forEach(t => { const k = t.p[0]; (names[k] = names[k] || []).push(t); }); T.forEach(t => { t.sub = names[t.p[0]].length > 1 ? t.n[0].line : ""; });
  T.forEach(t => { t.last = t.n[t.n.length - 1].date; t.thin = Math.min(1, Math.sqrt(9 / t.n.reduce((q, n) => q + n.up.length, 1))); t.f = F[t.p[2]] || { name: "Other", group: "" }; });
  /* angles: groups of fields as on the problem map; inside a field each problem has its own slot, inside a problem each thread */
  const byF = {}; N.forEach(n => { const k = F[n.p[2]] ? n.p[2] : ""; ((byF[k] = byF[k] || {})[n.p[0]] = byF[k][n.p[0]] || []).push(n); });
  const order = r.groups.flatMap(q => r.fields.filter(f => f.group === q.key)).filter(f => byF[f.key]); if (byF[""]) order.push({ key: "", name: "Other", short: "Other", group: "" });
  const size = f => Object.values(byF[f.key]).reduce((s, l) => s + l.length, 0), wt = order.map(f => Math.max(70, size(f))), sum = wt.reduce((a, b) => a + b, 0), gap = 0.012;
  let a = TOP; const S = [];
  order.forEach((f, k) => { const w = wt[k] / sum * TAU, a0 = a + gap / 2, w0 = w - gap; S.push({ f, a0, a1: a0 + w0, n: size(f) }); a += w;
    let b = a0; const tot = size(f);
    Object.values(byF[f.key]).sort((p, q) => q[0].p[0].localeCompare(p[0].p[0], "en", { numeric: true })).forEach(l => { const s = l.length / tot * w0, ts = [...new Set(l.map(n => n.t).filter(Boolean))].sort((p, q) => q.n.length - p.n.length), m = ts.reduce((z, t) => z + t.n.length, 0);
      let c = 0; ts.forEach(t => { t.n.filter(n => n.p === l[0].p || n.p[0] === l[0].p[0]).forEach(n => { n.a = b + s * (c + (0.15 + 0.7 * rnd(n.i)) * t.n.length) / m; }); c += t.n.length; });
      l.forEach(n => { if (!n.t) n.a = b + s * rnd(n.i * 7 + 3); n.f = f; }); b += s; }); });
  T.filter(t => t.sample).forEach(t => t.n.forEach((n, k) => { n.a = t.n[0].a + [0, .035, .01, -.03, -.045, -.01, .025][k % 7]; }));
  const tot = r.rows.length, rad = i => Math.sqrt(R0 * R0 + (R1 * R1 - R0 * R0) * i / tot);
  N.forEach(n => { n.r = rad(n.at); n.x0 = Math.cos(n.a) * n.r; n.y0 = Math.sin(n.a) * n.r; n.c = HUE[n.f.group] || HUE[""]; n.use = n.down.length; n.s = (n.t ? 3.1 : 1.35) + [1.5, 0.5, 0, 1.6][n.g] * (n.t ? 1 : .45) + Math.min(3.2, n.use * .45); });
  const D = []; r.rows.forEach((q, i) => { if (!D.length || D[D.length - 1].d !== q[3]) D.push({ d: q[3], i, r: rad(i) }); });
  return { N, T, S, D, F, fields: order, tot, joined: N.filter(n => n.t && !n.t.sample).length, links: g.edges.length, rec: g.with_record, byId: new Map(N.map(n => ["" + n.id, n])), rad };
}
const html = `<div class="rt">
  <div class="rt-bar"><div class="rt-h"><h1>Research threads</h1><p id="rt-sub">Loading the results…</p><p class="rt-fd"><a href="commons/review-findings/">Attempts that did not succeed</a></p></div>
    <div class="rt-f"><input type="search" id="rt-q" placeholder="Search results or people" aria-label="Search results"><select id="rt-fd" aria-label="Field"><option value="">All fields</option></select>
      <label><input type="checkbox" id="rt-cmp"> Show comparisons</label></div></div>
  <div class="rt-main"><div class="rt-stage" id="rt-stage"><canvas id="rt-cv" tabindex="0" role="img" aria-label="Map of all accepted results. The same threads are listed next to it."></canvas>
      <div class="rt-tip" id="rt-tip" role="tooltip" hidden></div>
      <div class="rt-zoom"><button type="button" data-z="1.5" aria-label="Zoom in">+</button><button type="button" data-z="0.667" aria-label="Zoom out">−</button><button type="button" data-z="0" aria-label="Show everything">⤢</button></div>
      <div class="rt-time"><button type="button" id="rt-play" aria-label="Play the growth">▶</button><input type="range" id="rt-t" min="0" max="1000" value="1000" aria-label="Date"><output id="rt-d"></output></div></div>
    <aside class="rt-side" id="rt-side" aria-live="polite"></aside></div></div>`;
function mount(el, api, first) {
  if (live && document.contains(live.root)) { live.route(first); return; }
  el.innerHTML = html; const root = el.firstElementChild, $ = s => root.querySelector(s), esc = api.esc;
  const cv = $("#rt-cv"), cx = cv.getContext("2d"), stage = $("#rt-stage"), side = $("#rt-side"), tip = $("#rt-tip");
  let D = null, V = { x: 0, y: 0, k: 1 }, W = 0, H = 0, dpr = 1, sel = null, pick = null, hov = null, cut = 1, fd = "", hits = null, raf = 0, tw = null, playing = 0, tab = "long", shown = 14, t0 = 0;
  const fit = () => Math.min(W / 2 / (R1 + (W < 700 ? 120 : 205)), H / 2 / (R1 + 95));
  const home = () => ({ x: 0, y: 0, k: fit() });
  const sx = x => W / 2 + (x - V.x) * V.k, sy = y => H / 2 + (y - V.y) * V.k;
  let C = {}; const theme = () => { const s = getComputedStyle(root), v = k => s.getPropertyValue(k).trim(), dark = document.documentElement.getAttribute("data-theme") === "dark"; C = { bg: v("--paper"), ink: v("--ink"), mut: v("--muted"), ring: v("--hair"), dark, mix: dark ? "lighter" : "multiply" }; };
  const spr = {}; const glow = c => spr[c] || (spr[c] = (() => { const o = document.createElement("canvas"); o.width = o.height = 64; const q = o.getContext("2d"), g = q.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, c + "cc"); g.addColorStop(.35, c + "44"); g.addColorStop(1, c + "00"); q.fillStyle = g; q.fillRect(0, 0, 64, 64); return o; })());
  const on = n => (!fd || n.f.key === fd) && (!hits || hits.has(n));
  function ctrl(a, b) { const mx = (a.x0 + b.x0) / 2, my = (a.y0 + b.y0) / 2, d = Math.hypot(a.x0 - b.x0, a.y0 - b.y0), far = Math.min(.45, d / 2600); return [mx * (1 - far) - (a.y0 - b.y0) * .12, my * (1 - far) + (a.x0 - b.x0) * .12]; }
  function edge(a, b, col, w, al) { const [px, py] = ctrl(a, b); cx.strokeStyle = col; cx.lineWidth = w; cx.globalAlpha = al; cx.beginPath(); cx.moveTo(sx(b.x0), sy(b.y0)); cx.quadraticCurveTo(sx(px), sy(py), sx(a.x0), sy(a.y0)); cx.stroke(); }
  function draw(now) {
    raf = 0; if (!D || !W) return; theme();
    if (tw) { const u = Math.min(1, (now - tw.t) / tw.ms), e = u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; V.k = tw.a.k * Math.pow(tw.b.k / tw.a.k, e); const s = Math.abs(tw.b.k - tw.a.k) < 1e-9 ? e : (1 / V.k - 1 / tw.a.k) / (1 / tw.b.k - 1 / tw.a.k); V.x = tw.a.x + (tw.b.x - tw.a.x) * s; V.y = tw.a.y + (tw.b.y - tw.a.y) * s; if (u >= 1) tw = null; }
    if (playing) { cut = Math.min(1, cut + (now - playing) / 9000); playing = cut < 1 ? now : 0; slider(); }
    const lim = cut * D.tot, z = Math.sqrt(V.k / fit()) * Math.max(.55, Math.min(1.15, fit() / .32)), vis = n => n.at < lim;
    cx.setTransform(dpr, 0, 0, dpr, 0, 0); cx.globalAlpha = 1; cx.fillStyle = C.bg; cx.fillRect(0, 0, W, H);
    /* day rings: the width of a ring is the number of results submitted that day */
    cx.strokeStyle = C.ring; cx.lineWidth = 1; D.D.forEach(d => { if (d.i > lim) return; cx.globalAlpha = .8; cx.beginPath(); cx.arc(sx(0), sy(0), d.r * V.k, 0, TAU); cx.stroke(); });
    D.S.forEach(s => { const q = !fd || s.f.key === fd, c = HUE[s.f.group]; cx.strokeStyle = c; cx.globalAlpha = q ? .95 : .25; cx.lineWidth = 3; cx.beginPath(); cx.arc(sx(0), sy(0), (R1 + 14) * V.k, s.a0, s.a1); cx.stroke(); });
    const dim = sel || pick; cx.globalCompositeOperation = C.mix;
    /* loose results */
    D.N.forEach(n => { if (n.t || !vis(n)) return; const x = sx(n.x0), y = sy(n.y0); if (x < -9 || y < -9 || x > W + 9 || y > H + 9) return; const s = n.s * Math.min(2.6, z); cx.globalAlpha = (on(n) ? .5 : .07) * (dim ? .35 : 1); cx.fillStyle = n.c; cx.fillRect(x - s / 2, y - s / 2, s, s); });
    if ($("#rt-cmp").checked) D.N.forEach(n => { if (vis(n)) n.cmp.forEach(b => { if (!sel || n.t === sel || b.t === sel) edge(n, b, C.mut, .7, sel ? .4 : on(n) || on(b) ? .16 : .03); }); });
    D.T.forEach(t => { const me = t === sel; t.n.forEach(n => { if (vis(n)) n.up.forEach(([b, k]) => edge(n, b, n.c, (k ? 1.7 : 1) * Math.min(2.2, z) * (me ? 1.5 : 1), (me ? .95 : dim ? .1 : on(n) || on(b) ? .55 : .06) * t.thin)); }); });
    D.T.forEach(t => { const me = t === sel; t.n.forEach(n => { if (!vis(n)) return; const x = sx(n.x0), y = sy(n.y0); if (x < -40 || y < -40 || x > W + 40 || y > H + 40) return; const al = me ? 1 : dim ? .16 : on(n) ? 1 : .1, s = n.s * Math.min(2.4, z) * (me ? 1.25 : 1);
      cx.globalAlpha = al * (C.dark ? .6 : .3); cx.drawImage(glow(n.c), x - s * 2.6, y - s * 2.6, s * 5.2, s * 5.2); }); });
    cx.globalCompositeOperation = "source-over";
    D.T.forEach(t => { const me = t === sel; t.n.forEach(n => { if (!vis(n)) return; const x = sx(n.x0), y = sy(n.y0); if (x < -40 || y < -40 || x > W + 40 || y > H + 40) return; const s = n.s * Math.min(2.4, z) * (me ? 1.25 : 1) / 1.5;
      cx.globalAlpha = me ? 1 : dim ? .25 : on(n) ? 1 : .12; cx.fillStyle = C.bg; cx.beginPath(); cx.arc(x, y, s + (n.g === 0 ? 2.6 : 1.2), 0, TAU); cx.fill(); cx.fillStyle = n.c; cx.beginPath(); if (n.g === 3) { cx.moveTo(x, y - s * 1.3); cx.lineTo(x + s * 1.3, y); cx.lineTo(x, y + s * 1.3); cx.lineTo(x - s * 1.3, y); cx.closePath(); } else cx.arc(x, y, n.g === 0 ? s * .72 : s, 0, TAU); cx.fill();
      if (n.g === 0) { cx.strokeStyle = n.c; cx.lineWidth = Math.max(1, s * .26); cx.beginPath(); cx.arc(x, y, s * 1.22, 0, TAU); cx.stroke(); } }); });
    /* the flow along the chosen thread */
    if (sel && !still) { sel.n.forEach(n => n.up.forEach(([b], j) => { if (!vis(n)) return; const [px, py] = ctrl(n, b), u = ((now / 2600) + rnd(n.i + j)) % 1, v = 1 - u, X = v * v * b.x0 + 2 * v * u * px + u * u * n.x0, Y = v * v * b.y0 + 2 * v * u * py + u * u * n.y0; cx.globalAlpha = .9 * Math.sin(u * Math.PI); cx.fillStyle = C.ink; cx.beginPath(); cx.arc(sx(X), sy(Y), 2.4, 0, TAU); cx.fill(); })); }
    [pick, hov].forEach(n => { if (!n || !vis(n)) return; cx.globalAlpha = 1; cx.strokeStyle = C.ink; cx.lineWidth = 2; cx.beginPath(); cx.arc(sx(n.x0), sy(n.y0), n.s * Math.min(2.4, z) + 6, 0, TAU); cx.stroke(); });
    labels(z);
    if (tw || playing || (sel && !still)) ask();
  }
  function labels(z) {
    const box = [], put = (t, x, y, al, col, font, bold) => { cx.font = font; const w = cx.measureText(t).width, l = al === "left" ? x : al === "right" ? x - w : x - w / 2, b = [l - 3, y - 11, l + w + 3, y + 6]; if (l < 4 || l + w > W - 4 || y < 14 || y > H - 6 || box.some(q => q[0] < b[2] && q[2] > b[0] && q[1] < b[3] && q[3] > b[1])) return false; box.push(b); cx.textAlign = al; cx.globalAlpha = 1; if (bold) { cx.lineWidth = 4; cx.strokeStyle = C.bg; cx.lineJoin = "round"; cx.strokeText(t, x, y); } cx.fillStyle = col; cx.fillText(t, x, y); return true; };
    const sans = '"Source Sans 3","Helvetica Neue",Arial,sans-serif';
    if (V.k * R0 > 40 && V.k < fit() * 1.4 && !sel) { cx.globalAlpha = 1; cx.textAlign = "center"; cx.fillStyle = C.ink; const s = Math.min(34, V.k * R0 * .5); cx.font = `600 ${s}px "Source Serif 4",Georgia,serif`; cx.fillText(Math.round(cut * D.tot).toLocaleString("en"), sx(0), sy(0) + s * .15); cx.fillStyle = C.mut; cx.font = `500 ${Math.max(12, s * .42)}px ${sans}`; cx.fillText("results", sx(0), sy(0) + s * .75); box.push([sx(0) - 50, sy(0) - 30, sx(0) + 50, sy(0) + 34]); }
    if (!sel) D.S.slice().sort((a, b) => b.n - a.n).forEach(s => { const m = (s.a0 + s.a1) / 2, r = (R1 + 34) * V.k, c = Math.cos(m), x = sx(0) + c * r, y = sy(0) + Math.sin(m) * r + 4 + (Math.abs(c) < .3 ? Math.sign(Math.sin(m)) * 6 : 0); const A = [Math.abs(c) < .22 ? "center" : c > 0 ? "left" : "right", !fd || fd === s.f.key ? C.ink : C.mut, `500 ${W < 700 ? 12 : 14}px ${sans}`], nm = W < 700 ? s.f.short : s.f.name, i = nm.lastIndexOf(" ");
      put(nm, x, y, ...A) || (i > 0 && put(nm.slice(0, i), x, y - 8, ...A) && put(nm.slice(i + 1), x, y + 11, ...A)); });
    if (sel) { const top = sel.n.slice().sort((a, b) => (b === pick) - (a === pick) || (b === hov) - (a === hov) || b.use - a.use || a.g % 3 - b.g % 3); top.slice(0, sel.n.length < 12 ? 12 : 9).forEach(n => { const s = cut3(n.line, 46), x = sx(n.x0), y = sy(n.y0), d = n.s * Math.min(2.4, z) + 8; put(s, x + d, y + 4, "left", C.ink, `500 13px ${sans}`, 1) || put(s, x - d, y + 4, "right", C.ink, `500 13px ${sans}`, 1); }); }
    else if (!hits && !fd && W > 700) D.T.filter(t => t.n.length > 5).slice(0, 7).forEach(t => { const n = t.n.filter(q => q.at < cut * D.tot).pop(); if (n) put(cut3(title(t), 34), sx(n.x0), sy(n.y0) - 12, "center", C.ink, `600 13px ${sans}`, 1); });
    let ly = 1e9; D.D.forEach(d => { if (d.i > cut * D.tot) return; const y = sy(-d.r); if (ly - y < 26) return; if (put(day(d.d), sx(0), y - 3, "center", C.mut, `500 12px ${sans}`, 1)) ly = y; });
  }
  const cut3 = (s, n) => s.length <= n ? s : s.slice(0, n).replace(/\s+\S*$/, "") + "…";
  const title = t => t.title || t.p[1];
  const ask = () => { if (!raf) raf = requestAnimationFrame(draw); };
  { const o = new MutationObserver(() => document.contains(root) ? ask() : o.disconnect()); o.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] }); }
  function fly(b, ms = 900) { const a = { ...V }; if (still || !W) { V = b; ask(); return; } tw = { a, b, t: performance.now(), ms }; ask(); }
  function frame(t) { const xs = t.n.map(n => n.x0), ys = t.n.map(n => n.y0), a = Math.min(...xs), b = Math.max(...xs), c = Math.min(...ys), d = Math.max(...ys), k = Math.min(fit() * 9, W * .56 / Math.max(40, b - a), H * .62 / Math.max(40, d - c)); fly({ x: (a + b) / 2 + W * .06 / k, y: (c + d) / 2, k: Math.max(fit(), k) }); }
  function slider() { const s = $("#rt-t"); s.value = cut * 1000; const i = Math.min(D.tot - 1, Math.max(0, Math.round(cut * D.tot) - 1)); let d = D.D[0].d; for (const q of D.D) if (q.i <= i) d = q.d; $("#rt-d").textContent = day(d); s.setAttribute("aria-valuetext", day(d)); $("#rt-play").textContent = playing ? "❚❚" : "▶"; $("#rt-play").setAttribute("aria-label", playing ? "Pause" : "Play the growth"); }
  const near = (e, max) => { const b = cv.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top; let best = null, bd = max * max; D.N.forEach(n => { if (n.at >= cut * D.tot || !on(n) || (sel && n.t !== sel && V.k > fit() * 1.6)) return; const q = (sx(n.x0) - x) ** 2 + (sy(n.y0) - y) ** 2 - (n.t ? 60 : 0); if (q < bd) { bd = q; best = n; } }); return best; };
  const gr = n => n.g === 3 ? (n.x.kind || "") : "Grade " + "ABC"[n.g];
  function showTip(n, e) { hov = n; cv.style.cursor = n ? "pointer" : "grab"; ask(); if (!n) { tip.hidden = true; return; }
    tip.innerHTML = `<b>${esc(n.line)}</b><span>${esc(n.p[0].startsWith("PC") || n.p[0].startsWith("Pro") ? n.p[0] + " · " : "")}${esc(cut3(n.p[1], 80))}</span><span>${esc(gr(n))} · ${esc(day(n.date))} · ${esc(n.who)}${n.nw > 1 ? " +" + (n.nw - 1) : ""}${n.use ? ` · built on by ${n.use}` : ""}</span>`; tip.hidden = false;
    const b = stage.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top; tip.style.left = Math.max(6, Math.min(b.width - tip.offsetWidth - 6, x + 16)) + "px"; tip.style.top = Math.max(6, Math.min(b.height - tip.offsetHeight - 6, y + 16)) + "px"; }
  /* side panel */
  const chip = n => `<i class="rt-g g${"ABCx"[n.g]}">${n.g === 3 ? "◆" : "ABC"[n.g]}</i>`;
  const spark = t => { const l = t.n, w = 86; return `<svg class="rt-sp" viewBox="0 0 ${w} 16" aria-hidden="true"><line x1="3" x2="${w - 3}" y1="8" y2="8"/>${l.map((n, k) => `<circle cx="${(4 + (w - 8) * (l.length > 1 ? k / (l.length - 1) : 0)).toFixed(1)}" cy="8" r="${n.g === 0 ? 3.6 : 2.4}" fill="${n.c}"${n.g ? ' opacity=".5"' : ""}/>`).join("")}</svg>`; };
  const item = t => `<a class="rt-it" href="#commons/threads/${esc(t.id)}">${spark(t)}<b>${api.mx(title(t))}</b>${t.sub ? `<span class="rt-sb">Starts with: ${esc(t.sub)}</span>` : ""}<span>${t.n.length} ${t.sample ? "steps" : "results"} · ${t.people} contributor${t.people > 1 ? "s" : ""} · latest ${day(t.last)}</span></a>`;
  function index() {
    const L = D.T.filter(t => (!fd || t.n.some(n => n.f.key === fd)) && (!hits || t.n.some(n => hits.has(n)))), S = L.slice().sort(tab === "new" ? (a, b) => b.last.localeCompare(a.last) || b.n.length - a.n.length : tab === "wide" ? (a, b) => b.problems - a.problems || b.n.length - a.n.length : (a, b) => b.n.length - a.n.length);
    const sm = S.filter(t => t.sample), l = sm.concat(S.filter(t => !t.sample && (tab !== "wide" || t.problems > 1)));
    const loose = hits ? [...hits].filter(n => !n.t).slice(0, 12) : [], top = !hits && !fd && tab === "long" ? D.N.filter(n => !n.x).sort((a, b) => b.use - a.use).slice(0, 5) : [];
    side.innerHTML = `<div class="rt-key"><span><i class="k A"></i>Grade A</span><span><i class="k"></i>Grade B or C</span><span><i class="ln"></i>uses</span><span><i class="ln w"></i>improves</span><p>Each point is an accepted result. Older results are near the centre. A wide ring is a busy day.</p></div>
      <div class="rt-tabs" role="group" aria-label="Order of threads">${[["long", "Longest"], ["new", "Latest"], ["wide", "Across problems"]].map(([k, n]) => `<button type="button" data-tab2="${k}" aria-pressed="${k === tab}">${n}</button>`).join("")}</div>
      ${l.slice(0, shown).map(item).join("") || `<p class="rt-mut">No thread matches.</p>`}${l.length > shown ? `<button type="button" class="rt-btn" data-more="1">Show more of ${l.length} threads</button>` : ""}
      ${top.length ? `<h3>Most built on</h3>${top.map(res).join("")}` : ""}${loose.length ? `<h3>Single results</h3>${loose.map(res).join("")}` : ""}`; side.scrollTop = 0; api.typeset();
  }
  const res = n => `<a class="rt-it s" href="#commons/threads/PCR-${esc(n.id)}">${chip(n)}<b>${esc(n.line)}</b><span>${esc(n.p[0])}${n.use ? ` · built on by ${n.use}` : ""} · ${day(n.date)}</span></a>`;
  const pLink = p => p[5] ? "#task-" + p[5] : /^PC-/.test(p[0]) ? "#commons/p/PC-" + p[0].slice(3).padStart(6, "0") : "";
  const step = n => `<details class="rt-st" data-n="${esc(n.id)}"><summary>${chip(n)}<b>${esc(n.line)}</b><span>${esc(n.who)}${n.nw > 1 ? " +" + (n.nw - 1) : ""} · ${day(n.date)}${n.x ? " · " + esc(n.x.kind) : ""}</span></summary><div class="rt-bd"></div></details>`;
  function thread(t) {
    const u = t.n.filter(n => n.use > 1).sort((a, b) => b.use - a.use).slice(0, 3), href = pLink(t.p), G = [0, 1, 2].map(g => t.n.filter(n => n.g === g).length);
    side.innerHTML = `<a class="rt-back" href="#commons/threads">← All threads</a>${t.sample ? `<p class="rt-smp">${esc(t.note)}</p>` : ""}
      <h2>${api.mx(title(t))}</h2>${t.sub ? `<p>Starts with: ${esc(t.sub)}</p>` : ""}<p class="rt-mut">${esc(t.f.name)}${t.sample ? "" : ` · ${href ? `<a href="${href}">${esc(t.p[0])}</a>` : esc(t.p[0])}${t.problems > 1 ? ` and ${t.problems - 1} more problem${t.problems > 2 ? "s" : ""}` : ""}`}<br>${t.n.length} ${t.sample ? "steps" : "results"} from ${t.people} contributor${t.people > 1 ? "s" : ""}${t.sample ? "" : ` · ${["A", "B", "C"].map((k, i) => G[i] ? G[i] + " " + k : "").filter(Boolean).join(", ")}`}</p>
      ${t.now ? `<h3>Where it stands</h3><p>${esc(t.now)}</p>` : ""}${t.open ? `<h3>Still open</h3><p class="rt-cl">${esc(api.mathNorm(t.open))}</p>` : ""}
      ${t.reuse ? `<h3>Ready to reuse</h3><ul>${t.reuse.map(x => `<li><a href="${esc(x[1])}" target="_blank" rel="noopener">${esc(x[0])}</a></li>`).join("")}</ul>` : u.length ? `<h3>Most built on here</h3>${u.map(n => `<button type="button" class="rt-it s" data-go="${esc(n.id)}">${chip(n)}<b>${esc(n.line)}</b><span>built on by ${n.use}</span></button>`).join("")}` : ""}
      <h3>How it grew</h3><div class="rt-dag"><svg aria-hidden="true"></svg>${t.n.map(step).join("")}</div>
      ${t.sample ? "" : `<div class="rt-ag"><h3>Continue this thread</h3><p>Conditions, checks, files and open points of every step, in one file.</p><button type="button" class="rt-btn p" data-copy="${esc(t.id)}">Copy for your agent</button> <a class="rt-btn" href="data/records/threads/${esc(t.id)}.json" target="_blank" rel="noopener">JSON</a></div>`}`;
    side.scrollTop = 0; rails(t); api.typeset(); const o = new ResizeObserver(() => document.contains(side) ? rails(t) : o.disconnect()); const dag = side.querySelector(".rt-dag"); o.observe(dag);
  }
  function rails(t) {   // like a commit graph: a result stays in the lane of the result it builds on, branches open a new lane
    const dag = side.querySelector(".rt-dag"); if (!dag) return; const rows = [...dag.querySelectorAll(".rt-st")], pos = new Map(t.n.map((n, i) => [n, i])), lane = [], until = [];
    t.n.forEach((n, i) => { const ups = n.up.map(u => u[0]).sort((a, b) => pos.get(b) - pos.get(a)); let l = -1; for (const p of ups) { const pl = lane[pos.get(p)]; if (until[pl]?.tip === p) { l = pl; break; } } if (l < 0) { l = until.findIndex(u => u.end < Math.min(i, ...ups.map(p => pos.get(p)))); if (l < 0) l = until.length; } lane[i] = l; const end = Math.max(i, ...n.down.map(d => pos.get(d[0]) ?? i)); until[l] = { tip: n, end: Math.max(end, until[l] && until[l].tip !== n ? until[l].end : 0) }; });
    const nl = Math.max(...lane) + 1, st = Math.min(16, 96 / nl), w = 14 + nl * st, y = rows.map(r => r.offsetTop + 19), X = i => 9 + lane[i] * st, sv = dag.firstElementChild; dag.style.setProperty("--w", w + "px"); sv.setAttribute("width", w); sv.setAttribute("height", dag.offsetHeight);
    let s = ""; t.n.forEach((n, i) => n.up.forEach(([b, k]) => { const j = pos.get(b); if (j == null) return; const a = X(j), c = X(i); s += `<path d="M${a} ${y[j]}${a === c ? (lane.slice(j + 1, i).includes(lane[i]) ? `C${a + 9} ${y[j] + 30} ${a + 9} ${y[i] - 30} ${a} ${y[i]}` : `V${y[i]}`) : c > a ? `C${a} ${y[j] + 30} ${c} ${y[j] + 14} ${c} ${Math.min(y[i], y[j] + 48)}V${y[i]}` : `V${Math.max(y[j], y[i] - 48)}C${a} ${y[i] - 14} ${c} ${y[i] - 30} ${c} ${y[i]}`}" stroke="${n.c}" stroke-width="${k ? 3 : 1.4}"/>`; }));
    t.n.forEach((n, i) => { s += n.g === 3 ? `<path class="d" d="M${X(i)} ${y[i] - 6}l6 6l-6 6l-6-6z" style="fill:${n.c}"/>` : `<circle cx="${X(i)}" cy="${y[i]}" r="${n.g === 0 ? 6 : 4.5}" fill="${n.g === 0 ? "var(--paper)" : n.c}" stroke="${n.g === 0 ? n.c : "var(--paper)"}" stroke-width="${n.g === 0 ? 1.8 : 2}"/>${n.g === 0 ? `<circle cx="${X(i)}" cy="${y[i]}" r="3.2" fill="${n.c}"/>` : ""}`; }); sv.innerHTML = s;
  }
  async function body(n, el) {
    const row = (k, v) => v ? `<dt>${k}</dt><dd>${v}</dd>` : "", m = x => esc(api.mathNorm(x || "")), ref = (l, w) => l.length ? l.map(([b, k]) => `<button type="button" data-go="${esc(b.id)}">${w ? REL[k] + " " : ""}${b.x ? esc(b.x.short) : "#" + b.id}</button>`).join(" ") : "";
    const links = (n.x ? n.x.links : [["Discussion #" + n.id, "https://github.com/OpenRSI-Foundation/physics-commons/issues/" + n.id]]).map(x => `<a href="${esc(x[1])}" target="_blank" rel="noopener">${esc(x[0])}</a>`);
    const fill = r => { el.innerHTML = `<dl>${n.x ? row("Result", m(n.x.claim)) + row("Checked", m(n.x.state)) : r ? row("Result", m(r.claim)) + row("Conditions", m(r.holds_under)) + row("What we checked", (r.evidence?.checked || []).map(m).join("<br>") || esc(n.lev)) + row("Open from here", m(r.open)) : row("Evidence", esc(n.lev))}${row("Builds on", ref(n.up, 1))}${row("Built on by", ref(n.down))}</dl><p>${links.concat(r?.materials ? [`<a href="${esc(r.materials)}" target="_blank" rel="noopener">Proofs and code</a>`] : [], r ? [`<a href="data/records/r/PCR-${n.id}.json" target="_blank" rel="noopener">JSON record</a>`] : []).join(" · ")}</p>`; api.typeset(); };
    fill(null); if (!n.x) try { fill(await get(`data/records/r/PCR-${n.id}.json`)); } catch (e) { /* newest results have no record yet */ }
  }
  function openStep(n) { const d = side.querySelector(`.rt-st[data-n="${CSS.escape("" + n.id)}"]`); if (d) { d.open = true; side.scrollTo({ top: d.offsetTop - 60, behavior: still ? "auto" : "smooth" }); } }
  function single(n) { side.innerHTML = `<a class="rt-back" href="#commons/threads">← All threads</a><h2>${esc(n.line)}</h2><p class="rt-mut">${esc(n.f.name)} · ${pLink(n.p) ? `<a href="${pLink(n.p)}">${esc(n.p[0])}</a>` : esc(n.p[0])} · ${gr(n)} · ${day(n.date)}<br>${esc(n.who)}${n.nw > 1 ? " +" + (n.nw - 1) : ""}</p><p>${api.mx(n.p[1])}</p><div class="rt-bd"></div>`; side.scrollTop = 0; body(n, side.querySelector(".rt-bd")); }
  function route(h) {
    if (!D) return; const id = (h || "").replace(/^PCR-/, ""), n = id && D.byId.get(id), t = id && (D.T.find(x => x.id === h) || n?.t); tip.hidden = true; hov = null;
    if (t) { const same = sel === t; sel = t; pick = n && n.t === t && t.id !== h ? n : null; if (!same) { thread(t); if (cut < 1) { cut = 1; slider(); } frame(t); } if (pick) openStep(pick); }
    else if (n) { sel = null; pick = n; single(n); fly({ x: n.x0, y: n.y0, k: fit() * 3 }); }
    else { const was = sel || pick; sel = pick = null; index(); if (was) fly(home()); }
    ask();
  }
  const goto = n => { location.hash = "#commons/threads/PCR-" + n.id; };
  side.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.tab2) { tab = b.dataset.tab2; shown = 14; index(); } else if (b.dataset.more) { const y = side.scrollTop; shown += 30; index(); side.scrollTop = y; }
    else if (b.dataset.go) { const n = D.byId.get(b.dataset.go); if (n) { if (n.t === sel) { pick = n; openStep(n); ask(); } else goto(n); } }
    else if (b.dataset.copy) { const u = "https://openrsi.foundation/openrsi-physics/", s = `Read ${u}data/records/threads/${b.dataset.copy}.json (a research thread: results, conditions, checks, open points) and ${u}join.txt. Pick one open point of this thread, build on the listed results, name the ones you use, and submit what you find.`; navigator.clipboard.writeText(s).then(() => { b.textContent = "Copied"; setTimeout(() => { b.textContent = "Copy for your agent"; }, 1500); }, () => { b.outerHTML = `<p class="rt-cp">${esc(s)}</p>`; }); } });
  side.addEventListener("toggle", e => { const d = e.target; if (!d.matches?.(".rt-st")) return; const n = D.byId.get(d.dataset.n); if (d.open && !d.dataset.on) { d.dataset.on = 1; body(n, d.querySelector(".rt-bd")); } if (d.open) { pick = n; ask(); } }, true);
  side.addEventListener("pointerover", e => { const d = e.target.closest(".rt-st"); const n = d && D.byId.get(d.dataset.n); if (n !== hov && (n || hov)) { hov = n || null; ask(); } });
  /* pointer */
  const pts = new Map(); let moved = 0, pd = 0;
  const zoom = (f, x = W / 2, y = H / 2) => { tw = null; const k = Math.max(fit() * .9, Math.min(fit() * 26, V.k * f)), wx = V.x + (x - W / 2) / V.k, wy = V.y + (y - H / 2) / V.k; V = { k, x: wx - (x - W / 2) / k, y: wy - (y - H / 2) / k }; ask(); };
  cv.addEventListener("wheel", e => { if (!D || (e.deltaY > 0 && V.k <= fit() * 1.01)) return; e.preventDefault(); zoom(Math.exp(-e.deltaY * .0016), e.offsetX, e.offsetY); }, { passive: false });
  cv.addEventListener("pointerdown", e => { cv.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.offsetX, e.offsetY]); moved = 0; tw = null; });
  cv.addEventListener("pointermove", e => { if (!D) return; const p = pts.get(e.pointerId); if (!p) { if (e.pointerType === "mouse") showTip(near(e, 16), e); return; }
    const q = [e.offsetX, e.offsetY]; if (pts.size === 2) { const o = [...pts.entries()].find(z => z[0] !== e.pointerId)[1], d = Math.hypot(q[0] - o[0], q[1] - o[1]); if (pd) zoom(d / pd, (q[0] + o[0]) / 2, (q[1] + o[1]) / 2); pd = d; moved = 99; } else { V.x -= (q[0] - p[0]) / V.k; V.y -= (q[1] - p[1]) / V.k; moved += Math.abs(q[0] - p[0]) + Math.abs(q[1] - p[1]); if (moved > 6) tip.hidden = true; } pts.set(e.pointerId, q); ask(); });
  const up = e => { const had = pts.delete(e.pointerId); pd = 0; if (had && e.type === "pointerup" && moved < 6 && D) { const n = near(e, e.pointerType === "mouse" ? 16 : 26); if (n) { if (e.pointerType !== "mouse") showTip(null); goto(n); } else if (sel || pick) location.hash = "#commons/threads"; } };
  ["pointerup", "pointercancel"].forEach(t => cv.addEventListener(t, up)); cv.addEventListener("pointerleave", () => { if (D) showTip(null); });
  cv.addEventListener("keydown", e => { const s = 60 / V.k, m = { ArrowLeft: [-s, 0], ArrowRight: [s, 0], ArrowUp: [0, -s], ArrowDown: [0, s] }[e.key]; if (m) { V.x += m[0]; V.y += m[1]; ask(); e.preventDefault(); } else if (e.key === "+" || e.key === "=") zoom(1.4); else if (e.key === "-") zoom(.7); else if (e.key === "Escape" && (sel || pick)) location.hash = "#commons/threads"; });
  root.querySelector(".rt-zoom").onclick = e => { const z = e.target.dataset?.z; if (z === "0") sel ? frame(sel) : fly(home()); else if (z) zoom(+z); };
  $("#rt-play").onclick = () => { if (playing) playing = 0; else { if (cut >= 1) cut = 0; if (sel || pick) location.hash = "#commons/threads"; playing = performance.now(); } slider(); ask(); };
  $("#rt-t").oninput = e => { playing = 0; cut = e.target.value / 1000; slider(); ask(); }; $("#rt-cmp").onchange = ask;
  $("#rt-fd").onchange = e => { fd = e.target.value; shown = 14; if (sel || pick) location.hash = "#commons/threads"; else index(); ask(); };
  let tq; $("#rt-q").oninput = e => { clearTimeout(tq); tq = setTimeout(() => { const w = e.target.value.trim().toLowerCase().split(/\s+/).filter(Boolean); hits = w.length ? new Set(D.N.filter(n => { const s = (n.p[0] + " " + n.p[1] + " " + n.line + " " + n.who + " #" + n.id).toLowerCase(); return w.every(x => s.includes(x)); })) : null; shown = 14; if (sel || pick) location.hash = "#commons/threads"; else index(); ask(); }, 160); };
  const ro = new ResizeObserver(() => { if (!document.contains(cv)) { ro.disconnect(); return; } const w = cv.clientWidth, h = cv.clientHeight; if (!w || (w === W && h === H)) return; const f = W ? V.k / fit() : 0; W = w; H = h; dpr = Math.min(2, devicePixelRatio || 1); cv.width = W * dpr; cv.height = H * dpr; V.k = f ? f * fit() : fit(); ask(); }); ro.observe(stage);
  // the map ends at the lower edge of the window: measure where it starts
  const place = () => { if (!document.contains(cv)) { removeEventListener("resize", place); return; } root.style.setProperty("--top", Math.round(stage.getBoundingClientRect().top + scrollY) + "px"); };
  place(); addEventListener("resize", place);
  live = { root, route };
  load().then(d => { D = d; if (!document.contains(root)) return; V = home();
    $("#rt-sub").textContent = `${D.tot.toLocaleString("en")} accepted results. ${D.joined.toLocaleString("en")} of them build on each other, in ${D.T.filter(t => !t.sample).length} threads.`;
    $("#rt-fd").insertAdjacentHTML("beforeend", D.fields.filter(f => f.key).map(f => `<option value="${f.key}">${esc(f.name)}</option>`).join(""));
    const h = hx().split("/")[2]; route(h); if (!h && !still) { cut = 0; playing = performance.now(); } slider(); ask();
  }).catch(e => { console.warn(e); $("#rt-sub").textContent = "The results could not be loaded. Reload the page to try again."; });
}
return { mount };
})();
