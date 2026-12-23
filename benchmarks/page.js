// Runs inside a preview frame, put there by bench.py. Says how tall the page is when nothing is cut off, and how wide
// a few letters of its main typeface are, because a page can give its font any name.
(function () {
  "use strict";
  var config = __CONFIG__, LETTERS = "0123456789aeinorst";
  function family() {
    var uses = {}, walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), node;
    while ((node = walker.nextNode())) {
      if (node.parentElement.closest("script,style,template")) continue;
      var name = getComputedStyle(node.parentElement).fontFamily;
      uses[name] = (uses[name] || 0) + node.data.trim().length;
    }
    return Object.keys(uses).sort(function (a, b) { return uses[b] - uses[a]; })[0] || "serif";
  }
  function send() {
    var font = "400 1000px " + family(), pen = document.createElement("canvas").getContext("2d");
    function report() {
      var widths = {};
      pen.font = font;
      LETTERS.split("").forEach(function (letter) { widths[letter] = Math.round(pen.measureText(letter).width); });
      parent.postMessage({ mobileUiCraft: config.frame, report: { height: document.documentElement.scrollHeight, letters: widths } }, "*");
    }
    document.fonts.load(font, LETTERS).then(report, report);
  }
  function start() { setTimeout(function () { document.fonts.ready.then(send, send); }, 500); }
  if (document.readyState === "complete") start(); else addEventListener("load", start);
})();
