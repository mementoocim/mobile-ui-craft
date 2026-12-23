// Runs inside each preview frame, put there by first_screen.py. Lists what can be seen without scrolling.
(function () {
  "use strict";
  var config = __CONFIG__, errors = window.__mucErrors || [];
  var CONTROLS = "a[href],button,input:not([type=hidden]),select,textarea,summary,label,[onclick]," +
    ["button", "link", "tab", "checkbox", "radio", "switch", "slider", "option", "menuitem"].map(function (r) { return "[role=" + r + "]"; }).join();
  var MARK = /^[+\u2212\u00d7\u2039\u203a>\u2190-\u21ff\u25b2-\u25c5\u2713-\u2718\u276e\u276f\u22ee]$/;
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

  // Parts of a CSS value between marks that stand outside of brackets.
  function split(text, mark) {
    var out = [""], deep = 0;
    Array.from(text).forEach(function (one) {
      deep += (one === "(") - (one === ")");
      if (one === mark && !deep) out.push(""); else out[out.length - 1] += one;
    });
    return out.map(tidy).filter(Boolean);
  }
  // Where a color of a gradient stands, in px. The browser works out calc().
  function place(text, length) {
    if (/^-?[\d.]+(%|px)$/.test(text)) return parseFloat(text) * (/%$/.test(text) ? length / 100 : 1);
    var line = document.createElement("div"), mark = line.appendChild(document.createElement("div"));
    line.style.cssText = "all:initial;position:fixed;left:0;top:0;height:1px;width:" + length + "px";
    mark.style.cssText = "all:initial;position:absolute;left:" + text;
    document.body.appendChild(line);
    var at = mark.getBoundingClientRect().left - line.getBoundingClientRect().left;
    line.remove();
    return at;
  }
  // The alpha of a gradient at a part of its height. One that does not run straight up or down counts with its thinnest color.
  function fade(text) {
    var way = "", stops = [], known = {};
    split(text.slice(text.indexOf("(") + 1, -1), ",").forEach(function (one) {
      var bits = split(one, " "), color = CSS.supports("color", bits[0]) && rgba(bits[0]);
      if (color) (bits[1] ? bits.slice(1) : [""]).forEach(function (at) { stops.push([color[3], at]); });
      else if (!stops.length) way = tidy(one.replace(/\bin .*/, ""));
    });
    var straight = /^linear/.test(text) && /^(|to bottom|180deg|to top|0deg)$/.test(way), up = /^(to top|0deg)$/.test(way), last = stops.length - 1;
    function places(height) {
      var at = stops.map(function (one, i) { return one[1] ? place(one[1], height) : i === last ? height : i ? null : 0; });
      at.forEach(function (here, i) {
        for (var next = i; at[next] === null; next++);
        if (here === null) here = at[i - 1] + (at[next] - at[i - 1]) / (next - i + 1);
        at[i] = i ? Math.max(here, at[i - 1]) : here;
      });
      return at;
    }
    function alpha(part, height) {
      if (!straight || last < 0) return last < 0 ? 0 : Math.min.apply(null, stops.map(function (one) { return one[0]; }));
      var here = (up ? 1 - part : part) * height, at = known[height] = known[height] || places(height), next = at.findIndex(function (one) { return one > here; });
      if (next < 1) return stops[next < 0 ? last : 0][0];
      return stops[next - 1][0] + (stops[next][0] - stops[next - 1][0]) * (here - at[next - 1]) / (at[next] - at[next - 1]);
    }
    alpha.most = Math.max.apply(null, stops.map(function (one) { return one[0]; }).concat(0));
    return alpha;
  }
  // The alpha of a picture or a canvas at a point, read from a small copy. One that cannot be read counts as solid.
  function picture(el, s) {
    var SIDE = 64, copy = document.createElement("canvas").getContext("2d"), box = el.getBoundingClientRect(), data;
    var w = el.naturalWidth || el.width, h = el.naturalHeight || el.height, at = s.objectPosition.split(" ").map(parseFloat);
    var by = { cover: Math.max(box.width / w, box.height / h), contain: Math.min(box.width / w, box.height / h), "scale-down": Math.min(1, box.width / w, box.height / h), none: 1 }[s.objectFit];
    var wide = by ? w * by : box.width, high = by ? h * by : box.height;
    try {
      copy.canvas.width = copy.canvas.height = SIDE;
      copy.scale(SIDE / box.width, SIDE / box.height);
      copy.drawImage(el, (box.width - wide) * at[0] / 100, (box.height - high) * at[1] / 100, wide, high);
      data = copy.getImageData(0, 0, SIDE, SIDE).data;
    } catch (e) { return function () { return 1; }; }
    return function (x, y) {
      var across = Math.floor((x - box.left) / box.width * SIDE), down = Math.floor((y - box.top) / box.height * SIDE);
      return data[(down * SIDE + across) * 4 + 3] / 255;
    };
  }
  // What an element, or its ::before or ::after, is painted with, and the most that this can hide.
  var paints = new Map();
  function paint(el, part) {
    var kept = paints.get(el) || {}, s, it;
    paints.set(el, kept);
    if (kept[part]) return kept[part];
    s = getComputedStyle(el, part || null);
    it = kept[part] = { all: +s.opacity, flat: rgba(s.backgroundColor)[3], picture: null };
    it.fades = split(s.backgroundImage, ",").filter(function (one) { return /^[a-z-]+gradient\(/.test(one); }).map(fade);
    if (/blur/.test(s.backdropFilter)) it.flat = 1;
    if (part) { if (/^(none|normal)$/.test(s.content) || s.visibility !== "visible") it.all = 0; }
    else if (/^(img|canvas)$/i.test(el.tagName)) it.picture = picture(el, s);
    else if (/^(video|iframe)$/i.test(el.tagName)) it.flat = 1;
    for (var n = part ? el : el.parentElement; n; n = n.parentElement) it.all *= +getComputedStyle(n).opacity;
    it.most = it.all * Math.max.apply(null, it.fades.map(function (one) { return one.most; }).concat(it.picture ? 1 : it.flat));
    return it;
  }
  // How solid that is at a point of its box, from 0 to 1.
  function solid(it, box, x, y) {
    return it.all * Math.max.apply(null, it.fades.map(function (one) { return one((y - box.top) / box.height, box.height); }).concat(it.picture ? Math.max(it.flat, it.picture(x, y)) : it.flat));
  }
  // The box of an element that holds this point. A ::before or ::after can reach out of it, and so can words.
  function room(el, x, y) {
    return Array.prototype.filter.call(el.getClientRects(), function (r) { return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom; })[0];
  }
  // The height that a ::before or ::after takes at this point when it lies over the words there. Only the two can be hit while this looks.
  var only = document.createElement("style");
  only.textContent = "*,*::before,*::after{pointer-events:none!important}[data-muc-over='::before']::before,[data-muc-over='::after']::after,[data-muc-words]{pointer-events:auto!important}";
  function reach(other, part, el, x, y) {
    var s = getComputedStyle(other, part), top = y, bottom = y, height = parseFloat(s.height), hit;
    if (s.boxSizing !== "border-box") ["paddingTop", "paddingBottom", "borderTopWidth", "borderBottomWidth"].forEach(function (one) { height += parseFloat(s[one]); });
    function there(at) { return at >= 0 && at < innerHeight && document.elementFromPoint(x, at) === other; }
    document.head.appendChild(only); other.setAttribute("data-muc-over", part); el.setAttribute("data-muc-words", "");
    if ((hit = there(y))) { while (there(top - 1)) top--; while (there(bottom + 1)) bottom++; }
    only.remove(); other.removeAttribute("data-muc-over"); el.removeAttribute("data-muc-words");
    return hit ? { top: top < 1 ? bottom - height : top, height: height || bottom - top } : null;
  }
  // How solid the parts of another element are that lie over these words: its own box, unless the words are in it, its ::before and its ::after.
  function over(other, el, x, y) {
    var box = !other.contains(el) && room(other, x, y), most = box ? solid(paint(other, ""), box, x, y) : 0;
    ["::before", "::after"].forEach(function (part) {
      var it = paint(other, part);
      box = most <= 0.6 && it.most > 0.6 && reach(other, part, el, x, y);
      if (box) most = solid(it, box, x, y);
    });
    return most;
  }
  // Behind an open sheet the browser hits nothing, though it is in sight. What is awake and over it has been looked at,
  // so the backdrop, the bars that sleep too and the edges of its own boxes are left.
  var bars;
  function asleep(el, x, y) {
    var sheet = Array.prototype.find.call(document.querySelectorAll("dialog[open]"), function (one) { return one.matches(":modal"); }), s;
    if (!el.closest("[inert]") && (!sheet || sheet.contains(el))) return false;
    s = sheet && getComputedStyle(sheet, "::backdrop");
    if (s && (rgba(s.backgroundColor)[3] * s.opacity > 0.6 || /blur/.test(s.backdropFilter))) return false;
    bars = bars || Array.prototype.filter.call(document.querySelectorAll("body *"), function (one) { return /fixed|sticky/.test(getComputedStyle(one).position); });
    if (bars.some(function (one) { return !one.contains(el) && !el.contains(one) && drawn(one) && room(one, x, y) && over(one, el, x, y) > 0.6; })) return false;
    for (var n = el; n && n !== document.body; n = n.parentElement) {
      s = getComputedStyle(n);
      if (s.overflow !== "visible" && !room(n, x, y)) return false;
      if (s.position === "fixed") break;
    }
    return true;
  }
  // True when nothing solid lies over this point of the element, and no edge cuts it off. For words only their own element counts, because a part of it can lie over them.
  function seen(el, x, y, own) {
    if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return false;
    var stack = document.elementsFromPoint(x, y);
    for (var i = 0; i < stack.length; i++) {
      if (stack[i] === el || !own && el.contains(stack[i])) return true;
      if (over(stack[i], el, x, y) > 0.6) return false;
    }
    return asleep(el, x, y);
  }
  function share(el, r, across, down, own) {
    var hits = 0;
    for (var i = 0; i < across; i++) for (var j = 0; j < down; j++) {
      if (seen(el, r.left + r.width * (i + 0.5) / across, r.top + r.height * (j + 0.5) / down, own)) hits++;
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
      return [0.2, 0.5, 0.8].filter(function (x) { return seen(el, line.left + line.width * x, line.top + line.height * part, true); }).length > 1;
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

  // The words in quotation marks under Together in the layout note. Null without a note.
  function promised() {
    var walk = document.createTreeWalker(document, NodeFilter.SHOW_COMMENT), plain = document.createElement("textarea"), note, text;
    while ((note = walk.nextNode())) if (/^\s*layout note/i.test(note.data)) {
      plain.innerHTML = note.data; text = plain.value;       // &amp; is meant as &
      text = (/(?:^|\n)[\s*\u2022-]*together\b([^]*)/i.exec(text) || /\btogether\s*:([^]*)/i.exec(text) || ["", ""])[1]
        .split(/(?:\n|[.;,]\s)[\s*\u2022-]*(?:moment|shape|pressure)\s*:/i)[0];
      text = text.replace(/[\u300c\u300e]/g, ' "').replace(/[\u300d\u300f]/g, '" ').replace(/[\u201c-\u201f\u00ab\u00bb]/g, '"')
        .replace(/:\s*"none"/gi, ":").replace(/(?<![\p{L}\p{N}])""/gu, "");
      // An inch mark closes nothing: behind the mark that does, the next one opens, so no letter or number stands before it, unless its writing has no spaces.
      var opens = '(?<!"|(?!' + UNSPACED.source + ')[\\p{L}\\p{N}])"';
      return Array.from(text.matchAll(new RegExp(opens + '([^]+?)"(?=[^"]*(?:$|' + opens + "))", "gu")), function (found) { return tidy(found[1]); })
        .filter(function (words) { return thin(spell([], words)).length; });
    }
    return null;
  }

  var WORD = /[\p{L}\p{N}\p{M}]/u, DIGIT = /\p{Nd}/u;
  var UNSPACED = /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Thai}\p{Script=Lao}\p{Script=Khmer}\p{Script=Myanmar}]/u;      // writing without spaces
  // Adds a text to the list letter by letter, each with the place it came from. A gap stands before a letter that follows a space or a mark that is left out.
  function spell(list, text, from, gap) {
    for (var at = 0, end; at < text.length; at = end) {
      var one = String.fromCodePoint(text.codePointAt(at)).replace(/[\u2018\u2019\u02bc]/, "'");
      end = at + String.fromCodePoint(text.codePointAt(at)).length;
      if (/[\p{Cf}\ufe00-\ufe0f]/u.test(one)) continue;      // nobody sees a soft hyphen
      var plain = /[\s\p{Ps}\p{Pe}\p{Pi}\p{Pf}\p{So}"\u00b7\u2022\u2026!?;\u00a1\u00bf|*]/u.test(one) ? "" :
        one.normalize("NFKD").toLowerCase().replace(/[\u2010-\u2015\u2212]/g, "-").replace(/\u2044/g, "/").replace(/\u00d7/g, "x").replace(/\s/g, "");
      if (!plain) gap = true;
      for (var i = 0; i < plain.length; i++) { list.push(Object.assign({ letter: plain[i], at: at, end: end, gap: !!gap }, from)); gap = false; }
    }
    return list;
  }
  // Leaves out a point, a comma, a colon, a hyphen and an apostrophe, except inside a word or number or right before one, as in 9:41, .25 and \u2212\u20b1250.
  function thin(list) {
    return list.filter(function (one, i) {
      if (!/[,.:'-]/.test(one.letter)) return true;
      var last = i ? list[i - 1].letter : "", next = list[i + 1] && !list[i + 1].gap ? list[i + 1].letter : "";
      if (/[,:]/.test(one.letter) ? DIGIT.test(last) && DIGIT.test(next) : /[\p{Nd}\p{Sc}]/u.test(next) || !one.gap && WORD.test(last) && WORD.test(next)) return true;
      if (list[i + 1]) list[i + 1].gap = true;
      return false;
    });
  }
  // Every place where the wanted words stand on their own, not inside a longer word or number.
  function places(list, want) {
    var text = list.map(function (one) { return one.letter; }).join(""), words = want.map(function (one) { return one.letter; }).join(""), out = [];
    function digit(i) { return i >= 0 && i < text.length && DIGIT.test(text[i]); }
    function joined(i) {      // true when the letters on both sides of place i belong to one word or number
      if (i < 1 || i >= text.length || list[i].gap) return false;
      if (WORD.test(text[i - 1]) && WORD.test(text[i])) {      // a unit in a part of its own is no part of the number
        return !UNSPACED.test(text[i - 1] + text[i]) && (list[i].node === list[i - 1].node || digit(i - 1) === digit(i));
      }
      return /[:.,']/.test(text[i]) && digit(i - 1) && digit(i + 1) && !list[i + 1].gap || /[:.,']/.test(text[i - 1]) && digit(i - 2) && digit(i) && !list[i - 1].gap;
    }
    function cents(i) {      // an amount may be quoted without them
      return /\p{Sc}/u.test(words) && /[.,]/.test(text[i]) && digit(i + 1) && digit(i + 2) && !(digit(i + 3) && !list[i + 3].gap);
    }
    for (var at = text.indexOf(words); words && at >= 0; at = text.indexOf(words, at + 1)) {
      if (joined(at) || joined(at + words.length) && !cents(at + words.length)) continue;
      if (want.every(function (one, i) { return !i || !digit(at + i - 1) || !digit(at + i) || one.gap === list[at + i].gap; })) out.push(list.slice(at, at + words.length));
    }
    return out;
  }

  // How much larger or smaller than its font size a text is drawn.
  function scale(el) {
    var by = 1, m = el.ownerSVGElement && el.getScreenCTM();
    if (m) return Math.sqrt(Math.abs(m.a * m.d - m.b * m.c));
    for (; el; el = el.parentElement) {
      var s = getComputedStyle(el);
      m = new DOMMatrix(s.transform); by *= Math.sqrt(Math.abs(m.a * m.d - m.b * m.c)) * (parseFloat(s.scale) || 1);
    }
    return by;
  }
  function wide(text, s) {
    pen.font = [s.fontStyle, s.fontWeight, s.fontSize, s.fontFamily].join(" "); pen.letterSpacing = s.letterSpacing === "normal" ? "0px" : s.letterSpacing;
    return pen.measureText(text).width;
  }
  // True when two letters from boxes of their own stand side by side with less room between them than a space takes, as the digits of a timer do.
  // A colon may stand further off, between two tiles.
  function close(from, to) {
    var a = from && spot(from), b = spot(to), most = from && /:/.test(from.letter + to.letter) ? 0.8 : 0.2;
    return !!(a && b) && Math.min(a.top + a.height, b.top + b.height) - Math.max(a.top, b.top) > Math.min(a.height, b.height) / 2 &&
      Math.abs(Math.max(b.left - a.left - a.width, a.left - b.left - b.width)) < most * Math.min(parseFloat(getComputedStyle(from.el).fontSize) * scale(from.el), parseFloat(getComputedStyle(to.el).fontSize) * scale(to.el));
  }
  // What the page shows as text, letter by letter in the order of the document, the content of its fields included.
  function reading() {
    var list = [], last = null, gap = true, node, walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    while ((node = walk.nextNode())) {
      var field = node.nodeType === 1, el = field ? node : node.parentElement, text = node.data, s;
      if (field) {
        if (/^(br|hr|img|svg|canvas|video)$/i.test(node.tagName)) gap = true;
        if (!/^(INPUT|TEXTAREA|SELECT)$/.test(node.tagName) || /^(hidden|checkbox|radio|range|color|file|image|password|date|time|month|week|datetime-local)$/.test(node.type)) continue;
        text = node.selectedOptions ? (node.selectedOptions[0] || { text: "" }).text : node.value || node.placeholder || "";
      } else {
        while (getComputedStyle(el).display === "contents") el = el.parentElement;
        if (!text.trim()) { gap = true; continue; }
        var range = document.createRange(); range.selectNodeContents(node);
        if (!range.getClientRects().length) continue;      // the text of a script, of a closed list or behind a progress bar
      }
      s = getComputedStyle(el);
      if (!drawn(el) || rgba(s.webkitTextFillColor)[3] < 0.05 && !/text/.test(s.backgroundClip) && !parseFloat(s.webkitTextStrokeWidth)) continue;
      var first = list.length, boxed = !field && last && last.nodeType === 3 && apart(last, node);
      spell(list, text, { node: node, el: el }, gap || field || last && last.nodeType === 1);
      if (boxed && list[first]) list[first].gap = !close(list[first - 1], list[first]);
      gap = /\s$/.test(text); last = node;
    }
    return thin(list);
  }
  // Where a letter stands on the screen. Null when it takes no room, false when a field cuts it off.
  function spot(one) {
    if (one.node.nodeType === 1) {      // a field keeps its text to itself, so the place is worked out from the font
      var s = getComputedStyle(one.el), r = one.el.getBoundingClientRect(), text = one.el.selectedOptions ? one.el.selectedOptions[0].text : one.el.value || one.el.placeholder;
      if (one.el.tagName === "TEXTAREA") return one.el.scrollHeight <= one.el.clientHeight + 1 && r;
      var by = scale(one.el), left = by * (parseFloat(s.borderLeftWidth) + parseFloat(s.paddingLeft)), right = by * (parseFloat(s.borderRightWidth) + parseFloat(s.paddingRight));
      var all = by * wide(text, s), free = Math.max(0, r.width - left - right - all), back = s.direction === "rtl";
      left += free * ({ center: 0.5, right: 1, start: +back, end: +!back }[s.textAlign] || 0);
      return { left: r.left + left + all * one.at / text.length, top: r.top, width: all * (one.end - one.at) / text.length, height: r.height };
    }
    var range = document.createRange(); range.setStart(one.node, one.at); range.setEnd(one.node, one.end);
    return Array.prototype.filter.call(range.getClientRects(), function (r) { return r.width > 0; })[0] || null;
  }
  // True for a letter that the three dots at the end of a line stand for.
  function trimmed(el, r) {
    while (/^(inline|contents)$/.test(getComputedStyle(el).display) && el.parentElement) el = el.parentElement;
    var s = getComputedStyle(el), whole = el.getBoundingClientRect(), by = scale(el);
    if (s.textOverflow !== "ellipsis" || el.scrollWidth <= el.clientWidth) return false;
    if (s.direction === "rtl") return r.left < whole.left + by * (parseFloat(s.borderLeftWidth) + parseFloat(s.paddingLeft) + wide("\u2026", s));
    return r.right > whole.right - by * (parseFloat(s.borderRightWidth) + parseFloat(s.paddingRight) + wide("\u2026", s));
  }
  // True when every letter is in sight. An amount without its last digits is another amount.
  function shown(part) {
    var any = false;
    return part.every(function (one) {
      var r = spot(one);
      if (r === null) return true;
      any = true;
      return r && !(one.node.nodeType === 3 && trimmed(one.el, r)) && [0.2, 0.8].every(function (x) {
        return [0.3, 0.7].every(function (y) { return seen(one.el, r.left + r.width * x, r.top + r.height * y, true); });
      });
    }) && any;
  }
  // The size that words are drawn in: that of their figures, a small currency sign and small cents aside, or else that of the middle letter.
  function size(part) {
    var aside = {}, main;
    part.map(function (one) { return one.letter; }).join("").replace(/[.,]\d\d(?!\d)/g, function (text, at) { for (var i = 0; i < text.length; i++) aside[at + i] = true; });
    main = part.filter(function (one, i) { return !aside[i] && DIGIT.test(one.letter); });
    var sizes = (main.length ? main : part).map(function (one) { return parseFloat(getComputedStyle(one.el).fontSize) * scale(one.el); });
    return Math.round(sizes.sort(function (a, b) { return a - b; })[Math.floor(sizes.length / 2)] * 10) / 10;
  }
  // What a control without words of its own is called: its label for a screen reader, its title or the text of its picture.
  function names(el) {
    var by = (el.getAttribute("aria-labelledby") || "").split(/\s+/).map(function (id) { return id && document.getElementById(id); }).concat(Array.from(el.labels || []));
    return by.filter(function (label) { return label && !drawn(label); }).map(function (label) { return label.textContent; })
      .concat(el.getAttribute("aria-label"), el.title, Array.from(el.querySelectorAll("[alt]"), function (one) { return one.alt; }), Array.from(el.querySelectorAll("svg title"), function (one) { return one.textContent; }))
      .filter(Boolean);
  }
  // What became of each promised word: in view, below (somewhere on the page, but not in view) or nowhere, and the size it is drawn in.
  function together(controls) {
    var quotes = promised(), all = quotes && reading();
    var bare = quotes && controls.filter(function (el) { return all.filter(function (one) { return WORD.test(one.letter) && el.contains(one.el); }).length < 2; });
    return quotes && quotes.map(function (words) {
      var want = thin(spell([], words)), found = places(all, want), sizes = found.filter(shown).map(size);
      var named = bare.filter(function (el) { return names(el).some(function (name) { return places(thin(spell([], name)), want).length; }); });
      var view = sizes.length || named.some(function (el) { return share(el, el.getBoundingClientRect(), 5, 9) > 0.8; });
      return [words, view ? "in view" : found.length + named.length ? "below" : "nowhere", sizes.length ? Math.max.apply(null, sizes) : null];
    });
  }

  // Arrows, plus signs and other marks right behind the words, so that each row of a list has them somewhere else:
  // [[mark, words of the first row, places, rows]].
  function loose() {
    var kinds = {}, out = [], walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), node;
    function add(key, el, r) { (kinds[key] = kinds[key] || []).push({ el: el, r: r, y: r.top + r.height / 2 }); }
    document.querySelectorAll("svg,i:empty,span:empty,img").forEach(function (el) {
      var r = el.getBoundingClientRect();
      if (drawn(el) && r.width <= 32 && r.height <= 32) add("an arrow or icon" + (el.innerHTML || el.className + el.src), el, r);
    });
    while ((node = walk.nextNode())) if (MARK.test(tidy(node.data)) && drawn(node.parentElement)) {
      var range = document.createRange(); range.selectNodeContents(node); add(tidy(node.data), node.parentElement, range.getBoundingClientRect());
    }
    Object.keys(kinds).forEach(function (key) {
      var lists = new Map(), name = key.length > 1 ? "an arrow or icon" : key;
      kinds[key].filter(function (one) { return kinds[key].every(function (other) { return other === one || Math.abs(other.y - one.y) > 10; }); }).forEach(function (one) {
        var row = one.el, inner, before, after;
        while (row.parentElement && !kinds[key].some(function (other) { return other !== one && row.parentElement.contains(other.el); })) row = row.parentElement;
        inner = document.createTreeWalker(row, NodeFilter.SHOW_TEXT);
        while ((node = inner.nextNode())) if (tidy(node.data) && !one.el.contains(node)) {
          var range = document.createRange(); range.selectNodeContents(node);
          Array.prototype.forEach.call(range.getClientRects(), function (r) {
            if (Math.abs(r.top + r.height / 2 - one.y) > r.height / 2) return;
            if (r.right <= one.r.left + 1 && one.r.left - r.right < 24) before = true;
            if (r.left >= one.r.right - 1 && r.left - one.r.right < 16) after = true;
          });
        }
        if (!before || after || !row.parentElement) return;
        if (!lists.has(row.parentElement)) lists.set(row.parentElement, []);
        lists.get(row.parentElement).push({ x: one.r.right, words: tidy(words(row).replace(name, "")) });
      });
      lists.forEach(function (rows) {
        var places = rows.filter(function (one, i) { return !rows.slice(0, i).some(function (other) { return Math.abs(other.x - one.x) < 3; }); }).length;
        if (places > 2 && places * 2 > rows.length) out.push([name, rows[0].words.slice(0, 60), places, rows.length]);
      });
    });
    return out;
  }

  // The page and every wide part of it that scrolls.
  function areas() {
    var root = document.scrollingElement;
    function flow(el) { return getComputedStyle(el).overflowY; }
    return [root].concat(Array.prototype.slice.call(document.querySelectorAll("body *"))).filter(function (el) {
      return (el === root ? !/hidden|clip/.test(flow(root) + flow(document.body)) : /auto|scroll/.test(flow(el))) &&
        el.clientWidth > innerWidth / 2 && el.scrollHeight - el.clientHeight > 8;
    });
  }
  // True for a list within the page that stands at its last line, as a chat does.
  function ended(el) { return el.clientHeight < innerHeight * 0.95 && el.scrollTop > 0 && el.scrollHeight - el.clientHeight - el.scrollTop < 8; }
  // The share of the height, in percent, that stays in place while the rest scrolls. Null when nothing scrolls.
  function pinned(areas) {
    var still = 0, at = [];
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
    var controls = Array.prototype.filter.call(document.querySelectorAll(CONTROLS), control), scrolling = areas();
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
      var good = lines.filter(function (r) { return share(el, { left: r.left, top: r.top + r.height * 0.1, width: r.width, height: r.height * 0.8 }, 3, 2, true) > 0.6; }).length;
      if (!last || last.block !== block) out.texts.push(last = { block: block, words: [], good: 0, all: 0 });
      last.words.push(node.data); last.good += good; last.all += lines.length;
    }
    out.texts = out.texts.filter(function (t) { return t.good * 2 >= t.all; }).map(function (t) { return tidy(t.words.join(" ")); });
    out.together = together(controls);
    out.loose = loose();
    out.opens = Math.round(Math.max.apply(null, scrolling.map(function (el) { return ended(el) ? 0 : el.scrollTop; }).concat(0)));
    out.pinned = pinned(scrolling);
    return out;
  }

  // As the preview tool does it: every part grows and the body keeps its size.
  function enlarge(scale) {
    var ends = areas().filter(ended), sizes = Array.prototype.filter.call(document.querySelectorAll("body *"), function (el) { return !el.closest("svg"); }).map(function (el) {
      var s = getComputedStyle(el);
      return [el, parseFloat(s.fontSize), parseFloat(s.lineHeight)];
    });
    sizes.forEach(function (one) {
      one[0].style.setProperty("font-size", one[1] * scale + "px", "important");
      if (one[2]) one[0].style.setProperty("line-height", one[2] * scale + "px", "important");
    });
    ends.forEach(function (el) { el.scrollTo({ top: el.scrollHeight, behavior: "instant" }); });
    dispatchEvent(new Event("resize"));
  }
  function send() {
    var report;
    (document.getAnimations ? document.getAnimations() : []).forEach(function (a) { try { a.finish(); } catch (e) { /* endless */ } });
    try { report = look(); } catch (e) { report = { controls: [], texts: [], plain: [], cut: [], apart: [], page: [], pinned: null, letters: 0, error: String(e) }; }
    var real = errors.filter(function (one) { return !/^ResizeObserver loop/.test(one); });      // a notice about a page that fits its own text
    if (real.length) report.error = String(real[0]).slice(0, 160);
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
