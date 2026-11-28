// Embroidered lettering drawn on a 2D canvas, deterministic (seeded).
// embroiderText(text, opts) -> { color, height }
//   color : RGBA canvas — satin-stitch fill, a darker satin border at a different angle, thread sheen, soft shadow
//   height: grayscale canvas — puffy relief + thread grain, for a three.js bumpMap
// opts: font (CSS font with {fs} placeholder), size, maxW, w, h, fill, border, borderW, edge, edgeW, pitch, angle, borderAngle,
//       shadow (bool), light2D (bake top-left light into the colour, for flat HTML use), seed

export function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function hexRgb(h) { const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; }
const mk = (w, h) => { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; };

function satin(w, h, base, angleDeg, pitch, r) {
  const c = mk(w, h), g = c.getContext("2d"), [R, G, B] = hexRgb(base);
  g.fillStyle = `rgb(${R * 0.62 | 0},${G * 0.62 | 0},${B * 0.62 | 0})`; g.fillRect(0, 0, w, h);
  const a = (angleDeg * Math.PI) / 180, dx = Math.cos(a), dy = Math.sin(a), nx = -dy, ny = dx;
  const L = Math.hypot(w, h);
  g.lineCap = "round";
  const sh = (k) => `rgb(${Math.min(255, R * k) | 0},${Math.min(255, G * k) | 0},${Math.min(255, B * k) | 0})`;
  for (let s = -L; s < L; s += pitch) {
    const k = 0.86 + r() * 0.3, cx = w / 2 + nx * s, cy = h / 2 + ny * s;
    // threads are broken into stitch lengths so the satin reads as many threads, not stripes
    let t = -L + r() * 14;
    while (t < L) {
      const len = 22 + r() * 26, x0 = cx + dx * t, y0 = cy + dy * t, x1 = cx + dx * (t + len), y1 = cy + dy * (t + len);
      // a round thread: body, then a narrow highlight along its upper side
      g.strokeStyle = sh(k * 0.9); g.lineWidth = pitch * 0.92;
      g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke();
      const ox = -nx * pitch * 0.17, oy = -ny * pitch * 0.17;
      g.strokeStyle = sh(k * 1.32 + 0.12); g.lineWidth = pitch * 0.34;
      g.beginPath(); g.moveTo(x0 + ox + dx * 3, y0 + oy + dy * 3); g.lineTo(x1 + ox - dx * 3, y1 + oy - dy * 3); g.stroke();
      t += len + 1.6;
    }
  }
  // sheen band across the threads
  const sg = g.createLinearGradient(0, 0, w, h);
  sg.addColorStop(0.0, "rgba(255,255,255,0)"); sg.addColorStop(0.42, "rgba(255,255,255,0.10)");
  sg.addColorStop(0.5, "rgba(255,255,255,0.22)"); sg.addColorStop(0.58, "rgba(255,255,255,0.10)"); sg.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = sg; g.fillRect(0, 0, w, h);
  return c;
}

