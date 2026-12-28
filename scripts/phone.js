// Runs on a sheet of screens.py. A store mostly shows advertisements with a phone in them. This finds the phone that stands
// upright in such a picture and shows its screen alone, so that an own screen hangs beside a screen and not beside a poster.
// It goes by edges: when in doubt it leaves the picture whole and says so.

// "whole" when the picture is a screen itself, null when no phone is found, else where its screen lies, in parts of the picture.
function phoneIn(img) {
  "use strict";
  var W = 240, H = Math.round(W * img.naturalHeight / img.naturalWidth), EDGE = 16;
  if (H < W * 1.5) return null;
  var pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  pen.canvas.width = W; pen.canvas.height = H;
  pen.imageSmoothingQuality = "high"; pen.drawImage(img, 0, 0, W, H);
  var p = pen.getImageData(0, 0, W, H).data, x, y;
  function far(x1, y1, x2, y2) {
    var a = 4 * (y1 * W + x1), b = 4 * (y2 * W + x2);
    return Math.max(Math.abs(p[a] - p[b]), Math.abs(p[a + 1] - p[b + 1]), Math.abs(p[a + 2] - p[b + 2]));
  }

  // A clock on the left and a battery on the right in one low line at the very top: this is a screen already.
  function marks(from, to) {
    var first = -1, last = -9;
    for (var y = 1; y < H * 0.06; y++) {
      for (var x = from; x < to && far(x - 1, y, x + 1, y) <= 48; x++);
      if (x >= to) continue;
      if (first < 0) first = y; else if (y - last > 2) break;
      last = y;
    }
    return first < 0 || last - first >= H * 0.026 ? null : [first, last];
  }
  var clock = marks(14, W * 0.25 | 0), battery = marks(W * 0.78 | 0, W - 14);
  if (clock && battery && clock[0] <= battery[1] + 2 && battery[0] <= clock[1] + 2 && clock[1] < H * 0.055) return "whole";

  // The longest upright edge in each column, small breaks allowed.
  var upright = [];
  for (x = 3; x < W - 3; x++) {
    var first = -1, last = -9, best = [0, 0];
    for (y = 0; y < H; y++) if (far(x - 1, y, x + 1, y) > EDGE) {
      if (first < 0 || y - last > 3) first = y;
      last = y;
      if (last - first > best[1] - best[0]) best = [first, last];
    }
    upright[x] = best;
  }
  function side(x, y) { return far(x - 1, y, x + 1, y) > EDGE || far(x - 2, y, x, y) > EDGE || far(x, y, x + 2, y) > EDGE; }
  function level(y, l, r) {
    var hits = 0, all = 0;
    for (var x = Math.round(l + (r - l) * 0.2); x < r - (r - l) * 0.2; x++) { all++; if (far(x, y - 1, x, Math.min(H - 1, y + 1)) > EDGE) hits++; }
    return hits > all * 0.8;
  }

  // A phone is the widest pair of such edges, as far from the left as from the right, with a level edge above their round corners.
  var phone = null;
  for (var l = 4; l < W * 0.36; l++) {
    var a = upright[l];
    if (a[1] - a[0] < H * 0.3) continue;
    for (var r = W - 4; r > W * 0.6; r--) {
      var b = upright[r], w = r - l, start = Math.max(a[0], b[0]);
      if (b[1] - b[0] < H * 0.3 || w < W * 0.5 || (phone && w <= phone.w) || Math.abs(l + r - W) > W * 0.14
          || Math.min(a[1], b[1]) - start < H * 0.25) continue;
      // Something may lie over the sides, so go on upward as long as both come back.
      var near = Math.round(w * 0.15), both = [], sum = 0, top = -1;
      for (y = Math.min(H - 1, start + near); y > 1 && start - y < w * 0.35; y--) {
        both[y] = side(l, y) && side(r, y) ? 1 : 0;
        sum += both[y] - (both[y + near] || 0);
        if (y < start && both[y] && sum >= near * 0.8) start = y;
      }
      for (y = Math.max(2, Math.round(start - w * 0.2)); y <= start - w * 0.05 && top < 0; y++) if (level(y, l, r)) top = y;
      if (top > 0) phone = { l: l, r: r, w: w, top: top, end: Math.max(a[1], b[1]) };
    }
  }
  if (!phone) return null;

  // Its frame ends where the picture changes at one distance from the side in many rows.
  function frame(from, step) {
    var seen = [], rows = 0, at = 0, most = 0, wide = phone.w * 0.075;
    for (y = Math.round(phone.top + phone.w * 0.25); y < phone.end - 4; y += 2) {
      rows++;
      for (var n = 1; n < wide; n++) if (far(from + step * 2, y, from + step * (2 + n), y) > 40) { seen[n] = (seen[n] || 0) + 1; break; }
    }
    for (n = 1; n < wide; n++) {
      var here = (seen[n - 1] || 0) + (seen[n] || 0) + (seen[n + 1] || 0);
      if (here > most) { most = here; at = n; }
    }
    return most > rows * 0.3 ? at + 2 : 0;
  }
  var left = frame(phone.l, 1), right = frame(phone.r, -1);
  var inset = Math.min(left || right, right || left) || Math.round(phone.w * 0.03), wide = phone.w - 2 * inset;
  var from = phone.top + inset, to = Math.min(H, from + wide * 2.17);
  // Where the lower end of the phone can be seen, its screen ends above it.
  for (y = Math.min(H - 3, Math.round(phone.end + phone.w * 0.2)); y > phone.end; y--) {
    if (y - phone.top > phone.w * 1.85 && level(y, phone.l, phone.r)) { to = y - inset; break; }
  }
  return { x: (phone.l + inset) / W, y: from / H, w: wide / W, h: (to - from) / H };
}

// Cuts the pictures that carry a number and tells the tool which were cut, which were a screen already and which were neither.
Promise.all(Array.from(document.querySelectorAll(".shot"), function (img) { return img.decode().catch(function () {}); })).then(function () {
  var found = {};
  document.querySelectorAll(".shot[data-number]").forEach(function (img) {
    var box = phoneIn(img), w = img.naturalWidth, h = img.naturalHeight;
    found[img.dataset.number] = box === "whole" ? box : box ? "cut" : "none";
    if (!box || box === "whole") return;
    var cut = document.createElement("canvas");
    cut.className = img.className; cut.width = Math.round(box.w * w); cut.height = Math.round(box.h * h);
    cut.getContext("2d").drawImage(img, box.x * w, box.y * h, cut.width, cut.height, 0, 0, cut.width, cut.height);
    img.replaceWith(cut);
  });
  return found;
}, function () { return {}; }).then(function (found) {
  if (location.protocol === "http:") fetch(location.pathname + "/report", { method: "POST", body: JSON.stringify({ pictures: found }) });
});
