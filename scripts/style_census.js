// Runs inside each preview frame, put there by style_census.py. Counts what is on the screen and reports to the parent page.
(function () {
  "use strict";
  var config = __CONFIG__, errors = window.__mucErrors || [], STEP = 12;

  function visible(el) {
    if (el.checkVisibility && !el.checkVisibility()) return false;
    var r = el.getBoundingClientRect(), s = getComputedStyle(el);
    if (r.width < 2 || r.height < 2 || s.visibility !== "visible") return false;
    for (var n = el; n && n.nodeType === 1; n = n.parentElement) if (+getComputedStyle(n).opacity < 0.05) return false;
    return !/^rect\(0px,? 0px,? 0px,? 0px\)$|^rect\(1px/.test(s.clip) && s.clipPath !== "inset(50%)";
  }
  function name(el) {
    var first = typeof el.className === "string" && el.className.trim() ? "." + el.className.trim().split(/\s+/)[0] : "";
    var text = (el.getAttribute("aria-label") || el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 24);
    return el.tagName.toLowerCase() + (el.id ? "#" + el.id : first) + (text ? " “" + text + "”" : "");
  }
  // A canvas turns every color notation, including oklch(), into red, green, blue and alpha.
  var pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  pen.canvas.width = pen.canvas.height = 1;
  function rgba(color) {
    pen.clearRect(0, 0, 1, 1); pen.fillStyle = color; pen.fillRect(0, 0, 1, 1);
    var d = pen.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], d[3] / 255];
  }
  function over(top, under) {
    return [0, 1, 2].map(function (i) { return top[i] * top[3] + under[i] * (1 - top[3]); }).concat(1);
  }
  function hex(c) {
    return "#" + c.slice(0, 3).map(function (x) { return ("0" + Math.round(x).toString(16)).slice(-2); }).join("");
  }
  // The solid color made by these elements, front one first, or null when a picture or gradient is in the way.
  function solid(stack) {
    var layers = [], base = [255, 255, 255, 1];
    for (var i = 0; i < stack.length; i++) {
      var s = getComputedStyle(stack[i]);
      if (/^(img|video|canvas|picture)$/i.test(stack[i].tagName) || s.backgroundImage !== "none") return null;
      var c = rgba(s.backgroundColor);
      if (c[3] > 0) layers.push(c);
      if (c[3] === 1) break;
    }
    while (layers.length) base = over(layers.pop(), base);
    return base;
  }
  function parents(el) {
    var out = [];
    for (; el; el = el.parentElement) out.push(el);
    return out;
  }

  function census() {
    var out = { sizes: {}, weights: {}, families: {}, ink: {}, surfaces: {}, corners: {}, shadows: {}, spacing: {}, areas: {}, letters: 0 };
    function count(kind, value, el, amount) {
      var row = out[kind][value] = out[kind][value] || { count: 0, uses: 0, where: name(el) };
      row.count += amount || 1;      // letters for text, elements for the rest
      row.uses += 1;
    }
    var walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), node;
    while ((node = walker.nextNode())) {
      var el = node.parentElement, letters = node.data.replace(/\s+/g, "").length;
      if (!letters || el.closest("script,style,noscript,template,title,option,svg") || !visible(el)) continue;
      var s = getComputedStyle(el), behind = solid(parents(el)), ink = rgba(s.color);
      out.letters += letters;
      count("sizes", Math.round(parseFloat(s.fontSize) * 100) / 100, el, letters);
      count("weights", s.fontWeight, el, letters);
      count("families", s.fontFamily.split(",")[0].replace(/["']/g, "").trim(), el, letters);
      count("ink", hex(behind ? over(ink, behind) : ink), el, letters);
    }
    document.querySelectorAll("body, body *").forEach(function (el) {
      if (el.closest("svg,script,style,template") || !visible(el)) return;
      var s = getComputedStyle(el), r = el.getBoundingClientRect();
      var own = rgba(s.backgroundColor), lined = ["Top", "Right", "Bottom", "Left"].some(function (side) {
        return parseFloat(s["border" + side + "Width"]) > 0 && rgba(s["border" + side + "Color"])[3] > 0;
      });
      var painted = own[3] > 0 || lined || s.backgroundImage !== "none" || /^(img|video|canvas)$/i.test(el.tagName);
      if (own[3] > 0) { var c = solid(parents(el)); if (c) count("surfaces", hex(c), el); }
      if (painted) {
        var corners = ["TopLeft", "TopRight", "BottomRight", "BottomLeft"].map(function (k) {
          var v = parseFloat(s["border" + k + "Radius"]) || 0;
          if (/%/.test(s["border" + k + "Radius"])) v = v / 100 * Math.min(r.width, r.height);
          return v >= Math.min(r.width, r.height) / 2 - 0.5 && v > 0 ? "full" : v + "px";
        });
        corners.filter(function (v, i, all) { return v !== "0px" && all.indexOf(v) === i; }).forEach(function (v) { count("corners", v, el); });
      }
      if (s.boxShadow !== "none") count("shadows", s.boxShadow, el);
      ["paddingTop", "paddingRight", "paddingBottom", "paddingLeft", "marginTop", "marginRight", "marginBottom", "marginLeft", "rowGap", "columnGap"].forEach(function (k) {
        var v = Math.round(parseFloat(s[k]) * 100) / 100;
        if (v > 0 && !(/^margin/.test(k) && el.parentElement && v > innerWidth / 4)) count("spacing", v, el);
      });
    });
    var points = 0;
    for (var y = STEP / 2; y < innerHeight; y += STEP) for (var x = STEP / 2; x < innerWidth; x += STEP) {
      var color = solid(document.elementsFromPoint(x, y).filter(function (el) { return !el.closest("svg"); }));
      var label = color ? hex(color) : "picture or gradient";
      out.areas[label] = (out.areas[label] || 0) + 1; points++;
    }
    Object.keys(out.areas).forEach(function (k) { out.areas[k] = Math.round(out.areas[k] / points * 1000) / 10; });
    return out;
  }

  function send() {
    var report;
    (document.getAnimations ? document.getAnimations() : []).forEach(function (a) { try { a.finish(); } catch (e) { /* endless */ } });
    try { report = census(); } catch (e) { report = { letters: 0, error: String(e) }; }
    var real = errors.filter(function (one) { return !/^ResizeObserver loop/.test(one); });      // a notice about a page that fits its own text
    if (real.length) report.error = String(real[0]).slice(0, 160);
    parent.postMessage({ mobileUiCraft: config.frame, report: report }, "*");
  }
  function start() { setTimeout(function () { document.fonts.ready.then(send, send); }, 600); }
  if (document.readyState === "complete") start(); else addEventListener("load", start);
})();