export function embroiderText(text, o = {}) {
  const w = o.w || 1024, h = o.h || 256, r = mulberry32(o.seed || 7);
  const fill = o.fill || "#2a3366", border = o.border || "#151a33", bw = o.borderW || 7;
  let fs = o.size || 150;
  const probe = mk(8, 8).getContext("2d");
  const font = (n) => o.font.replace("{fs}", n);
  probe.font = font(fs);
  while (probe.measureText(text).width + bw * 2 > (o.maxW || w - 80) && fs > 40) { fs -= 3; probe.font = font(fs); }
  const cx = w / 2, cy = h / 2 + fs * 0.03;
  const shape = (strokeW) => {
    const c = mk(w, h), g = c.getContext("2d");
    g.font = font(fs); g.textAlign = "center"; g.textBaseline = "middle";
    g.fillStyle = "#fff"; g.strokeStyle = "#fff"; g.lineJoin = "round"; g.lineWidth = strokeW;
    if (strokeW > 0) g.strokeText(text, cx, cy);
    g.fillText(text, cx, cy);
    return c;
  };
  const ew = o.edgeW ?? 0, edge = o.edge && ew > 0 ? shape(bw * 2 + ew * 2) : null;
  const outer = shape(bw * 2), inner = shape(0);
  const clipTo = (src, mask) => { const g = src.getContext("2d"); g.globalCompositeOperation = "destination-in"; g.drawImage(mask, 0, 0); g.globalCompositeOperation = "source-over"; return src; };

  const P = o.pitch || 4.2;
  const edgeL = edge ? clipTo(satin(w, h, o.edge, (o.borderAngle ?? -62) + 90, P * 0.8, r), edge) : null;
  const borderL = clipTo(satin(w, h, border, o.borderAngle ?? -62, P * 0.76, r), outer);
  const fillL = clipTo(satin(w, h, fill, o.angle ?? 32, P, r), inner);
  const top = edge || outer;

  const color = mk(w, h), cg = color.getContext("2d");
  if (o.shadow !== false) {
    cg.filter = "blur(6px)"; cg.globalAlpha = 0.5; cg.drawImage(top, 4, 9);
    cg.globalCompositeOperation = "source-in"; cg.filter = "none"; cg.globalAlpha = 1;
    cg.fillStyle = "rgb(40,28,12)"; cg.fillRect(0, 0, w, h);
    cg.globalCompositeOperation = "source-over";
  }
  if (edgeL) cg.drawImage(edgeL, 0, 0);
  cg.drawImage(borderL, 0, 0);
  cg.drawImage(fillL, 0, 0);

  // height: puffy relief (blurred masks) + thread grain
  const height = mk(w, h), hg = height.getContext("2d");
  hg.fillStyle = "#000"; hg.fillRect(0, 0, w, h);
  if (edge) { hg.filter = "blur(4px)"; hg.globalAlpha = 0.6; hg.drawImage(edge, 0, 0); }
  hg.filter = "blur(5px)"; hg.globalAlpha = 0.75; hg.drawImage(outer, 0, 0);
  hg.filter = "blur(3px)"; hg.globalAlpha = 0.6; hg.drawImage(inner, 0, 0);
  hg.filter = "none"; hg.globalAlpha = 0.35; hg.globalCompositeOperation = "multiply";
  hg.drawImage(fillL, 0, 0); hg.drawImage(borderL, 0, 0); if (edgeL) hg.drawImage(edgeL, 0, 0);
  hg.globalCompositeOperation = "source-over"; hg.globalAlpha = 1;

  if (o.light2D) bakeLight(color, height, o.light2D === true ? 0.9 : o.light2D);
  return { color, height, fontSize: fs };
}

// For flat (HTML) use: shade the colour from the height map as if lit from the top left.
function bakeLight(color, height, k) {
  const w = color.width, h = color.height;
  const C = color.getContext("2d").getImageData(0, 0, w, h), Hd = height.getContext("2d").getImageData(0, 0, w, h).data, d = C.data;
  for (let y = 2; y < h - 2; y++) for (let x = 2; x < w - 2; x++) {
    const i = (y * w + x) * 4; if (d[i + 3] < 8) continue;
    const a = Hd[((y - 2) * w + (x - 2)) * 4], b = Hd[((y + 2) * w + (x + 2)) * 4];
    const s = 1 + ((a - b) / 255) * k * 1.6;
    d[i] = Math.max(0, Math.min(255, d[i] * s)); d[i + 1] = Math.max(0, Math.min(255, d[i + 1] * s)); d[i + 2] = Math.max(0, Math.min(255, d[i + 2] * s));
  }
  color.getContext("2d").putImageData(C, 0, 0);
}

