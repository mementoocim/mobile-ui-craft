// Runs inside a preview frame, put there by bench.py. Says how tall the page is when nothing is cut off.
(function () {
  "use strict";
  var config = __CONFIG__;
  function send() { parent.postMessage({ mobileUiCraft: config.frame, report: { height: document.documentElement.scrollHeight } }, "*"); }
  function start() { setTimeout(function () { document.fonts.ready.then(send, send); }, 500); }
  if (document.readyState === "complete") start(); else addEventListener("load", start);
})();
