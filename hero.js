/* OpenRSI-Physics homepage feature figures (2026-11-29, sixth version "home6": no dark card; both figures sit on the page and
   take every colour from CSS variables (--hb-*, --hg-*, --hU-* ... in index.html), light palette in the light theme and a dark
   palette in the dark theme. Fifth version: bench labels centred on their slabs, apex labelled on its own top face; commons
   palette toned down, line-only icons, full field names).
   (The Discoveries image, img/hero-d7-packing.webp, is an offline path-traced render; see figs_src/hero/.)
   heroBench:   what OpenPhysics-Bench measures, as a stack of isometric slabs, read bottom to top:
                Physics -> Reasoning -> one slab tiled 2 x 2 with the four kinds of work the problems demand (Proof: Lean 4
                kernel-checked; Computation: simulation and numerics; Construction: exact certified objects such as packings;
                Bounds: rigorous upper and lower bounds) -> Autonomous research (gold; every problem is a long agent run).
                Seven labels, no numbers.
   heroCommons: the fields of physics as a honeycomb that fills the card and runs past its edges: 19 labelled field tiles in
                five contiguous clusters, one colour per major category (universe and fundamental interactions; quantum and
                microscopic; matter and many-body; mathematical and classical; life and interdisciplinary). Unlabelled faint
                tiles take the colour of the nearest cluster. No status encoding, no legend; the rows argument is unused.
   One line-icon set for both (24-unit grid, round caps and joins, one stroke width). Static inline SVG, viewBox 400 x 500
   (card aspect 4:5). Colours: CSS variables only (index.html, block "home6"), so the figures follow the site theme. */