// ---------------------------------------------------------------- B: name-tag patch
// embroiderTag(text, opts) -> { color, height } : the A lettering sewn onto a rounded twill patch with a cream overlock edge.
// opts: everything embroiderText takes, plus base (fabric colour), overlock (edge colour), rim (thin line outside the edge),
//       ringW (overlock width px), padX (fabric margin either side of the text), tagH (patch height px), run (running-stitch colour)
function pillPath(g, x, y, w, h) {
  const r = h / 2;
  g.beginPath(); g.moveTo(x + r, y); g.lineTo(x + w - r, y); g.arc(x + w - r, y + r, r, -Math.PI / 2, Math.PI / 2);
  g.lineTo(x + r, y + h); g.arc(x + r, y + r, r, Math.PI / 2, (Math.PI * 3) / 2); g.closePath();
}
// points along a pill outline with outward normals, every `step` px
function pillPoints(x, y, w, h, step) {
  const r = h / 2, pts = [], straight = w - h, per = 2 * straight + 2 * Math.PI * r;
  for (let s = 0; s < per; s += step) {
    let px, py, nx, ny;
    if (s < straight) { px = x + r + s; py = y; nx = 0; ny = -1; }
    else if (s < straight + Math.PI * r) { const a = -Math.PI / 2 + (s - straight) / r; px = x + w - r + Math.cos(a) * r; py = y + r + Math.sin(a) * r; nx = Math.cos(a); ny = Math.sin(a); }
    else if (s < 2 * straight + Math.PI * r) { px = x + w - r - (s - straight - Math.PI * r); py = y + h; nx = 0; ny = 1; }
    else { const a = Math.PI / 2 + (s - 2 * straight - Math.PI * r) / r; px = x + r + Math.cos(a) * r; py = y + r + Math.sin(a) * r; nx = Math.cos(a); ny = Math.sin(a); }
    pts.push([px, py, nx, ny]);
  }
  return pts;
}
function twill(w, h, base, r) {
  const c = mk(w, h), g = c.getContext("2d"), [R, G, B] = hexRgb(base);
  g.fillStyle = base; g.fillRect(0, 0, w, h);
  const sh = (k, a) => `rgba(${Math.min(255, R * k) | 0},${Math.min(255, G * k) | 0},${Math.min(255, B * k) | 0},${a})`;
  // diagonal twill ribs, then a faint cross weave
  for (let s = -h; s < w + h; s += 4.2) {
    const k = 0.84 + r() * 0.12;
    g.strokeStyle = sh(k, 0.55); g.lineWidth = 2.2; g.beginPath(); g.moveTo(s, 0); g.lineTo(s - h * 0.62, h); g.stroke();
    g.strokeStyle = sh(1.16, 0.35); g.lineWidth = 0.9; g.beginPath(); g.moveTo(s + 1.6, 0); g.lineTo(s + 1.6 - h * 0.62, h); g.stroke();
  }
  for (let y = 0; y < h; y += 3) { g.fillStyle = sh(r() > 0.5 ? 1.08 : 0.92, 0.12); g.fillRect(0, y, w, 1); }
  return c;
}

