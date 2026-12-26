/* Static pages (tools/ssg): the text is in the HTML; this script only adds the theme switch, copy buttons and KaTeX. */
(function () {
  "use strict";
  var root = document.documentElement, app = document.getElementById("app");
  var b = document.getElementById("theme-tog");
  if (b) {
    var label = function () { b.setAttribute("aria-label", root.getAttribute("data-theme") === "dark" ? "Switch to light theme" : "Switch to dark theme"); };
    label();
    b.addEventListener("click", function () {
      var v = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", v); label();
      try { localStorage.setItem("theme", v); } catch (e) {}
    });
  }
  var copy = function (btn, node, ok) {
    var done = function () { var t = btn.textContent; btn.textContent = "Copied"; setTimeout(function () { btn.textContent = ok || t; }, 1600); };
    var sel = function () { var r = document.createRange(); r.selectNodeContents(node); var w = getSelection(); w.removeAllRanges(); w.addRange(r); btn.textContent = "Selected: press Ctrl+C"; };
    try { navigator.clipboard.writeText(node.textContent).then(done, sel); } catch (e) { sel(); }
  };
  document.querySelectorAll("button.ap-copy").forEach(function (x) { x.onclick = function () { copy(x, x.parentElement.querySelector(".ap-line"), "Copy for your agent"); }; });
  document.querySelectorAll("button[data-share]").forEach(function (x) { x.onclick = function () {
    var c = document.querySelector('link[rel="canonical"]'), u = c ? c.href : location.href.split("#")[0], t = x.textContent;
    var ok = function () { x.textContent = "Link copied"; setTimeout(function () { x.textContent = t; }, 1600); };
    try { navigator.clipboard.writeText(u).then(ok, function () { prompt("Copy this link", u); }); } catch (e) { prompt("Copy this link", u); }
  }; });
  document.querySelectorAll("button[data-copy-pre]").forEach(function (x) { x.onclick = function () { copy(x, document.getElementById(x.dataset.copyPre), "Copy BibTeX"); }; });
  var typeset = function () {
    if (!window.renderMathInElement || !app) return;
    try { renderMathInElement(app, { delimiters: [{ left: "$$", right: "$$", display: true }, { left: "\\(", right: "\\)", display: false }, { left: "$", right: "$", display: false }],
      ignoredTags: ["script", "noscript", "style", "textarea", "pre", "code", "option", "svg"], ignoredClasses: ["nomath", "num", "bcost", "bval"], macros: { "\\slashed": "\\mathord{\\mathrlap{\\mkern2mu/}{#1}}", "\\fint": "\\mathop{\\mathrlap{\\mkern3.5mu{-}}\\int}\\nolimits" }, throwOnError: false }); } catch (e) {}
  };
  if (document.readyState === "complete") typeset(); else window.addEventListener("load", typeset);
  /* Problem pages: say if a solution is already in review (live state, refreshed every ten minutes; nothing is shown if it cannot be read). */
  var pm = /\/commons\/p\/PC-0*(\d+)\/(?:index\.html)?$/.exec(location.pathname), kv = document.querySelector(".dkv");
  if (pm && kv && window.fetch) fetch("https://raw.githubusercontent.com/OpenRSI-Foundation/physics-commons/status/problem_status.json").then(function (r) { return r.json(); }).then(function (d) {
    var r = d.rows.filter(function (x) { return x[0] === "PC-" + pm[1]; })[0];
    if (!r || !(r[4] || r[5])) return;
    var p = document.createElement("p"), n = r[4] || r[5];
    p.className = "live-note"; p.style.cssText = "margin:0;padding:10px 14px;border-left:3px solid var(--accent);background:var(--accent-tint)";
    p.appendChild(document.createTextNode(n + (n === 1 ? " submitted solution" : " submitted solutions") + (r[4] ? " in review" : " with changes requested") + " for this problem: "));
    r[7].slice(-4).reverse().forEach(function (k) { var a = document.createElement("a"); a.href = d.issue_url + k; a.textContent = "#" + k; p.appendChild(a); p.appendChild(document.createTextNode(" ")); });
    p.appendChild(document.createTextNode(r[7].length > 4 ? "and more. Look at them before you start. " : "Look before you start. "));
    var t = document.createElement("a"); t.href = "../../../problem-status/"; t.textContent = "Status of all problems"; p.appendChild(t);
    kv.parentNode.insertBefore(p, kv.nextSibling);
  }).catch(function () {});
})();
