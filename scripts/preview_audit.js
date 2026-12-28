// Runs inside each frame of a preview or an app, behind sight.js. Reports to the parent page.
// Findings are measurements to look at, never a quality score.
(function () {
  "use strict";
  var config = __CONFIG__, errors = window.__mucErrors || [], LIMIT = config.most || 6;

  var sight = window.__muc || {}, rgba = sight.rgba, seen = sight.seen, ink = sight.ink;      // not there when the page is only shown

  function visible(el) { return sight.drawn(el) && !el.closest("[inert]"); }
  var NO_GAPS = /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Thai}\p{Script=Lao}\p{Script=Khmer}\p{Script=Myanmar}]/u;
  // A screen reader reads a part with one of these roles as one piece, without what is in it.
  var PIECE = "button," + "button checkbox img image math menuitemcheckbox menuitemradio meter option progressbar radio scrollbar separator slider switch tab"
    .split(" ").map(function (role) { return "[role=" + role + "]"; }).join();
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
  function lines(node) {
    var r = document.createRange(); r.selectNodeContents(node);
    return Array.prototype.filter.call(r.getClientRects(), function (one) { return one.width > 1; });
  }
  function over(top, under) {
    var a = top[3];
    return [0, 1, 2].map(function (i) { return top[i] * a + under[i] * (1 - a); }).concat(1);
  }
  function luminance(c) {
    var v = c.slice(0, 3).map(function (x) { x /= 255; return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  // Solid color painted behind these words, or null when a picture, gradient or filter makes it unknowable here.
  // What lies behind them can only be asked where they are on the screen, so words from below come up for a moment.
  function backdrop(el, node) {
    var stack = [], n, rect = lines(node)[0];
    if (rect && !onScreen(rect)) { el.scrollIntoView({ block: "center", inline: "center", behavior: "instant" }); rect = lines(node)[0]; }
    if (!rect) return null;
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
      if (NO_GAPS.test(m[0])) continue;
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
    return c[3] > 0.02 || s.backgroundImage !== "none" || (parseFloat(s.borderLeftWidth) > 0 && parseFloat(s.borderRightWidth) > 0);
  }
  // Two strings drawn on top of each other or run together, unless a panel in front hides one. A word that a screen
  // reader skips may stand behind another one as a picture does. Two of them, as at the foot of a chart, may not.
  function collisions(texts, add) {
    var items = [];
    texts.forEach(function (node) {
      var el = node.parentElement;
      lines(node).forEach(function (r) {
        if (r.width < 2 || !onScreen(r)) return;
        // Skip text that a scroller has clipped away. It has a rectangle but nothing is drawn.
        var drawn = [0.1, 0.5].some(function (f) {
          return document.elementsFromPoint(r.left + r.width * f, r.top + r.height / 2).indexOf(el) >= 0;
        });
        if (drawn) items.push({ el: el, block: block(el), r: ink(node, r), text: node.data.trim(), silent: !!el.closest("svg,[aria-hidden=true]") });
      });
    });
    // True when nothing solid lies over these letters where the two meet.
    function plain(one, x, y) {
      x = Math.max(one.r.left + 1, Math.min(one.r.right - 1, x)); y = Math.max(one.r.top + 1, Math.min(one.r.bottom - 1, y));
      var stack = document.elementsFromPoint(x, y), at = stack.indexOf(one.el);
      return (at < 0 ? stack : stack.slice(0, at)).every(function (top) { return sight.over(top, one.el, x, y) <= 0.6; });
    }
    var done = new Set();
    for (var i = 0; i < items.length; i++) for (var j = i + 1; j < items.length; j++) {
      var a = items[i], b = items[j];
      if (a.block === b.block || a.block.contains(b.block) || b.block.contains(a.block) || a.text.length < 3 || b.text.length < 3 || a.silent !== b.silent) continue;
      var x = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
      var y = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top), h = Math.min(a.r.height, b.r.height);
      if (x < -1.5 || y < h * 0.45) continue;
      if (x < 2 && /\d$/.test(a.text) && /^[.,]\d/.test(b.text)) continue;      // the cents of an amount stand close on purpose
      var across = Math.max(a.r.left, b.r.left) + x / 2, down = Math.max(a.r.top, b.r.top) + y / 2;
      if (done.has(a.el) || !plain(a, across, down) || !plain(b, across, down)) continue;
      done.add(a.el);
      add("collision", a.el, "runs into “" + b.text.slice(0, 24) + "”");
    }
  }

  // Words as they are compared: in small letters, without marks, signs and what stands in round brackets.
  function bare(text) {
    return text.replace(/\([^()]*\)/g, " ").normalize("NFKD").replace(/\p{M}+/gu, "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  }
  // What a screen reader is told to say in place of the words on the control.
  function spoken(el) {
    var parts = (el.getAttribute("aria-labelledby") || "").split(/\s+/).map(function (id) { return id && document.getElementById(id); }).filter(Boolean);
    return parts.map(function (one) { return one.getAttribute("aria-label") || one.textContent; }).join(" ").trim() || el.getAttribute("aria-label") || "";
  }
  // True when these words stand in the name in one piece. Some scripts put no space between two words.
  function holds(name, words) {
    if (NO_GAPS.test(words)) return name.replace(/ /g, "").indexOf(words.replace(/ /g, "")) >= 0;
    return (" " + name + " ").indexOf(" " + words + " ") >= 0;
  }
  // True when the name only writes out what is shown short: Thu for Thursday, 1h for 1 hour.
  function writtenOut(name, words) {
    var parts = name.split(" "), at = 0;
    words = words.replace(/(\p{N})(\p{L})/gu, "$1 $2").split(" ");
    function stands(word, whole) {
      for (var i = 0, j = 0; i < word.length && j < whole.length; j++) if (word[i] === whole[j]) i++;
      return word === whole || !/\p{N}/u.test(word) && word[0] === whole[0] && i === word.length;
    }
    return words.some(function (word) { return parts.indexOf(word) < 0; }) && words.every(function (word) {
      while (at < parts.length && !stands(word, parts[at])) at++;
      return at++ < parts.length;
    });
  }

  // The part that hides this line for good, or null. Words under a header come out when the page moves back,
  // words under a bar at the bottom do not, because the page ends there.
  function cover(el, node, line, areas) {
    var hidden = null, ends = areas.map(function (one) { return one[0].scrollTop; });
    [0, 40, 80, 120, 160, 200, 240, 280, 320].every(function (back) {
      areas.forEach(function (one, i) { one[0].scrollTop = ends[i] - back; });
      var r = lines(node)[line], x = r && r.left + r.width / 2, y = r && r.top + r.height / 2;
      if (!r || !onScreen(r)) return false;
      if (seen(el, x, y, true)) { hidden = null; return false; }
      var over = document.elementsFromPoint(x, y).filter(function (one) { return !one.contains(el) && !el.contains(one) && sight.over(one, el, x, y) > 0.6; })[0];
      hidden = over || hidden;
      return !!over;
    });
    areas.forEach(function (one, i) { one[0].scrollTop = ends[i]; });
    return hidden;
  }
  // True when the three dots, or the edge, took a digit. An amount without its last digits is another amount.
  function cutsDigit(node, right) {
    var range = document.createRange(), last = node.data.search(/\p{Nd}\P{Nd}*$/u);
    if (last < 0) return false;
    range.setStart(node, last); range.setEnd(node, last + 1);
    return range.getBoundingClientRect().right > right - 1;
  }

  // What went wrong in the page itself, for a page that is only shown.
  function faults(errors) {
    var found = errors.map(function (e) { return { kind: "script-error", where: "", detail: String(e).slice(0, 160) }; });
    return { counts: found.length ? { "script-error": found.length } : {}, findings: found.slice(0, LIMIT) };
  }

  function audit() {
    var found = [], w = innerWidth;
    function add(kind, el, detail) { found.push({ kind: kind, where: el ? name(el) : "", detail: detail }); }
    errors.forEach(function (e) { if (!/^ResizeObserver loop/.test(e)) add("script-error", null, String(e).slice(0, 160)); });      // that one is a notice

    var pageWidth = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
    if (pageWidth > w + 1) add("sideways-scroll", null, "page is " + pageWidth + "px wide in a " + w + "px frame");

    var all = sight.solidify();
    var texts = textNodes(), done = new Set(), held = Array.prototype.filter.call(document.querySelectorAll("*"), function (el) {
      return el === document.scrollingElement || /auto|scroll|hidden/.test(getComputedStyle(el).overflow);
    }).map(function (el) { return [el, el.scrollLeft, el.scrollTop]; });
    function back() {
      held.forEach(function (one) {
        if (one[0].scrollLeft !== one[1] || one[0].scrollTop !== one[2]) one[0].scrollTo({ left: one[1], top: one[2], behavior: "instant" });
      });
    }
    texts.forEach(function (node) {
      var el = node.parentElement, s = getComputedStyle(el), r = box(node), size = parseFloat(s.fontSize);
      var inSvg = !!el.closest("svg");
      if (/\p{Emoji_Presentation}|\p{Extended_Pictographic}\uFE0F/u.test(node.data)) add("emoji", el, "emoji in interface text");
      if (done.has(el)) return;
      done.add(el);
      if (size < 11 && !inSvg) add("tiny-text", el, size.toFixed(1) + "px");
      // An ellipsis is reported once, as truncated.
      var shortened = [el, el.parentElement].some(function (x) { return x && getComputedStyle(x).textOverflow === "ellipsis"; });
      if (size >= 40 && el.closest("[aria-hidden=true]")) return;      // a word as large as a picture, which the edge may cut like one
      var out = !inSvg && !shortened && (r.right > w + 1 || r.left < -1) && !scrollable(el, "X") && r.bottom > 0;
      if (out) add("cut-off", el, "text runs past the screen edge");
      if (!inSvg) {
        var word = brokenWord(node);
        if (word) add("broken-word", el, "“" + word + "” wraps inside the word");
        for (var p = el; p && p !== document.body; p = p.parentElement) {
          if (!painted(p)) continue;
          var edge = p.getBoundingClientRect();
          if (!out && edge.width > 8 && (r.right > edge.right + 1 || r.left < edge.left - 1) && !scrollable(el, "X")) add("spills-out", el, "text is wider than " + name(p).split(" “")[0]);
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
            var dots = c.textOverflow === "ellipsis" || c.webkitLineClamp !== "none";
            add(dots ? "truncated" : "cut-off", el, dots && cutX && cutsDigit(node, b.right) ? "a number loses digits" : "text is larger than its container");
          }
          break;
        }
      }
      if (inSvg || el.closest("[disabled],[aria-disabled=true]")) return;
      var bg = backdrop(el, node), inks = [rgba(s.webkitTextFillColor)], dim = 1;
      if (parseFloat(s.webkitTextStrokeWidth) >= 1) inks.push(rgba(s.webkitTextStrokeColor));      // letters drawn as an outline
      back();
      if (!bg || /text/.test(s.backgroundClip)) return;      // letters filled with a picture or a gradient
      for (n = el; n; n = n.parentElement) dim *= +getComputedStyle(n).opacity;
      var ratio = Math.max.apply(null, inks.map(function (color) {
        color[3] *= dim;
        var l = [luminance(over(color, bg)), luminance(bg)].sort(function (a, b) { return b - a; });
        return (l[0] + 0.05) / (l[1] + 0.05);
      }));
      var need = size >= 24 || (size >= 18.66 && +s.fontWeight >= 700) ? 3 : 4.5;
      if (ratio < need - 0.05) add("low-contrast", el, ratio.toFixed(2) + ":1, needs " + need + ":1");
    });

    collisions(texts, add);

    all.remove();      // how far a control can be tapped is measured as it is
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
      // A link inside a sentence is as tall as its line.
      var inline = el.tagName === "A" && getComputedStyle(el).display === "inline" && block(el).textContent.trim().length > el.textContent.trim().length + 3;
      if ((!wide || !tall) && !inline) add("small-target", el, Math.round(wide ? Math.max(44, r.width) : r.width) + "×" + Math.round(tall ? Math.max(44, r.height) : r.height) + "px");
      var labelled = (el.getAttribute("aria-label") || el.title || el.textContent || el.alt || "").trim() ||
        el.hasAttribute("aria-labelledby") || (el.labels && el.labels.length) || el.querySelector("img[alt]:not([alt='']),svg[aria-label]");
      if (!labelled) add("no-name", el, "control has no accessible name");
      var said = bare(spoken(el)), words = said ? texts.filter(function (node) { return el.contains(node) && !/icon|symbol/i.test(getComputedStyle(node.parentElement).fontFamily); }) : [];
      var ways = [" ", ""].map(function (gap) { return bare(words.map(function (node) { return node.data; }).join(gap)); });
      if (ways[1].length > 1 && !ways.some(function (one) { return holds(said, one); })) {
        words = sight.tidy(words.map(function (node) { return node.data; }).join(" ")).slice(0, 32);
        add("other-name", el, "shows “" + words + "” and the spoken name " + (writtenOut(said, ways[0]) ? "writes it out" : "leaves that out"));
      }
      if (el.tabIndex < 0 || el.disabled) return;
      var one = el.parentElement && el.parentElement.closest(PIECE), none = el.closest("[aria-hidden=true]");
      if (one || none) add("unheard", el, "stands in " + name(none || one).split(" “")[0] + ", which " + (none ? "is hidden from screen readers" : "a screen reader reads as one piece"));
    });

    // Scroll everything to the end and see whether a pinned bar hides what is left.
    var moved = [];
    [document.scrollingElement].concat(Array.prototype.slice.call(document.querySelectorAll("body *"))).forEach(function (el) {
      if (el && el.scrollHeight > el.clientHeight + 4 && (el === document.scrollingElement || /(auto|scroll)/.test(getComputedStyle(el).overflowY))) {
        moved.push([el, el.scrollTop]); el.style.scrollBehavior = "auto"; el.scrollTop = el.scrollHeight;
      }
    });
    if (moved.length) {
      all = sight.solidify();
      texts.slice(-12).forEach(function (node) {
        var el = node.parentElement, by = null;
        lines(node).forEach(function (r, line) { by = by || onScreen(r) && cover(el, node, line, moved); });
        var sheet = by && by.closest("dialog,[role=dialog],[role=alertdialog],[aria-modal=true]");      // what is behind one comes back when it closes
        if (by && (!sheet || sheet.contains(el))) add("covered", el, "still under " + name(by).slice(0, 40) + " at the end of the scroll");
      });
      moved.forEach(function (m) { m[0].scrollTop = m[1]; m[0].style.scrollBehavior = ""; });
      all.remove();
    }

    var counts = {}, kept = [];
    found.forEach(function (f) {
      counts[f.kind] = (counts[f.kind] || 0) + 1;
      if (counts[f.kind] <= LIMIT) kept.push(f);
    });
    return { counts: counts, findings: kept };
  }

  // Entrance fades caught halfway look like low contrast. Looping animations keep running.
  function finishMotion() {
    (document.getAnimations ? document.getAnimations() : []).forEach(function (a) { try { a.finish(); } catch (e) { /* infinite */ } });
  }

  // A tap can open the next page, where this script starts anew. It goes on there with the taps that are left.
  var LEFT = "mobileUiCraftTaps", planned = config.taps;
  try { planned = JSON.parse(sessionStorage.getItem(LEFT)) || planned; } catch (e) { /* a page inside a sheet has no storage */ }

  function run(taps) {
    if (taps.length) {
      var el;
      try { el = document.querySelector(taps[0]); } catch (e) { errors.push("Bad selector " + taps[0]); }
      try { sessionStorage.setItem(LEFT, JSON.stringify(taps.slice(1))); } catch (e) { /* and opens no other */ }
      if (el) el.click(); else errors.push("Nothing to tap at " + taps[0]);
      return setTimeout(function () { run(taps.slice(1)); }, 450);
    }
    if (config.textScale !== 1) sight.enlarge(config.textScale);
    setTimeout(function () {
      finishMotion();
      // Let layout code that waits for a frame run first. The timer covers a frame that never paints.
      var once = false, go = function () { if (!once) { once = true; send(); } };
      requestAnimationFrame(function () { requestAnimationFrame(function () { setTimeout(go, 60); }); });
      setTimeout(go, 1200);
    }, 700);
    function send() {
      var report, first = null;
      try { first = sight.look ? sight.look() : null; } catch (e) { errors.push("audit failed: " + e); }
      try { report = config.still ? faults(errors) : audit(); } catch (e) { report = { counts: { "audit-failed": 1 }, findings: [{ kind: "audit-failed", where: "", detail: String(e) }] }; }
      report.first = first;
      parent.postMessage({ mobileUiCraft: config.frame, report: report }, "*");
    }
  }
  function start() { setTimeout(function () { run(planned); }, 350); }
  if (document.readyState === "complete") start(); else addEventListener("load", start);
})();