export function embroiderTag(text, o = {}) {
  const w = o.w || 1080, h = o.h || 288, r = mulberry32((o.seed || 7) * 31 + 5);
  const tagH = o.tagH || Math.round(h * 0.8), ringW = o.ringW || 20, padX = o.padX ?? 70;
  // lettering first (it decides how wide the patch has to be)
  const t = embroiderText(text, { ...o, w, h, shadow: false, light2D: false });
  const probe = mk(8, 8).getContext("2d"); probe.font = o.font.replace("{fs}", t.fontSize);
  const textW = probe.measureText(text).width + (o.borderW || 7) * 2 + (o.edgeW || 0) * 2;
  const tagW = Math.min(w - 24, Math.max(tagH * 1.6, textW + padX * 2));
  const x = (w - tagW) / 2, y = (h - tagH) / 2;

  const mask = (inset) => { const c = mk(w, h), g = c.getContext("2d"); g.fillStyle = "#fff"; pillPath(g, x + inset, y + inset, tagW - inset * 2, tagH - inset * 2); g.fill(); return c; };
  const outerM = mask(0), innerM = mask(ringW);
  const clipTo = (src, m) => { const g = src.getContext("2d"); g.globalCompositeOperation = "destination-in"; g.drawImage(m, 0, 0); g.globalCompositeOperation = "source-over"; return src; };

  // fabric
  const fabric = clipTo(twill(w, h, o.base || "#e3ad3f", r), innerM);
  // running stitch just inside the overlock
  const run = mk(w, h), rg = run.getContext("2d");
  rg.strokeStyle = o.run || "#1d2347"; rg.lineWidth = 3.4; rg.lineCap = "round"; rg.setLineDash([13, 9]);
  pillPath(rg, x + ringW + 13, y + ringW + 13, tagW - (ringW + 13) * 2, tagH - (ringW + 13) * 2); rg.stroke();
  // overlock: dense short wraps across the edge, each a round thread with a highlight
  const ov = mk(w, h), og = ov.getContext("2d"), [OR, OG, OB] = hexRgb(o.overlock || "#f6eddb");
  og.lineCap = "round";
  for (const [px, py, nx, ny] of pillPoints(x + ringW / 2, y + ringW / 2, tagW - ringW, tagH - ringW, 3.1)) {
    const k = 0.84 + r() * 0.2, tilt = 0.32, ex = nx + -ny * tilt, ey = ny + nx * tilt, L = ringW * (0.56 + r() * 0.06);
    og.strokeStyle = `rgb(${OR * k * 0.9 | 0},${OG * k * 0.9 | 0},${OB * k * 0.9 | 0})`; og.lineWidth = 3.2;
    og.beginPath(); og.moveTo(px - ex * L, py - ey * L); og.lineTo(px + ex * L, py + ey * L); og.stroke();
    og.strokeStyle = `rgba(255,255,250,${0.55 + r() * 0.3})`; og.lineWidth = 1.1;
    og.beginPath(); og.moveTo(px - ex * L * 0.7 - ny * 0.8, py - ey * L * 0.7 + nx * 0.8); og.lineTo(px + ex * L * 0.7 - ny * 0.8, py + ey * L * 0.7 + nx * 0.8); og.stroke();
  }
  // thin dark rim where the overlock meets the cloth
  const rim = mk(w, h), mg = rim.getContext("2d");
  mg.strokeStyle = o.rim || "#1a1f3d"; mg.lineWidth = 2.6; pillPath(mg, x + 1.3, y + 1.3, tagW - 2.6, tagH - 2.6); mg.stroke();

  const color = mk(w, h), cg = color.getContext("2d");
  if (o.shadow !== false) {
    cg.filter = "blur(7px)"; cg.globalAlpha = 0.5; cg.drawImage(outerM, 5, 10);
    cg.globalCompositeOperation = "source-in"; cg.filter = "none"; cg.globalAlpha = 1;
    cg.fillStyle = "rgb(40,28,12)"; cg.fillRect(0, 0, w, h); cg.globalCompositeOperation = "source-over";
  }
  // a soft drop under the lettering so it sits on top of the fabric
  const ts = mk(w, h), tg = ts.getContext("2d");
  tg.filter = "blur(4px)"; tg.globalAlpha = 0.45; tg.drawImage(t.color, 3, 6); tg.globalCompositeOperation = "source-in";
  tg.filter = "none"; tg.globalAlpha = 1; tg.fillStyle = "rgb(60,36,8)"; tg.fillRect(0, 0, w, h);
  cg.drawImage(fabric, 0, 0); cg.drawImage(run, 0, 0); cg.drawImage(ov, 0, 0); cg.drawImage(rim, 0, 0);
  cg.drawImage(ts, 0, 0); cg.drawImage(t.color, 0, 0);

  // height: fabric plateau, a raised overlock roll, the puffy lettering on top
  const height = mk(w, h), hg = height.getContext("2d");
  hg.fillStyle = "#000"; hg.fillRect(0, 0, w, h);
  hg.filter = "blur(4px)"; hg.globalAlpha = 0.38; hg.drawImage(outerM, 0, 0);
  hg.filter = "none"; hg.globalAlpha = 0.2; hg.globalCompositeOperation = "multiply"; hg.drawImage(fabric, 0, 0);
  hg.globalCompositeOperation = "lighten"; hg.globalAlpha = 1;
  hg.filter = "blur(2px)"; hg.drawImage(ov, 0, 0); hg.filter = "none";
  hg.drawImage(t.height, 0, 0);
  hg.globalCompositeOperation = "source-over";

  if (o.light2D) bakeLight(color, height, o.light2D === true ? 0.9 : o.light2D);
  return { color, height, fontSize: t.fontSize, tagW, tagH };
}
