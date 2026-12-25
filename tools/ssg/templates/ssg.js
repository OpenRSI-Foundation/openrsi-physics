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
})();
