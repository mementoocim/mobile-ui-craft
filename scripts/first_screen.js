// Runs inside each preview frame, put there by first_screen.py. Lists what can be seen without scrolling.
(function () {
  "use strict";
  var config = __CONFIG__, errors = window.__mucErrors || [];
  var CONTROLS = "a[href],button,input:not([type=hidden]),select,textarea,summary,label,[onclick]," +
    ["button", "link", "tab", "checkbox", "radio", "switch", "slider", "option", "menuitem"].map(function (r) { return "[role=" + r + "]"; }).join();
  var ARROW = /[\u2190-\u21ff\u2039\u203a\u00ab\u00bb\u25b2-\u25c5\u276e\u276f]/;

  function tidy(text) { return (text || "").replace(/\s+/g, " ").trim(); }
  function drawn(el) {
    if (el.checkVisibility && !el.checkVisibility()) return false;
    var r = el.getBoundingClientRect(), s = getComputedStyle(el);
    if (r.width < 2 || r.height < 2 || s.visibility !== "visible" || s.clipPath === "inset(50%)" || /^rect\([01]px/.test(s.clip)) return false;
    for (var n = el; n && n.nodeType === 1; n = n.parentElement) if (+getComputedStyle(n).opacity < 0.05) return false;
    return true;
  }
  // A canvas turns every color notation, including oklch(), into red, green, blue and alpha.
  var pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  pen.canvas.width = pen.canvas.height = 1;
  function rgba(color) {
    pen.clearRect(0, 0, 1, 1); pen.fillStyle = color; pen.fillRect(0, 0, 1, 1);
    var d = pen.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], d[3] / 255];
  }
  function mix(top, under) { return [0, 1, 2].map(function (i) { return top[i] * top[3] + under[i] * (1 - top[3]); }); }
  // The solid color behind an element, or null when a picture or gradient makes it unknown.
  function behind(el) {
    var layers = [], color = [255, 255, 255];
    for (; el; el = el.parentElement) {
      var s = getComputedStyle(el), c = rgba(s.backgroundColor);
      if (s.backgroundImage !== "none") return null;
      if (c[3] > 0) layers.push(c);
      if (c[3] === 1) break;
    }
    while (layers.length) color = mix(layers.pop(), color);
    return color;
  }
  function light(c) {
    var v = c.map(function (x) { x /= 255; return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2] + 0.05;
  }

  function hides(el) {
    return /^(img|video|canvas|iframe)$/i.test(el.tagName) || rgba(getComputedStyle(el).backgroundColor)[3] > 0.6;
  }
  // True when nothing solid lies over this point of the element, and no edge cuts it off.
  function seen(el, x, y) {
    if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return false;
    var stack = document.elementsFromPoint(x, y);
    for (var i = 0; i < stack.length; i++) {
      if (el.contains(stack[i])) return true;
      if (!stack[i].contains(el) && hides(stack[i])) return false;
    }
    return false;
  }
  function share(el, r, across, down) {
    var hits = 0;
    for (var i = 0; i < across; i++) for (var j = 0; j < down; j++) {
      if (seen(el, r.left + r.width * (i + 0.5) / across, r.top + r.height * (j + 0.5) / down)) hits++;
    }
    return hits / (across * down);
  }

  // True when an edge or a bar runs through the letters: their tops show and their feet do not, or the other way round.
  function sliced(el, line) {
    for (var n = el; n && n.nodeType === 1; n = n.parentElement) {
      var s = getComputedStyle(n);
      if ((s.maskImage || s.webkitMaskImage || "none") !== "none") return false;      // it fades out instead
    }
    function shows(part) {
      return [0.2, 0.5, 0.8].filter(function (x) { return seen(el, line.left + line.width * x, line.top + line.height * part); }).length > 1;
    }
    return shows(0.25) !== shows(0.78);
  }

  function control(el) {
    if (el.tagName === "LABEL" && !(el.control && !drawn(el.control))) return false;      // the label of a hidden switch is the switch
    return drawn(el) && !(el.parentElement && el.parentElement.closest(CONTROLS.replace(",label", "")));
  }
  function called(el) {
    var by = (el.getAttribute("aria-labelledby") || "").split(/\s+/).map(function (id) { return id && document.getElementById(id); }).filter(Boolean);
    return tidy(by.map(function (n) { return n.textContent; }).join(" ") || el.getAttribute("aria-label") || words(el) ||
      (el.labels && el.labels[0] && el.labels[0].textContent) || el.placeholder || el.title || (el.querySelector("[alt]") || { alt: "" }).alt) || el.tagName.toLowerCase();
  }
  function words(el) {
    var out = [], walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), n;
    while ((n = walk.nextNode())) if (!n.parentElement.closest("script,style,title")) out.push(n.data);
    return tidy(out.join(" "));
  }

  // True when a screen reader skips this text or reads the label of the control or picture around it.
  function silent(el) {
    for (; el; el = el.parentElement) {
      if (el.getAttribute("aria-hidden") === "true") return true;
      if ((tidy(el.getAttribute("aria-label")) || el.hasAttribute("aria-labelledby")) &&
        el.matches(CONTROLS.replace(",label,[onclick]", "") + ",[role=img]")) return true;
    }
    return false;
  }
  // True when two pieces of text stand in boxes of their own, where a screen reader stops between them.
  function apart(from, to) {
    var both = document.createRange(), top;
    both.setStartBefore(from); both.setEndAfter(to); top = both.commonAncestorContainer;
    return [from, to].some(function (n) {
      for (n = n.parentElement; n && n !== top; n = n.parentElement) if (!/^(inline|contents)$/.test(getComputedStyle(n).display)) return true;
      return false;
    });
  }

  // Something besides words that says "this can be tapped".
  function marked(el) {
    var group = [el].concat(Array.prototype.slice.call(el.querySelectorAll("*"))), up = el.parentElement;
    while (up && up !== document.body && words(up) === words(el)) { group.push(up); up = up.parentElement; }
    return ARROW.test(words(el)) || group.some(function (one) {
      if (/^(svg|img|canvas|video|picture)$/i.test(one.tagName)) return drawn(one);
      return [null, "::before", "::after"].some(function (part) {
        var s = getComputedStyle(one, part);
        if (part && /^(none|normal)$/.test(s.content)) return false;
        if (part && /[^"'\s]/.test(s.content)) return true;
        var edge = ["Top", "Right", "Bottom", "Left"].some(function (side) {
          return parseFloat(s["border" + side + "Width"]) > 0 && s["border" + side + "Style"] !== "none" && rgba(s["border" + side + "Color"])[3] > 0.05;
        });
        if (edge || s.boxShadow !== "none" || s.backgroundImage !== "none" || /underline/.test(s.textDecorationLine)) return true;
        var own = rgba(s.backgroundColor), under = own[3] > 0.02 && behind(part ? one : one.parentElement);
        if (own[3] <= 0.02) return false;
        if (!under) return true;
        var a = light(mix(own, under)), b = light(under);
        return Math.max(a, b) / Math.min(a, b) > 1.05;
      });
    });
  }

  // The share of the height, in percent, that stays in place while the rest scrolls. Null when nothing scrolls.
  function pinned() {
    var root = document.scrollingElement, still = 0, at = [];
    function flow(el) { return getComputedStyle(el).overflowY; }
    var areas = [root].concat(Array.prototype.slice.call(document.querySelectorAll("body *"))).filter(function (el) {
      return (el === root ? !/hidden|clip/.test(flow(root) + flow(document.body)) : /auto|scroll/.test(flow(el))) &&
        el.clientWidth > innerWidth / 2 && el.scrollHeight - el.clientHeight > 8;
    });
    // Two positions, 24 px apart and deep enough for a header that sticks later.
    function to(back) {
      return areas.map(function (el) {
        el.scrollTo({ top: Math.max(0, Math.min(184, el.scrollHeight - el.clientHeight) - back), behavior: "instant" });
        return el.scrollTop;
      });
    }
    var were = areas.map(function (el) { return el.scrollTop; }), first = to(24);
    for (var y = 2; y < innerHeight; y += 4) [0.12, 0.5, 0.88].forEach(function (x) {
      var el = document.elementFromPoint(innerWidth * x, y);
      if (el) at.push([el, el.getBoundingClientRect().top]);
    });
    var moved = to(0).some(function (top, i) { return top !== first[i]; });
    at.forEach(function (one) { if (areas.indexOf(one[0]) < 0 && Math.abs(one[0].getBoundingClientRect().top - one[1]) < 2) still++; });
    areas.forEach(function (el, i) { el.scrollTo({ top: were[i], behavior: "instant" }); });
    return moved ? Math.round(100 * still / at.length) : null;
  }

  function look() {
    var free = document.createElement("style");
    free.textContent = "*{pointer-events:auto!important}";       // or words that let a tap through would seem hidden
    document.head.appendChild(free);
    var controls = Array.prototype.filter.call(document.querySelectorAll(CONTROLS), control);
    var out = { controls: [], texts: [], plain: [], cut: [], apart: [], page: [], letters: 0 }, owner = null, before = null;
    controls.forEach(function (el) {
      var part = share(el, el.getBoundingClientRect(), 5, 9), text = words(el);
      out.controls.push([called(el), Math.round(part * 100)]);
      if (part >= 0.5 && text && !el.disabled && el.getAttribute("aria-disabled") !== "true" && !marked(el)) out.plain.push(text);
    });
    var walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), node, last = null;
    while ((node = walk.nextNode())) {
      var el = node.parentElement;
      if (!tidy(node.data) || el.closest("script,style,noscript,template,title,option")) continue;
      while (getComputedStyle(el).display === "contents") el = el.parentElement;
      if (!drawn(el)) continue;
      out.letters += tidy(node.data).length;
      var range = document.createRange(); range.selectNodeContents(node);
      var lines = Array.prototype.filter.call(range.getClientRects(), function (r) { return r.width > 1; });
      if (!lines.length) continue;
      if (lines.some(function (r) { return sliced(el, r); })) out.cut.push(tidy(node.data));
      // The cents of an amount: they follow a digit on the same line.
      if (before && /^[.,]\d/.test(tidy(node.data)) && /\d$/.test(before.word) && Math.abs(lines[0].bottom - before.end.bottom) < lines[0].height &&
        Math.abs(lines[0].left - before.end.right) < lines[0].height * 1.5 && apart(before.node, node) && !silent(el)) out.apart.push(before.word + " | " + tidy(node.data));
      before = { node: node, word: tidy(node.data).split(" ").pop(), end: lines[lines.length - 1] };
      var tap = controls.filter(function (c) { return c.contains(el); })[0], block = tap || el;
      while (!tap && block !== document.body && /^(inline|contents)$/.test(getComputedStyle(block).display)) block = block.parentElement;
      if (owner !== block) out.page.push([]);      // every part of the page with its words, in view or not
      owner = block; out.page[out.page.length - 1].push(tidy(node.data));
      if (tap) continue;
      var good = lines.filter(function (r) { return share(el, { left: r.left, top: r.top + r.height * 0.1, width: r.width, height: r.height * 0.8 }, 3, 2) > 0.6; }).length;
      if (!last || last.block !== block) out.texts.push(last = { block: block, words: [], good: 0, all: 0 });
      last.words.push(node.data); last.good += good; last.all += lines.length;
    }
    out.texts = out.texts.filter(function (t) { return t.good * 2 >= t.all; }).map(function (t) { return tidy(t.words.join(" ")); });
    out.pinned = pinned();
    return out;
  }

  function enlarge(scale) {
    var sizes = Array.prototype.filter.call(document.querySelectorAll("body, body *"), function (el) { return !el.closest("svg"); }).map(function (el) {
      var s = getComputedStyle(el);
      return [el, parseFloat(s.fontSize), parseFloat(s.lineHeight)];
    });
    sizes.forEach(function (one) {
      one[0].style.setProperty("font-size", one[1] * scale + "px", "important");
      if (one[2]) one[0].style.setProperty("line-height", one[2] * scale + "px", "important");
    });
    dispatchEvent(new Event("resize"));
  }
  function send() {
    var report;
    (document.getAnimations ? document.getAnimations() : []).forEach(function (a) { try { a.finish(); } catch (e) { /* endless */ } });
    try { report = look(); } catch (e) { report = { controls: [], texts: [], plain: [], cut: [], apart: [], page: [], pinned: null, letters: 0, error: String(e) }; }
    if (errors.length) report.error = String(errors[0]).slice(0, 160);
    parent.postMessage({ mobileUiCraft: config.frame, report: report }, "*");
  }
  function start() {
    setTimeout(function () {
      if (config.textScale !== 1) enlarge(config.textScale);
      setTimeout(function () { document.fonts.ready.then(send, send); }, 500);
    }, 400);
  }
  if (document.readyState === "complete") start(); else addEventListener("load", start);
})();