(function () {
"use strict";
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const T = (x, y, s, cls, a) => `<text class="${cls}" x="${x}" y="${y}"${a ? ` text-anchor="${a}"` : ""}>${esc(s)}</text>`;
const f1 = v => (+v).toFixed(1);
const pts = a => a.map(p => f1(p[0]) + "," + f1(p[1])).join(" ");
const poly = (n, f) => Array.from({ length: n + 1 }, (_, i) => f(i / n)).map((p, i) => (i ? "L" : "M") + f1(p[0]) + " " + f1(p[1])).join("");

/* ---------- the icon set: 24 x 24 grid, drawn with stroke; class "k" = solid accent fill ---------- */
const ICON = {
  // physics: an atom (three orbits and a nucleus)
  atom: () => [0, 60, 120].map(r => `<ellipse cx="12" cy="12" rx="10.5" ry="4.1" transform="rotate(${r} 12 12)"/>`).join("") + `<circle class="k" cx="12" cy="12" r="1.9"/>`,
  // reasoning: two premises converge on a statement, which implies the next
  reason: () => `<circle cx="5" cy="4.5" r="2.2"/><circle cx="19" cy="4.5" r="2.2"/><path d="M6.6 6.2L10.6 10.6M17.4 6.2L13.4 10.6"/>` +
    `<circle class="k" cx="12" cy="12.4" r="2.2"/><path d="M12 14.8V21.5M9 18.6L12 21.6L15 18.6"/>`,
  // formal proof: turnstile with a check
  proof: () => `<path d="M3.5 3.5V20.5M3.5 12H13"/><path d="M13.5 16L16.6 19.2L22 11.5"/>`,
  // computation: a sampled wave
  comp: () => `<path class="th dash" d="M1.5 12H22.5"/><path d="${poly(48, t => [1.5 + 21 * t, 12 - 7 * Math.sin(t * 3 * Math.PI)])}"/>` +
    [1, 3, 5].map(j => `<circle class="k" cx="${f1(1.5 + 21 * j / 6)}" cy="${f1(12 - 7 * Math.sin(j / 6 * 3 * Math.PI))}" r="1.5"/>`).join(""),
  // construction: seven equal discs in a hexagonal packing
  pack: () => [[0, 0], [2, 0], [-2, 0], [1, 1.732], [-1, 1.732], [1, -1.732], [-1, -1.732]].map(([a, b], i) =>
    `<circle${i ? "" : ` class="k"`} cx="${f1(12 + a * 4.3)}" cy="${f1(12 + b * 4.3)}" r="3.6"/>`).join(""),
  // rigorous bounds: an upper and a lower bound closing on a value
  bound: () => `<path d="M2 3.5C10 3.5 13 10.6 22 11.2M2 20.5C10 20.5 13 13.4 22 12.8"/><path class="th" d="M2 12H22"/><circle class="k" cx="21" cy="12" r="1.6"/>`,
  // autonomous research: a spark with its orbit
  orbit: () => `<path class="kf" d="M12 6.2L13.5 10.5L17.8 12L13.5 13.5L12 17.8L10.5 13.5L6.2 12L10.5 10.5Z"/>` +
    `<ellipse cx="12" cy="12" rx="11" ry="4.6" transform="rotate(-28 12 12)"/><circle class="k" cx="21.3" cy="7.6" r="1.6"/>`,
  // fields
  qubit: () => `<circle cx="12" cy="12" r="9.5"/><ellipse class="th" cx="12" cy="12" rx="9.5" ry="3.3"/><path d="M12 12L17.2 5.6"/><circle class="k" cx="17.4" cy="5.4" r="1.7"/>`,
  lattice: () => `<path d="M3.5 8.5H15.5V20.5H3.5ZM8.5 3.5H20.5V15.5H8.5ZM3.5 8.5L8.5 3.5M15.5 8.5L20.5 3.5M15.5 20.5L20.5 15.5M3.5 20.5L8.5 15.5"/>` +
    [[3.5, 8.5], [15.5, 8.5], [15.5, 20.5], [3.5, 20.5], [8.5, 3.5], [20.5, 3.5], [20.5, 15.5], [8.5, 15.5]].map(([x, y]) => `<circle class="k" cx="${x}" cy="${y}" r="1.5"/>`).join(""),
  bell: () => `<path d="${poly(40, t => [2 + 20 * t, 19.5 - 15 * Math.exp(-Math.pow((t - 0.5) / 0.19, 2) / 2)])}"/><path class="th" d="M2 20.5H22"/>` +
    [0.3, 0.5, 0.7].map(t => `<path class="th" d="M${f1(2 + 20 * t)} 20.5V${f1(19.5 - 15 * Math.exp(-Math.pow((t - 0.5) / 0.19, 2) / 2) + 1.5)}"/>`).join(""),
  knot: () => `<path d="${poly(120, u => { const t = 2 * Math.PI * u; return [12 + 3.6 * (Math.sin(t) + 2 * Math.sin(2 * t)), 12.6 + 3.6 * (Math.cos(t) - 2 * Math.cos(2 * t))]; })}Z"/>`,
  feyn: () => `<path d="M2.5 3.5L7.5 12L2.5 20.5M21.5 3.5L16.5 12L21.5 20.5"/>` +
    `<path d="${poly(32, t => [7.5 + 9 * t, 12 + 1.8 * Math.sin(t * 6 * Math.PI)])}"/><circle class="k" cx="7.5" cy="12" r="1.6"/><circle class="k" cx="16.5" cy="12" r="1.6"/>`,
  // gravitation: a mass curving a spacetime grid
  well: () => [0, 1, 2].map(j => `<path class="${j ? "th" : ""}" d="${poly(36, t => [1.5 + 21 * t, 8 + j * 5 + (9 - 3 * j) * Math.exp(-Math.pow((t - 0.5) / 0.16, 2) / 2)])}"/>`).join("") +
    `<circle class="k" cx="12" cy="11.5" r="3"/>`,
  // optics: a lens bringing parallel rays to a focus
  lens: () => `<path d="M10 2.5Q14.2 12 10 21.5Q5.8 12 10 2.5Z"/><path class="th" d="M1.5 6H9M1.5 12H9M1.5 18H9"/><path d="M11 6L21 12M11 12H21M11 18L21 12"/><circle class="k" cx="21" cy="12" r="1.5"/>`,
  levels: () => `<path d="M2.5 5H10.5M2.5 19H10.5M6.5 7V16.5M4.4 14.4L6.5 16.6L8.6 14.4"/>` +
    `<path d="${poly(30, t => [12 + 9 * t, 12 + 2 * Math.sin(t * 5 * Math.PI)])}"/><path d="M19.2 9.6L21.6 12L19.2 14.4"/><circle class="k" cx="6.5" cy="5" r="1.6"/>`,
  vortex: () => `<path d="${poly(90, u => { const t = u * 3.3 * Math.PI, r = 1 + 2.85 * t / Math.PI; return [12 + r * Math.cos(t), 12 + r * Math.sin(t)]; })}"/><circle class="k" cx="12" cy="12" r="1.4"/>`,
  pend: () => `<path d="M7.5 2.5H16.5M12 2.5L6.5 10.5M6.5 10.5L15.5 17.5"/><circle class="k" cx="6.5" cy="10.5" r="2"/><circle class="k" cx="15.5" cy="17.5" r="2.5"/>` +
    `<path class="th dash" d="${poly(20, t => [3 + 17 * t, 18.5 + 3.2 * Math.sin(t * Math.PI)])}"/>`,
  chain: () => { const p = [[3, 17], [5.5, 10.5], [10, 14], [12.5, 7], [17.5, 8], [20.5, 13.5], [16.5, 19]]; return `<path d="M${p.map(q => q.join(" ")).join("L")}"/>` + p.map(([x, y], i) => `<circle class="${i % 2 ? "k" : "w"}" cx="${x}" cy="${y}" r="2"/>`).join(""); },
  galaxy: () => [0, 1].map(a => `<path d="${poly(50, u => { const t = u * 2.4 * Math.PI, r = 1.3 + 3.2 * t / Math.PI, th = t + a * Math.PI; const x = r * Math.cos(th), y = 0.55 * r * Math.sin(th); return [12 + x * Math.cos(-0.35) - y * Math.sin(-0.35), 12 + x * Math.sin(-0.35) + y * Math.cos(-0.35)]; })}"/>`).join("") + `<circle class="k" cx="12" cy="12" r="1.9"/>`,
  dna: () => `<path d="${poly(48, t => [12 + 6 * Math.sin(t * 2 * Math.PI), 2 + 20 * t])}"/><path d="${poly(48, t => [12 - 6 * Math.sin(t * 2 * Math.PI), 2 + 20 * t])}"/>` +
    [0.1, 0.22, 0.38, 0.62, 0.78, 0.9].map(t => { const d = 6 * Math.sin(t * 2 * Math.PI); return `<path class="th" d="M${f1(12 - Math.abs(d) + 0.8)} ${f1(2 + 20 * t)}H${f1(12 + Math.abs(d) - 0.8)}"/>`; }).join(""),
  // nuclear: a cluster of nucleons drawn back to front, each an outline that hides the ones behind it (class "w" = background fill)
  nucleus: () => [[9, 7.6], [15, 7.6], [6, 12.2], [12, 11.8], [18, 12.2], [9, 16.6], [15, 16.6]]
    .map(([x, y]) => `<circle class="w" cx="${x}" cy="${y}" r="3.5"/>`).join(""),
  // cosmology: the expanding universe as a flared cone from a point, with galaxies on the last slice
  cosmo: () => `<path d="M2 12C8 11.4 13 7.6 19.5 2.8M2 12C8 12.6 13 16.4 19.5 21.2"/><ellipse cx="19.5" cy="12" rx="2.6" ry="9.2"/>` +
    `<path class="th" d="M9 9.3V14.7M14 6.6V17.4"/><circle class="k" cx="2.2" cy="12" r="1.5"/><circle class="k" cx="19.6" cy="8" r="1"/><circle class="k" cx="20" cy="14.5" r="1"/>`,
  // quantum physics: a wave packet psi under its envelope
  psi: () => `<path class="th dash" d="${poly(40, t => [2 + 20 * t, 15 - 10 * Math.exp(-Math.pow((t - 0.5) / 0.2, 2) / 2)])}"/>` +
    `<path d="${poly(80, t => [2 + 20 * t, 15 - 10 * Math.exp(-Math.pow((t - 0.5) / 0.2, 2) / 2) * Math.cos((t - 0.5) * 7 * Math.PI)])}"/><path class="th" d="M2 15H22"/>`,
  // materials: a layered crystal (three stacked sheets with atoms)
  layers: () => [0, 1, 2].map(j => { const y = 6 + j * 6; return `<path class="${j === 1 ? "th" : ""}" d="M2.5 ${y + 2.5}L8 ${y - 1.5}H21.5L16 ${y + 2.5}Z"/>`; }).join("") +
    [[8, 4.5], [15, 4.5], [12, 10.5], [9, 16.5], [16, 16.5]].map(([x, y], i) => `<circle class="${i % 2 ? "w" : "k"}" cx="${x}" cy="${y + 1}" r="1.5"/>`).join(""),
  // plasma: a torus with a helical field line
  torus: () => `<ellipse cx="12" cy="12" rx="10.5" ry="6.2"/><ellipse class="th" cx="12" cy="11.6" rx="4.2" ry="1.7"/>` +
    `<path d="${poly(160, u => { const t = 2 * Math.PI * u, m = Math.sin(6 * t); return [12 + (7.3 + 1.7 * m) * Math.cos(t), 11.9 + (3.9 + 1.0 * m) * Math.sin(t)]; })}Z"/>`,
  // interdisciplinary: a small network
  net: () => { const n = [[4, 6], [12, 3.5], [20, 7], [7.5, 14], [16.5, 13.5], [11.5, 20.5], [21, 19]]; const e = [[0, 1], [1, 2], [0, 3], [1, 4], [2, 4], [3, 4], [3, 5], [4, 5], [4, 6], [5, 6]];
    return `<path class="th" d="${e.map(([a, b]) => `M${n[a][0]} ${n[a][1]}L${n[b][0]} ${n[b][1]}`).join("")}"/>` + n.map(([x, y], i) => `<circle class="${i === 4 ? "k" : "w"}" cx="${x}" cy="${y}" r="${i === 4 ? 2.4 : 1.9}"/>`).join(""); },
};
// place an icon of width `w` centred at (x, y); the stroke stays `sw` user units whatever the size
const ic = (k, x, y, w, cls, sw) => { const s = w / 24; return `<g class="ic ${cls || ""}" transform="translate(${f1(x - 12 * s)} ${f1(y - 12 * s)}) scale(${s.toFixed(4)})" stroke-width="${((sw || 1.6) / s).toFixed(3)}">${ICON[k]()}</g>`; };

const stp = (o, v) => `<stop offset="${o}" style="stop-color:var(${v})"/>`;
const lg = (id, a, b) => `<linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">${stp(0, a)}${stp(1, b)}</linearGradient>`;
const DEFS = p => `<defs>${lg(p + "-top", "--hb-top0", "--hb-top1")}${lg(p + "-cell", "--hb-cell0", "--hb-cell1")}` +
  `${lg(p + "-sl", "--hb-sl0", "--hb-sl1")}${lg(p + "-sr", "--hb-sr0", "--hb-sr1")}` +
  `${lg(p + "-gtop", "--hg-top0", "--hg-top1")}${lg(p + "-gsl", "--hg-sl0", "--hg-sl1")}${lg(p + "-gsr", "--hg-sr0", "--hg-sr1")}` +
  `<radialGradient id="${p}-sh" cx="0.5" cy="0.5" r="0.5"><stop offset="0" style="stop-color:var(--hb-shadow)" stop-opacity="1"/>` +
  `<stop offset="1" style="stop-color:var(--hb-shadow)" stop-opacity="0"/></radialGradient></defs>`;

/* ---------- OpenPhysics-Bench: a stack of capability slabs ---------- */
// isometric slab: top rhombus (half-width a, half-height b), thickness t; `top` = optional replacement for the plain top face
function slab(cx, cy, a, b, t, p, gold, top) {
  const T4 = [[cx, cy - b], [cx + a, cy], [cx, cy + b], [cx - a, cy]];
  const L = [[cx - a, cy], [cx, cy + b], [cx, cy + b + t], [cx - a, cy + t]], R = [[cx, cy + b], [cx + a, cy], [cx + a, cy + t], [cx, cy + b + t]];
  return `<polygon points="${pts(L)}" fill="url(#${p}-${gold ? "gsl" : "sl"})"/><polygon points="${pts(R)}" fill="url(#${p}-${gold ? "gsr" : "sr"})"/>` +
    (top || `<polygon class="${gold ? "sg" : "st"}" points="${pts(T4)}" fill="url(#${p}-${gold ? "gtop" : "top"})"/>`) +
    `<path class="${gold ? "eg" : "eh"}" d="M${f1(cx - a)} ${f1(cy)}L${f1(cx)} ${f1(cy - b)}L${f1(cx + a)} ${f1(cy)}"/>` +
    `<path class="${gold ? "eg2" : "eh2"}" d="M${f1(cx - a)} ${f1(cy)}L${f1(cx)} ${f1(cy + b)}L${f1(cx + a)} ${f1(cy)}"/>`;
}
// label lying on a slab: icon then text, centred on (x, y); widths of the 14px labels measured in Source Sans 3
const CW = { Proof: 33.5, Computation: 80.2, Construction: 79.1, Bounds: 45.5 };
function onSlab(k, lab, x, y, iw, cls, w, icls) {
  const tot = iw + 6 + w, x0 = x - tot / 2;
  return `<g class="cl" data-w="${w}">` + ic(k, x0 + iw / 2, y, iw, icls || "ib", 1.6) + T(f1(x0 + iw + 6), f1(y + 5), lab, cls) + `</g>`;
}
// vertical centre for a label of total width w lying on the visible band of a slab top: the band between the front edge of the
// slab above (yu, at the centre line) and this slab's own front vertex (yf) has constant height, and both edges rise with
// slope K away from the centre, so the label (half-height ~10) is centred in the part of the band that is free at its ends
const bandMid = (yu, yf, w, K) => yu + (yf - yu - K * w / 2) / 2;
function heroBench(el) {
  const p = "hb", W = 400, C = W / 2, K = 0.4;   // K = b / a, the projection of every slab
  // slabs from the top: [half-width a, thickness t, centre y]; the gold apex floats a few units above the 2 x 2 slab
  const G = { a: 140, t: 9, y: 74 }, Wk = { a: 178, t: 12 }, Rs = { a: 184, t: 12 }, Ph = { a: 192, t: 14 };
  Wk.y = G.y + G.a * K + G.t + 5 + Wk.a * K;            // apex front-bottom + gap = back vertex of the 2 x 2 slab
  const wkF = Wk.y + Wk.a * K + Wk.t;                  // front-bottom vertex of the 2 x 2 slab
  Rs.y = wkF + 88 - Rs.a * K;                          // 88 = visible band of the Reasoning top at the centre line
  const rsF = Rs.y + Rs.a * K + Rs.t;
  Ph.y = rsF + 82 - Ph.a * K;                          // 82 = visible band of the Physics top
  let g = DEFS(p);
  // foundation: physics
  g += slab(C, Ph.y, Ph.a, Ph.a * K, Ph.t, p);
  g += onSlab("atom", "Physics", C, bandMid(rsF, Ph.y + Ph.a * K, 100, K), 32, "lb", 62);
  // reasoning
  g += slab(C, Rs.y, Rs.a, Rs.a * K, Rs.t, p);
  g += onSlab("reason", "Reasoning", C, bandMid(wkF, Rs.y + Rs.a * K, 122, K), 30, "lb", 86);
  // one slab tiled 2 x 2: the four kinds of work
  const a = Wk.a, b = a * K, cy = Wk.y, gap = 2.2;
  const cells = [["proof", "Proof", 0, -1], ["comp", "Computation", -1, 0], ["pack", "Construction", 1, 0], ["bound", "Bounds", 0, 1]];
  let top = `<polygon class="st sb" points="${pts([[C, cy - b], [C + a, cy], [C, cy + b], [C - a, cy]])}"/>`;
  cells.forEach(([, , i, j]) => {
    const x = C + i * a / 2, y = cy + j * b / 2, ha = a / 2 - gap * 1.6, hb = b / 2 - gap;
    top += `<polygon class="sc" points="${pts([[x, y - hb], [x + ha, y], [x, y + hb], [x - ha, y]])}" fill="url(#${p}-cell)"/>`;
  });
  g += slab(C, cy, a, b, Wk.t, p, false, top);
  cells.forEach(([k, lab, i, j]) => g += onSlab(k, lab, C + i * a / 2, cy + j * b / 2, 22, "lc", CW[lab]));
  // apex: autonomous research (gold), labelled on its own top face like the layers below
  g += slab(C, G.y, G.a, G.a * K, G.t, p, true);
  g += onSlab("orbit", "Autonomous research", C, G.y, 28, "la", 168, "ig");
  el.innerHTML = `<svg class="hfx" viewBox="0 0 ${W} 500" preserveAspectRatio="xMidYMid meet" aria-hidden="true">${g}</svg>`;
  // re-centre each label on its measured width (the widths passed to onSlab are only the first guess)
  el.querySelectorAll("g.cl").forEach(gr => {
    const tx = gr.querySelector("text"); if (!tx || !tx.getComputedTextLength) return;
    const w = tx.getComputedTextLength(), d = (+gr.dataset.w - w) / 2;
    if (w > 0 && Math.abs(d) > 0.3) gr.setAttribute("transform", `translate(${f1(d)} 0)`);
  });
}

/* ---------- Physics Commons: the fields of physics as a honeycomb ---------- */
// five major categories, one colour each: an accent (icon, border) and a tile tint, both CSS variables per theme
// (--hU-c / --hU-f ...; light theme: pale tint, darker accent; dark theme: the v5 toned-down palette)
const CAT = { U: 1, Q: 1, M: 1, X: 1, L: 1 };   // universe; quantum; matter; mathematical and classical; life and interdisciplinary
// [category, label lines, icon, row, column]; rows alternate 4 and 3 tiles (even rows 4); clusters are contiguous; the two top
// corner cells, cut by the card edge, stay unlabelled
const TILES = [
  ["U", ["Astrophysics"], "galaxy", 0, 1], ["U", ["Cosmology"], "cosmo", 0, 2],
  ["U", ["Nuclear", "physics"], "nucleus", 1, 0], ["U", ["High-energy", "physics"], "feyn", 1, 1], ["U", ["Gravitation"], "well", 1, 2],
  ["Q", ["Atomic &", "molecular"], "levels", 2, 0], ["Q", ["Quantum", "physics"], "psi", 2, 1], ["Q", ["Quantum", "information"], "qubit", 3, 0], ["Q", ["Optics &", "photonics"], "lens", 4, 0],
  ["M", ["Condensed", "matter"], "lattice", 2, 2], ["M", ["Materials", "physics"], "layers", 2, 3], ["M", ["Statistical", "physics"], "bell", 3, 1],
  ["M", ["Soft matter"], "chain", 3, 2], ["M", ["Plasma", "physics"], "torus", 4, 3],
  ["X", ["Mathematical", "physics"], "knot", 4, 1], ["X", ["Nonlinear", "dynamics"], "pend", 5, 0], ["X", ["Fluid", "dynamics"], "vortex", 5, 1],
  ["L", ["Biophysics"], "dna", 4, 2], ["L", ["Interdisciplinary", "physics"], "net", 5, 2],
];
function heroCommons(el) {
  const p = "hc", R = 57.5, hw = R * Math.sqrt(3) / 2, dy = 1.5 * R, Y0 = 33, C = 200;
  const ctr = (r, c) => [r % 2 ? C + (c - 1) * 2 * hw : C + (c - 1.5) * 2 * hw, Y0 + r * dy];
  const hex = (cx, cy, r) => pts(Array.from({ length: 6 }, (_, i) => { const a = Math.PI / 180 * (60 * i - 90); return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; }));
  const lab = TILES.map(t => { const [x, y] = ctr(t[3], t[4]); return { k: t[0], x, y }; });
  const used = new Set(TILES.map(t => t[3] + ":" + t[4]));
  let g = "";
  // the honeycomb runs past the card edges: unlabelled tiles take the colour of the nearest field, fading outward
  for (let r = -1; r <= 6; r++) for (let c = -1; c <= 4; c++) {
    if (used.has(r + ":" + c)) continue;
    const [cx, cy] = ctr(r, c);
    if (cx < -hw || cx > 400 + hw || cy < -R || cy > 500 + R) continue;
    let best = null, bd = 1e9; lab.forEach(o => { const d = Math.hypot(o.x - cx, o.y - cy); if (d < bd) { bd = d; best = o; } });
    g += `<polygon class="hx c${best.k} faint" points="${hex(cx, cy, R - 3)}"/>`;
  }
  TILES.forEach(([k, lines, icon, r, c]) => {
    const [cx, cy] = ctr(r, c);
    g += `<polygon class="hx c${k}" points="${hex(cx, cy, R - 3)}"/>`;
    g += `<g class="ic cat c${k}" transform="translate(${f1(cx - 16)} ${f1(cy - 32)}) scale(1.3333)" stroke-width="${(1.5 / 1.3333).toFixed(3)}">${ICON[icon]()}</g>`;
    const y0 = cy + (lines.length > 1 ? 13 : 19);
    lines.forEach((l, m) => g += T(f1(cx), f1(y0 + m * 14.5), l, l.length > 15 ? "tl tn" : "tl", "middle"));   // tn: the one very long word
  });
  el.innerHTML = `<svg class="hfx" viewBox="0 0 400 500" preserveAspectRatio="xMidYMid slice" aria-hidden="true">${g}</svg>`;
}

window.OPHero = { heroBench, heroCommons };
})();
