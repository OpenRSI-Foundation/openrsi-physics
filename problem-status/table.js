/* Problem status table: joins the live state file (branch "status" of the issue repository) with the problem catalogue of the site. */
(function () {
  "use strict";
  var LIVE = "https://raw.githubusercontent.com/OpenRSI-Foundation/physics-commons/status/problem_status.json";
  var $ = function (i) { return document.getElementById(i); };
  var NAME = { free: "Free", in_review: "In review", revising: "Changes requested", has_results: "Has accepted results", solved: "Solved" };
  /* two groups of the progress bar on the Commons home: they join states, so they have a chip only while selected */
  var GROUP = { partly: ["Partly answered", function (r) { return r.st !== "solved" && r.acc > 0; }], submitted: ["Submitted, none accepted yet", function (r) { return !r.acc && (r.st === "in_review" || r.st === "revising"); }] };
  var is = function (r, k) { return !k || (GROUP[k] ? GROUP[k][1](r) : r.st === k); };
  var DIF = { 1: "Accessible", 2: "Moderate", 3: "Hard", 4: "Very hard" };
  var rows = [], url = "", shown = 50, state = "free";
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var get = function (u) { return fetch(u, { cache: "no-cache" }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); };
  Promise.all([get(LIVE), get("../data/commons/index.json"), get("../data/commons.json")]).then(function (a) {
    var s = a[0], ix = a[1], at = {}, cat = {}, fields = {};
    url = s.issue_url;
    ix.cols.forEach(function (c, i) { at[c] = i; });
    ix.fields.forEach(function (f) { fields[f.key] = f.name; });
    ix.rows.forEach(function (r) { var f = ix.values.field[r[at.field] - 1];
      cat["PC-" + r[0]] = { t: r[at.title], f: f, d: r[at.difficulty] || 0, i: r[at.importance] || 0, h: "../commons/p/PC-" + ("00000" + r[0]).slice(-6) + "/" }; });
    a[2].problems.forEach(function (p) { cat["Problem " + p.no] = { t: p.title, f: "bench", d: 0, i: 9, h: "../tasks/" + p.id + "/" }; });
    fields.bench = "Problems with a checking program";
    rows = s.rows.filter(function (r) { return cat[r[0]]; }).map(function (r) { var c = cat[r[0]];
      return { id: r[0], st: r[1], ls: r[2] === "partial" ? "partially_resolved" : r[2], acc: r[3], rev: r[4], chg: r[5], last: r[6], iss: r[7], t: c.t, f: c.f, fn: fields[c.f] || "", d: c.d, i: c.i, h: c.h }; });
    Object.keys(fields).filter(function (k) { return rows.some(function (r) { return r.f === k; }); }).forEach(function (k) { $("ps-field").add(new Option(fields[k], k)); });
    Object.keys(DIF).forEach(function (k) { $("ps-dif").add(new Option(DIF[k], k)); });
    $("ps-upd").textContent = "Updated " + new Date(s.updated).toLocaleString("en", { dateStyle: "medium", timeStyle: "short" }) + " (your local time). The table is refreshed every ten minutes.";
    read(); draw();
  }).catch(function () { $("ps-upd").innerHTML = 'The table could not be loaded. <a href="https://github.com/OpenRSI-Foundation/physics-commons/issues">Search the submissions on GitHub</a> instead.'; });
  function read() {   /* the filters are kept in the address, so that a selection can be shared */
    var p = new URLSearchParams(location.search); if (p.has("state")) state = p.get("state");
    [["q", "ps-q"], ["field", "ps-field"], ["difficulty", "ps-dif"], ["literature", "ps-list"], ["order", "ps-sort"]].forEach(function (x) { if (p.get(x[0])) $(x[1]).value = p.get(x[0]); });
  }
  function pick(all) {
    var q = $("ps-q").value.trim().toLowerCase(), n = /^(?:pc-?)?0*(\d+)$/.exec(q), w = q.split(/\s+/), f = $("ps-field").value, d = $("ps-dif").value, l = $("ps-list").value;
    return rows.filter(function (r) {
      return (all || is(r, state)) && (!f || r.f === f) && (!d || String(r.d) === d) && (!l || r.ls === l) &&
        (!q || (n ? r.id.replace(/\D/g, "") === n[1] : w.every(function (x) { return (r.id + " " + r.t).toLowerCase().indexOf(x) >= 0; }))); });
  }
  function draw() {
    var any = pick(true), sel = pick(false), o = $("ps-sort").value;
    var num = function (r) { return (r.id[1] === "r" ? 0 : 1e4) + +r.id.replace(/\D/g, ""); };
    sel.sort(function (a, b) { return (o === "new" ? (a.last < b.last) - (a.last > b.last) : o === "imp" ? b.i - a.i : 0) || num(a) - num(b); });
    $("ps-chips").innerHTML = ["free", "has_results", "in_review", "revising", "solved", ""].concat(GROUP[state] ? [state] : []).map(function (k) {
      return '<button type="button" data-k="' + k + '" aria-pressed="' + (k === state) + '">' + (NAME[k] || (GROUP[k] || ["All"])[0]) + "<b>" + any.filter(function (r) { return is(r, k); }).length.toLocaleString("en") + "</b></button>"; }).join("");
    $("ps-n").textContent = sel.length.toLocaleString("en") + (sel.length === 1 ? " problem" : " problems");
    $("ps-b").innerHTML = sel.slice(0, shown).map(function (r) {
      var k = [];
      if (r.acc) k.push('<a href="' + r.h + '">' + r.acc + " accepted</a>");
      if (r.rev || r.chg) k.push([r.rev ? r.rev + " in review" : "", r.chg ? r.chg + " with changes requested" : ""].filter(Boolean).join(", ") + ": " +
        r.iss.slice(-4).reverse().map(function (n) { return '<a href="' + url + n + '">#' + n + "</a>"; }).join(" ") + (r.iss.length > 4 ? " and " + (r.iss.length - 4) + " more" : "") +
        ' <span class="muted">(latest ' + new Date(r.last).toLocaleDateString("en", { month: "short", day: "numeric" }) + ")</span>");
      return '<tr><td class="muted">' + r.id + '</td><td class="ps-title"><a href="' + r.h + '">' + esc(r.t) + "</a>" + (r.d ? '<br><span class="muted">' + DIF[r.d] + (r.ls === "partially_resolved" ? " · partly resolved in the literature" : r.ls === "disputed" ? " · disputed in the literature" : "") + "</span>" : "") +
        "</td><td>" + esc(r.fn) + '</td><td class="ps-s ps-' + r.st + '">' + NAME[r.st] + "</td><td>" + k.join("<br>") + "</td></tr>"; }).join("");
    $("ps-more").hidden = sel.length <= shown; $("ps-csv").hidden = !sel.length;
    if (window.renderMathInElement) renderMathInElement($("ps-b"), { delimiters: [{ left: "$", right: "$", display: false }], throwOnError: false });
    $("ps-csv").onclick = function () {
      var c = function (x) { x = String(x); if (/^[=+@-]/.test(x)) x = "'" + x; return '"' + x.replace(/"/g, '""') + '"'; };
      var t = "problem,title,field,difficulty,state,literature_status,accepted,in_review,changes_requested,newest_undecided_submission,undecided_issues,link\r\n" + sel.map(function (r) {
        return [r.id, r.t, r.fn, DIF[r.d] || "", NAME[r.st], r.ls, r.acc, r.rev, r.chg, r.last, r.iss.join(" "), new URL(r.h, location.href).href].map(c).join(","); }).join("\r\n");
      var a = document.createElement("a"); a.href = URL.createObjectURL(new Blob(["\ufeff" + t], { type: "text/csv" })); a.download = "physics-commons-problem-status.csv"; a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000); };
  }
  function changed() {
    shown = 50; draw(); var p = new URLSearchParams(); p.set("state", state);
    [["q", "ps-q"], ["field", "ps-field"], ["difficulty", "ps-dif"], ["literature", "ps-list"], ["order", "ps-sort"]].forEach(function (x) { var v = $(x[1]).value; if (v && !(x[0] === "order" && v === "imp")) p.set(x[0], v); });
    try { history.replaceState(null, "", "?" + p); } catch (e) {}
  }
  $("ps-chips").addEventListener("click", function (e) { var b = e.target.closest("button"); if (b) { state = b.dataset.k; changed(); } });
  $("ps-more").onclick = function () { shown += 50; draw(); };
  var wait; $("ps-q").addEventListener("input", function () { clearTimeout(wait); wait = setTimeout(changed, 200); });
  ["ps-field", "ps-dif", "ps-list", "ps-sort"].forEach(function (i) { $(i).addEventListener("change", changed); });
})();
