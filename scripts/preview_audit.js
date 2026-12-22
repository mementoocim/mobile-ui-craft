// Injected into each sandboxed preview frame by preview_sizes.py. Reports to the parent page.
// Findings are measurements to look at, never a quality score.
(function () {
  "use strict";
  var config = __CONFIG__, errors = window.__mucErrors || [], LIMIT = 6;

  function visible(el) {
    var r = el.getBoundingClientRect(), s = getComputedStyle(el);
    // Covers closed <details> and other content the browser skips but still gives a rectangle.
    if (el.checkVisibility && !el.checkVisibility()) return false;
    if (r.width < 2 || r.height < 2 || s.visibility !== "visible" || s.display === "none") return false;
    for (var n = el; n && n.nodeType === 1; n = n.parentElement) {
      if (+getComputedStyle(n).opacity < 0.05 || n.hasAttribute("inert")) return false;
    }
    return !/^rect\(0px,? 0px,? 0px,? 0px\)$|^rect\(1px/.test(s.clip) && s.clipPath !== "inset(50%)";
  }
  function name(el) {
    var t = (el.getAttribute("aria-label") || el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 32);
    var id = el.id ? "#" + el.id : (typeof el.className === "string" && el.className.trim())
      ? "." + el.className.trim().split(/\s+/)[0] : "";
    return el.tagName.toLowerCase() + id + (t ? " “" + t + "”" : "");
  }
  function textNodes() {
    var out = [], w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), n;
    while ((n = w.nextNode())) {
      var p = n.parentElement;
      if (n.data.trim() && p && !p.closest("script,style,noscript,template,title,option") && visible(p)) out.push(n);
    }
    return out;
  }
  function box(node) {
    var r = document.createRange(); r.selectNodeContents(node); return r.getBoundingClientRect();
  }
  function onScreen(r) {
    var x = r.left + r.width / 2, y = r.top + r.height / 2;
    return x >= 0 && y >= 0 && x < innerWidth && y < innerHeight;
  }
  function rgba(c) {
    var m = /^rgba?\(([^)]+)\)$/.exec(c);
    if (!m) return null;
    var p = m[1].split(/[\s,\/]+/).filter(Boolean).map(parseFloat);
    return p.length < 3 || p.some(isNaN) ? null : [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
  }
  function over(top, under) {
    var a = top[3];
    return [0, 1, 2].map(function (i) { return top[i] * a + under[i] * (1 - a); }).concat(1);
  }
  function luminance(c) {
    var v = c.slice(0, 3).map(function (x) { x /= 255; return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  // Solid color painted behind an element, or null when a picture, gradient or filter makes it unknowable here.
  function backdrop(el, rect) {
    var stack = [], n;
    if (onScreen(rect)) {
      var all = document.elementsFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2), at = all.indexOf(el);
      if (at < 0) return null;
      stack = all.slice(at);
    } else {
      for (n = el; n; n = n.parentElement) stack.push(n);
    }
    var layers = [];
    for (var i = 0; i < stack.length; i++) {
      n = stack[i];
      var s = getComputedStyle(n);
      if (/^(img|video|canvas|picture|image|path|rect|circle|g|use|svg)$/i.test(n.tagName) || s.backgroundImage !== "none") return null;
      var c = rgba(s.backgroundColor);
      if (!c) return null;
      if (c[3] > 0) layers.push(c);
      if (c[3] === 1) break;
    }
    var base = [255, 255, 255, 1];
    while (layers.length) base = over(layers.pop(), base);
    return base;
  }
  function scrollable(el, axis) {
    for (var n = el.parentElement; n; n = n.parentElement) {
      if (/(auto|scroll)/.test(getComputedStyle(n)["overflow" + axis])) return true;
    }
    return false;
  }

  // A name such as "Amoxicilli-n" that wraps inside a word, without a hyphen.
  function brokenWord(node) {
    if (getComputedStyle(node.parentElement).writingMode !== "horizontal-tb") return "";
    var re = /[\p{L}\p{N}]{4,}/gu, m, range = document.createRange();
    while ((m = re.exec(node.data))) {
      if (/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Thai}\p{Script=Lao}\p{Script=Khmer}\p{Script=Myanmar}]/u.test(m[0])) continue;
      range.setStart(node, m.index); range.setEnd(node, m.index + 1);
      var first = range.getBoundingClientRect();
      range.setStart(node, m.index + m[0].length - 1); range.setEnd(node, m.index + m[0].length);
      if (range.getBoundingClientRect().top > first.top + first.height * 0.6) return m[0];
    }
    return "";
  }
  function block(el) {
    while (el.parentElement && /^(inline|contents)$/.test(getComputedStyle(el).display)) el = el.parentElement;
    return el;
  }
  function painted(el) {
    var s = getComputedStyle(el), c = rgba(s.backgroundColor);
    return (c && c[3] > 0.02) || s.backgroundImage !== "none" || (parseFloat(s.borderLeftWidth) > 0 && parseFloat(s.borderRightWidth) > 0);
  }
  // Two strings drawn on top of each other or run together, unless a panel in front hides one.
  function collisions(texts, add) {
    var items = [];
    texts.forEach(function (node) {
      var el = node.parentElement;
      if (el.closest("svg,[aria-hidden=true]")) return;
      var range = document.createRange(); range.selectNodeContents(node);
      Array.prototype.forEach.call(range.getClientRects(), function (r) {
        if (r.width < 2 || !onScreen(r)) return;
        // Skip text that a scroller has clipped away. It has a rectangle but nothing is drawn.
        var drawn = [0.1, 0.5].some(function (f) {
          return document.elementsFromPoint(r.left + r.width * f, r.top + r.height / 2).indexOf(el) >= 0;
        });
        if (drawn) items.push({ el: el, block: block(el), r: r, text: node.data.trim() });
      });
    });
    var done = new Set();
    for (var i = 0; i < items.length; i++) for (var j = i + 1; j < items.length; j++) {
      var a = items[i], b = items[j];
      if (a.block === b.block || a.block.contains(b.block) || b.block.contains(a.block) || a.text.length < 3 || b.text.length < 3) continue;
      var x = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
      var y = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top), h = Math.min(a.r.height, b.r.height);
      if (x < -1.5 || y < h * 0.45) continue;
      var stack = document.elementsFromPoint(Math.max(a.r.left, b.r.left) + x / 2, Math.max(a.r.top, b.r.top) + y / 2);
      var low = -1, k;
      for (k = 0; k < stack.length; k++) if (stack[k] === a.el || stack[k] === b.el) low = k;
      var hidden = false;
      for (k = 0; k < low; k++) {
        var c = rgba(getComputedStyle(stack[k]).backgroundColor);
        if ((c && c[3] > 0.9) && !(stack[k].contains(a.el) && stack[k].contains(b.el))) hidden = true;
      }
      if (hidden || done.has(a.el)) continue;
      done.add(a.el);
      add("collision", a.el, "runs into “" + b.text.slice(0, 24) + "”");
    }
  }

  function audit() {
    var found = [], w = innerWidth;
    function add(kind, el, detail) { found.push({ kind: kind, where: el ? name(el) : "", detail: detail }); }
    errors.forEach(function (e) { add("script-error", null, String(e).slice(0, 160)); });

    var pageWidth = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
    if (pageWidth > w + 1) add("sideways-scroll", null, "page is " + pageWidth + "px wide in a " + w + "px frame");

    var texts = textNodes(), seen = new Set();
    texts.forEach(function (node) {
      var el = node.parentElement, s = getComputedStyle(el), r = box(node), size = parseFloat(s.fontSize);
      var inSvg = !!el.closest("svg");
      if (/\p{Emoji_Presentation}|\p{Extended_Pictographic}\uFE0F/u.test(node.data)) add("emoji", el, "emoji in interface text");
      if (seen.has(el)) return;
      seen.add(el);
      if (size < 11 && !inSvg) add("tiny-text", el, size.toFixed(1) + "px");
      // An ellipsis is reported once, as truncated.
      var shortened = [el, el.parentElement].some(function (x) { return x && getComputedStyle(x).textOverflow === "ellipsis"; });
      if (!inSvg && !shortened && (r.right > w + 1 || r.left < -1) && !scrollable(el, "X") && r.bottom > 0) add("cut-off", el, "text runs past the screen edge");
      if (!inSvg) {
        var word = brokenWord(node);
        if (word) add("broken-word", el, "“" + word + "” wraps inside the word");
        for (var p = el; p && p !== document.body; p = p.parentElement) {
          if (!painted(p)) continue;
          var edge = p.getBoundingClientRect();
          if (edge.width > 8 && (r.right > edge.right + 1 || r.left < edge.left - 1) && !scrollable(el, "X")) add("spills-out", el, "text is wider than " + name(p).split(" “")[0]);
          break;
        }
      }
      for (var n = el, d = 0; n && d < 3 && !inSvg; n = n.parentElement, d++) {
        var c = getComputedStyle(n);
        var cutX = /(hidden|clip)/.test(c.overflowX), cutY = /(hidden|clip)/.test(c.overflowY);
        if (/(auto|scroll)/.test(c.overflowX + c.overflowY) && !cutX) break;
        if (cutX || cutY) {
          var b = n.getBoundingClientRect();
          if ((cutX && r.right > b.right + 1) || (cutY && r.bottom > b.bottom + 3)) {
            add(c.textOverflow === "ellipsis" || c.webkitLineClamp !== "none" ? "truncated" : "cut-off", el, "text is larger than its container");
          }
          break;
        }
      }
      if (inSvg || el.closest("[disabled],[aria-disabled=true]")) return;
      var fg = rgba(s.color), bg = backdrop(el, r);
      if (!fg || !bg) return;
      for (n = el; n; n = n.parentElement) fg[3] *= +getComputedStyle(n).opacity;
      var l = [luminance(over(fg, bg)), luminance(bg)].sort(function (a, b) { return b - a; });
      var ratio = (l[0] + 0.05) / (l[1] + 0.05), need = size >= 24 || (size >= 18.66 && +s.fontWeight >= 700) ? 3 : 4.5;
      if (ratio < need - 0.05) add("low-contrast", el, ratio.toFixed(2) + ":1, needs " + need + ":1");
    });

    collisions(texts, add);

    var controls = Array.prototype.filter.call(document.querySelectorAll(
      "button,a[href],input:not([type=hidden]),select,textarea,summary,[role=button],[role=tab],[role=switch],[role=checkbox],[role=radio],[role=link],[onclick]"),
      function (el) { return visible(el) || (el.labels && el.labels[0] && visible(el.labels[0])); });
    controls.forEach(function (el) {
      var target = (el.labels && el.labels[0]) || el, r = target.getBoundingClientRect();
      if (el !== target) { var o = el.getBoundingClientRect(); if (o.width * o.height > r.width * r.height) r = o; }
      // Probe around the center so padding added with a pseudo-element counts.
      function reaches(dx, dy) {
        var hit = document.elementFromPoint(r.left + r.width / 2 + dx, r.top + r.height / 2 + dy);
        return hit && (target.contains(hit) || el.contains(hit));
      }
      var wide = r.width >= 43.5, tall = r.height >= 43.5;
      if (onScreen(r)) {
        wide = wide || (reaches(-21, 0) && reaches(21, 0));
        tall = tall || (reaches(0, -21) && reaches(0, 21));
      }
      if (!wide || !tall) add("small-target", el, Math.round(r.width) + "×" + Math.round(r.height) + "px");
      var labelled = (el.getAttribute("aria-label") || el.title || el.textContent || el.alt || "").trim() ||
        el.hasAttribute("aria-labelledby") || (el.labels && el.labels.length) || el.querySelector("img[alt]:not([alt='']),svg[aria-label]");
      if (!labelled) add("no-name", el, "control has no accessible name");
    });

    // Scroll everything to the end and see whether a pinned bar hides what is left.
    var moved = [];
    [document.scrollingElement].concat(Array.prototype.slice.call(document.querySelectorAll("body *"))).forEach(function (el) {
      if (el && el.scrollHeight > el.clientHeight + 4 && (el === document.scrollingElement || /(auto|scroll)/.test(getComputedStyle(el).overflowY))) {
        moved.push([el, el.scrollTop]); el.style.scrollBehavior = "auto"; el.scrollTop = el.scrollHeight;
      }
    });
    if (moved.length) {
      texts.slice(-12).forEach(function (node) {
        var el = node.parentElement, r = box(node);
        if (!onScreen(r)) return;
        var hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
        for (var n = hit; n && !n.contains(el); n = n.parentElement) {
          if (/(fixed|sticky|absolute)/.test(getComputedStyle(n).position)) { add("covered", el, "still under " + name(n).slice(0, 40) + " at the end of the scroll"); break; }
        }
      });
      moved.forEach(function (m) { m[0].scrollTop = m[1]; m[0].style.scrollBehavior = ""; });
    }

    var counts = {}, kept = [];
    found.forEach(function (f) {
      counts[f.kind] = (counts[f.kind] || 0) + 1;
      if (counts[f.kind] <= LIMIT) kept.push(f);
    });
    return { counts: counts, findings: kept };
  }

  function enlarge(scale) {
    var sizes = [];
    document.querySelectorAll("body *").forEach(function (el) {
      if (el.closest("svg")) return;
      var s = getComputedStyle(el); sizes.push([el, parseFloat(s.fontSize), parseFloat(s.lineHeight)]);
    });
    sizes.forEach(function (x) {
      x[0].style.setProperty("font-size", x[1] * scale + "px", "important");
      if (x[2]) x[0].style.setProperty("line-height", x[2] * scale + "px", "important");
    });
  }

  // Entrance fades caught halfway look like low contrast. Looping animations keep running.
  function finishMotion() {
    (document.getAnimations ? document.getAnimations() : []).forEach(function (a) { try { a.finish(); } catch (e) { /* infinite */ } });
  }

  function run(taps) {
    if (taps.length) {
      var el;
      try { el = document.querySelector(taps[0]); } catch (e) { errors.push("Bad selector " + taps[0]); }
      if (el) el.click(); else errors.push("Nothing to tap at " + taps[0]);
      return setTimeout(function () { run(taps.slice(1)); }, 450);
    }
    if (config.textScale !== 1) { enlarge(config.textScale); dispatchEvent(new Event("resize")); }
    setTimeout(function () {
      finishMotion();
      // Let layout code that waits for a frame run first. The timer covers a frame that never paints.
      var once = false, go = function () { if (!once) { once = true; send(); } };
      requestAnimationFrame(function () { requestAnimationFrame(function () { setTimeout(go, 60); }); });
      setTimeout(go, 1200);
    }, 700);
    function send() {
      var report;
      try { report = audit(); } catch (e) { report = { counts: { "audit-failed": 1 }, findings: [{ kind: "audit-failed", where: "", detail: String(e) }] }; }
      parent.postMessage({ mobileUiCraft: config.frame, report: report }, "*");
    }
  }
  function start() { setTimeout(function () { run(config.taps); }, 350); }
  if (document.readyState === "complete") start(); else addEventListener("load", start);
})();
