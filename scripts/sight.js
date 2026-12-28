// Shared by the scripts that run inside a page, which stand behind it. Tells what a person can see.
// Findings are measurements to look at, never a quality score.
var __muc = (function () {
  "use strict";
  function tidy(text) { return (text || "").replace(/\s+/g, " ").trim(); }
  // True unless the element, or a part around it, is see-through or cut down to nothing, as words that only a screen reader reads are.
  function drawn(el) {
    if (el.checkVisibility && !el.checkVisibility()) return false;
    var r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2 || getComputedStyle(el).visibility !== "visible") return false;
    for (var n = el; n && n.nodeType === 1; n = n.parentElement) {
      var s = getComputedStyle(n);
      if (+s.opacity < 0.05 || s.clipPath === "inset(50%)" || /^rect\([01]px/.test(s.clip)) return false;
    }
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
  // Where the letters of a line really are, and the line they stand on. The box of a large line reaches far above and below them.
  function ink(node, r) {
    var s = getComputedStyle(node.parentElement), size;
    pen.font = [s.fontStyle, s.fontWeight, s.fontSize, s.fontFamily].join(" ");
    size = pen.measureText(node.data.trim());
    var whole = size.fontBoundingBoxAscent + size.fontBoundingBoxDescent, by = r.height / whole, line = r.top + size.fontBoundingBoxAscent * by;
    if (!(whole > 0)) return { left: r.left, right: r.right, width: r.width, top: r.top, bottom: r.bottom, height: r.height, line: r.bottom };
    return { left: r.left, right: r.right, width: r.width, top: line - size.actualBoundingBoxAscent * by, bottom: line + size.actualBoundingBoxDescent * by,
      height: (size.actualBoundingBoxAscent + size.actualBoundingBoxDescent) * by, line: line };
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

  // Words that let a tap through, such as the phone's own clock, are left out when the browser is asked what lies at a point.
  // This brings them back until it is removed.
  function solidify() {
    var all = document.createElement("style");
    all.textContent = "*{pointer-events:auto!important}";
    return document.head.appendChild(all);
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
  return { pen: pen, tidy: tidy, drawn: drawn, rgba: rgba, ink: ink, mix: mix, behind: behind, light: light, over: over, seen: seen, share: share, solidify: solidify, areas: areas, ended: ended, enlarge: enlarge };
})();
