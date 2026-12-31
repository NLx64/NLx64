#!/usr/bin/env node
'use strict';

/* Projects the site's 3D Urahara into src/data/hero_scene.json.

     node tools/export_hero.js --site ../nlx64.github.io

   Run it by hand after the figure or the camera changes, then commit the JSON.
   The scheduled build only reads that file and stays Python standard library.

   The figure is split into layers, each with an opaque fill, so a layer can
   move without opening gaps in the one behind. LAYERS is the order in which
   they hide each other here. src/renderers/hero.py has its own paint order: the
   sword arm goes under the head, or its shoulder would cover the hat. Visibility
   is solved once, at rest. The other wind poses follow the same points of the
   cloth, so every pose has the same path commands and CSS can interpolate. */

const { writeFileSync } = require('node:fs');
const { join, resolve } = require('node:path');
const { parseArgs } = require('node:util');

const { values: opt } = parseArgs({
  options: { site: { type: 'string' }, out: { type: 'string' }, detail: { type: 'string' } },
});
if (!opt.site) {
  console.error('Usage: node tools/export_hero.js --site PATH_TO_nlx64.github.io [--out FILE] [--detail N]');
  process.exit(1);
}
const G = require(resolve(opt.site, 'assets/js/world/geometry.js'));
const Home = require(resolve(opt.site, 'assets/js/world/home.js'));

const W = 840, H = 900, S = 2, NEAR = 0.04, POSES = 4;
const DETAIL = Number(opt.detail || 0.72), PULL = 0.16;
const EYE = [0.55, 0.5, 2.3], TARGET = [0, 0.9, 0], FOV = 47, SHIFT = [-0.22, -0.02];
const WIND = [0.075, 0.022, 0.06];

const LAYERS = ['floor', 'legs', 'coat', 'head', 'hat', 'sleeve', 'hand', 'cane', 'steel', 'hilt'];
const WINDY = new Set(['coat', 'sleeve']);
const LAYER_OF = {
  floor: 'floor', trouser: 'legs', ankle: 'legs', foot: 'legs', sole: 'legs', tooth: 'legs', haori: 'coat', diamond: 'coat',
  collar: 'head', head: 'head', neck: 'head', lock: 'head', hat: 'hat', stripe: 'hat', 'sleeve-left': 'sleeve',
  forearm: 'hand', palm: 'hand', finger: 'hand', thumb: 'hand', scabbard: 'cane', steel: 'steel',
};

const view = Home.camera([...EYE, ...TARGET, FOV, ...SHIFT, 0], W / H, 0.03, 40, { tall: true });
const { look: m, proj: q, eye } = view;
const sight = p => [0, 1, 2].map(i => m[i] * p[0] + m[4 + i] * p[1] + m[8 + i] * p[2] + m[12 + i]);
const flat = v => [((q[0] * v[0] + q[8] * v[2]) / -v[2] + 1) / 2 * W, (1 - (q[5] * v[1] + q[9] * v[2]) / -v[2]) / 2 * H, -1 / v[2]];

function blow(p, sway, pose) {
  if (!sway) return p;
  const a = p[0] * 3.1 + p[1] * 4.3 + p[2] * 1.7, t = 2 * Math.PI * pose / POSES;
  return G.add(p, WIND, sway * (0.78 * Math.sin(a - t) + 0.22 * Math.sin(a * 1.9 - t + 1)));
}

// ---- parts ---------------------------------------------------------------
const move = G.mul(G.CANE_AXIS, PULL), mouth = G.caneAt(0.76);
const parts = [
  { part: G.shop(DETAIL), by: [0, 0, 0] },
  { part: G.figure(DETAIL), by: [0, 0, 0] },
  { part: G.steel(), by: move },
  { part: G.hilt(DETAIL), by: move },
];
const meshes = [], lines = [];
for (const { part, by } of parts) {
  const own = [];
  for (const mesh of part.meshes) {
    const layer = part.group === 'hilt' ? 'hilt' : LAYER_OF[mesh.name];
    if (!layer) throw new Error(`No layer for mesh ${mesh.name}`);
    const pos = [];
    for (let i = 0; i < mesh.sway.length; i++) pos.push(G.add([mesh.pos[i * 3], mesh.pos[i * 3 + 1], mesh.pos[i * 3 + 2]], by));
    const entry = { mesh, layer, pos, by };
    meshes.push(entry);
    own.push(entry);
  }
  // Strokes do not say which mesh they belong to, the nearest vertex does
  for (const line of part.lines) {
    const points = line.points.map(p => G.add(p, by)), mid = points[points.length >> 1];
    let best = Infinity, layer = part.group === 'shop' ? 'floor' : own[0].layer;
    if (part.group === 'figure') for (const e of own) for (const p of e.pos) {
      const d = (p[0] - mid[0]) ** 2 + (p[1] - mid[1]) ** 2 + (p[2] - mid[2]) ** 2;
      if (d < best) { best = d; layer = e.layer; }
    }
    lines.push({ line, points, layer });
  }
}

// ---- depth, layer by layer -----------------------------------------------
const RW = W * S, RH = H * S, depth = new Float32Array(RW * RH), owner = new Int32Array(RW * RH).fill(-1);
const triangles = [];

function fill(entry) {
  const { mesh, pos } = entry, v = pos.map((p, i) => sight(blow(p, mesh.sway[i], 0)));
  for (let i = 0; i < mesh.idx.length; i += 3) {
    const ids = [mesh.idx[i], mesh.idx[i + 1], mesh.idx[i + 2]], t = ids.map(k => v[k]);
    if (t.some(p => p[2] > -NEAR)) continue;
    const [a, b, c] = t.map(flat), id = triangles.length;
    const area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
    if (!area) continue;
    triangles.push({ entry, ids });
    const x0 = Math.max(0, Math.ceil(Math.min(a[0], b[0], c[0]) * S - 0.5)), x1 = Math.min(RW - 1, Math.floor(Math.max(a[0], b[0], c[0]) * S - 0.5));
    const y0 = Math.max(0, Math.ceil(Math.min(a[1], b[1], c[1]) * S - 0.5)), y1 = Math.min(RH - 1, Math.floor(Math.max(a[1], b[1], c[1]) * S - 0.5));
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      const px = (x + 0.5) / S, py = (y + 0.5) / S;
      const u = ((b[0] - px) * (c[1] - py) - (b[1] - py) * (c[0] - px)) / area, w = ((c[0] - px) * (a[1] - py) - (c[1] - py) * (a[0] - px)) / area, r = 1 - u - w;
      if (u < -1e-6 || w < -1e-6 || r < -1e-6) continue;
      const z = u * a[2] + w * b[2] + r * c[2], k = y * RW + x;
      if (z >= depth[k]) { depth[k] = z; owner[k] = id; }
    }
  }
}

// The hem diamonds float a little above the cloth. Past a fold or the edge of the
// coat there is no cloth right under them, and the cloth shows instead. So does
// it where only a sliver of a diamond would peek round the fold.
function sew(diamonds) {
  const cloth = depth.slice(), clothOwner = owner.slice(), seen = new Map();
  const of = k => (owner[k] === clothOwner[k] ? null : triangles[owner[k]].entry);
  const restore = k => { depth[k] = cloth[k]; owner[k] = clothOwner[k]; };
  diamonds.forEach(fill);
  for (let k = 0; k < owner.length; k++) {
    const e = of(k);
    if (!e) continue;
    if (!cloth[k] || Math.abs(1 / cloth[k] - 1 / depth[k]) > 0.02) restore(k); else seen.set(e, (seen.get(e) || 0) + 1);
  }
  const most = Math.max(...seen.values());
  for (let k = 0; k < owner.length; k++) { const e = of(k); if (e && seen.get(e) < most * 0.3) restore(k); }
}

const behind = (x, y) => Math.min(depth[y * RW + x], depth[y * RW + Math.min(RW - 1, x + 2)], depth[y * RW + Math.max(0, x - 2)], depth[Math.min(RH - 1, y + 2) * RW + x], depth[Math.max(0, y - 2) * RW + x]);

// ---- strokes that remember their material point --------------------------
// A material point is a list of [position, sway, weight]
const evalAt = (ref, pose) => {
  const p = [0, 0, 0];
  for (const [at, sway, k] of ref) { const b = blow(at, sway, pose); for (let i = 0; i < 3; i++) p[i] += b[i] * k; }
  return flat(sight(p));
};
const between = (a, b, t) => [...a.map(([p, s, k]) => [p, s, k * (1 - t)]), ...b.map(([p, s, k]) => [p, s, k * t])];

function simplify(points, tolerance) {
  const keep = new Uint8Array(points.length), stack = [[0, points.length - 1]];
  keep[0] = keep[points.length - 1] = 1;
  while (stack.length) {
    const [a, b] = stack.pop(), [ax, ay] = points[a], dx = points[b][0] - ax, dy = points[b][1] - ay, l = Math.hypot(dx, dy);
    let far = tolerance, at = 0;
    for (let i = a + 1; i < b; i++) {
      const px = points[i][0] - ax, py = points[i][1] - ay, d = l ? Math.abs(px * dy - py * dx) / l : Math.hypot(px, py);
      if (d > far) { far = d; at = i; }
    }
    if (at) { keep[at] = 1; stack.push([a, at], [at, b]); }
  }
  return points.map((_, i) => i).filter(i => keep[i]);
}

// Relative coordinates in fifths of a pixel, one command per run
function encode(points, close) {
  const r = points.map(p => [Math.round(p[0] * 5), Math.round(p[1] * 5)]);
  let d = 'M' + r[0][0] + (r[0][1] < 0 ? '' : ' ') + r[0][1] + 'l', last = r[0];
  r.slice(1).forEach((p, i) => {
    const x = p[0] - last[0], y = p[1] - last[1];
    d += (i && x >= 0 ? ' ' : '') + x + (y < 0 ? '' : ' ') + y;
    last = p;
  });
  return d + (close ? 'z' : '');
}

const smooth = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };

function collect(layer) {
  const groups = new Map(), windy = WINDY.has(layer), poses = windy ? POSES : 1;

  function emit(run, role, coat, width, alpha, theme) {
    const pts = run.map(r => r.at);
    let long = 0;
    for (let i = 1; i < pts.length; i++) long += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    if (long < (role === 'hatch' ? 5 : 2.4)) return;
    const keep = simplify(pts, role === 'hatch' ? 0.42 : 0.24);
    if (keep.length < 2) return;
    const step = role === 'hatch' ? 0.3 : 0.4, w = +(Math.max(1, Math.round(width / step)) * step).toFixed(1), a = +(Math.max(1, Math.round(alpha * 4)) / 4).toFixed(2);
    const key = [role, coat, w, a, theme].join('|');
    if (!groups.has(key)) groups.set(key, Array.from({ length: poses }, () => []));
    for (let pose = 0; pose < poses; pose++) groups.get(key)[pose].push(encode(keep.map(i => (pose ? evalAt(run[i].ref, pose) : pts[i])), false));
  }

  function trace(refs, widths, role, coat, theme) {
    let run = [], held = 0, tone = 0, sum = 0;
    const flush = () => { if (run.length > 1 && tone > 0.1) emit(run, role, coat, sum / run.length, tone, theme); run = []; sum = 0; };
    for (let i = 0; i < refs.length - 1; i++) {
      const a = refs[i], b = refs[i + 1], va = sight(a.p), vb = sight(b.p);
      if (va[2] > -NEAR && vb[2] > -NEAR) { flush(); continue; }
      let t0 = 0, t1 = 1;
      if (va[2] > -NEAR) t0 = (-NEAR - va[2]) / (vb[2] - va[2]);
      if (vb[2] > -NEAR) t1 = (-NEAR - va[2]) / (vb[2] - va[2]);
      const mix3 = t => va.map((v, k) => v + (vb[k] - v) * t), p = flat(mix3(t0)), r = flat(mix3(t1));
      const steps = Math.min(1200, Math.max(1, Math.ceil(Math.hypot(p[0] - r[0], p[1] - r[1]) / 1.5)));
      for (let k = i ? 1 : 0; k <= steps; k++) {
        const s = k / steps, x = p[0] + (r[0] - p[0]) * s, y = p[1] + (r[1] - p[1]) * s, z = p[2] + (r[2] - p[2]) * s, w = widths[i] + (widths[i + 1] - widths[i]) * s;
        const inside = x >= -30 && y >= -10 && x <= W + 10 && y <= H + 10, c = Math.min(RW - 1, Math.max(0, Math.floor(x * S))), e = Math.min(RH - 1, Math.max(0, Math.floor(y * S)));
        if (!inside || w < 0.12 || z * 1.0045 + 1e-6 < behind(c, e)) { flush(); continue; }
        const alpha = layer === 'floor' ? 1 - smooth(2.6, 8.5, 1 / z) : 1;
        if (run.length && (Math.abs(w - held) > 0.5 || Math.abs(alpha - tone) > 0.2)) { const end = run[run.length - 1]; flush(); run.push(end); sum = w; }
        if (run.length < 2) { held = w; tone = alpha; }
        run.push({ at: [x, y], ref: between(a.ref, b.ref, t0 + (t1 - t0) * s) });
        sum += w;
      }
    }
    flush();
  }

  for (const { mesh, layer: own, pos } of meshes) {
    if (own !== layer || !mesh.contour) continue;
    const at = i => blow(pos[i], mesh.sway[i], 0), side = pos.map((_, i) => G.dot([mesh.nrm[i * 3], mesh.nrm[i * 3 + 1], mesh.nrm[i * 3 + 2]], G.sub(eye, at(i)))), links = new Map();
    for (let i = 0; i < mesh.idx.length; i += 3) {
      const ends = [];
      for (let k = 0; k < 3; k++) {
        const a = mesh.idx[i + k], b = mesh.idx[i + (k + 1) % 3];
        if (side[a] > 0 !== side[b] > 0) ends.push(a < b ? a + '_' + b : b + '_' + a);
      }
      if (ends.length === 2) for (const [e, f] of [ends, [ends[1], ends[0]]]) (links.get(e) || links.set(e, []).get(e)).push(f);
    }
    const point = key => {
      const [a, b] = key.split('_').map(Number), t = side[a] / (side[a] - side[b]);
      return { p: G.lerp(at(a), at(b), t), ref: [[pos[a], mesh.sway[a], 1 - t], [pos[b], mesh.sway[b], t]] };
    };
    const used = new Set(), starts = [...links.keys()].sort((a, b) => links.get(a).length - links.get(b).length);
    for (const start of starts) {
      if (used.has(start)) continue;
      const chain = [start];
      used.add(start);
      for (let next = start; (next = links.get(next).find(k => !used.has(k)));) { used.add(next); chain.push(next); }
      if (links.get(chain[chain.length - 1]).includes(start) && chain.length > 2) chain.push(start);
      if (chain.length > 1) trace(chain.map(point), chain.map(() => 2), 'outline', mesh.coat, '');
    }
  }

  const down = G.mul(G.CANE_AXIS, -1), limit = G.dot(down, mouth);
  for (const { line, points, layer: own } of lines) {
    if (own !== layer) continue;
    const role = ['line', 'line-2', 'line-3', 'signal', 'sage', 'slate', 'hatch', 'pulse'][line.role];
    const themes = role === 'hatch' && !line.coat ? ['dark', 'light'] : [''];
    for (const theme of themes) {
      const widths = line.widths.map(k => G.strokeWidth(line.role, k, theme !== 'light'));
      let refs = [], ws = [];
      const flush = () => { if (refs.length > 1) trace(refs, ws, role, line.coat, theme); refs = []; ws = []; };
      points.forEach((p, i) => {
        // The part of the blade still inside the cane
        if (layer === 'steel' && G.dot(p, down) > limit) { flush(); return; }
        const sway = line.sway ? line.sway[i] : 0;
        refs.push({ p: blow(p, sway, 0), ref: [[p, sway, 1]] });
        ws.push(widths[i]);
      });
      flush();
    }
  }
  return [...groups].sort(([a], [b]) => a.localeCompare(b)).map(([key, d]) => {
    const [role, coat, w, alpha, theme] = key.split('|');
    return { role, coat: Number(coat), w: Number(w), alpha: Number(alpha), ...(theme ? { theme } : {}), d: d.map(x => x.join('')) };
  });
}

// ---- filled tones, walked along pixel edges ------------------------------
function shapes(layer) {
  const windy = WINDY.has(layer), poses = windy ? POSES : 1, out = [];
  const tones = [...new Set(meshes.filter(e => e.layer === layer).map(e => e.mesh.fill))];
  const body = tones.length > 1 && !tones.includes('bg') ? tones.find(t => t !== 'light') : null;
  for (const tone of tones) {
    const is = (x, y) => {
      if (x < 0 || y < 0 || x >= RW || y >= RH) return false;
      const t = triangles[owner[y * RW + x]];
      return !!t && t.entry.layer === layer && (t.entry.mesh.fill === tone || tone === body);
    };
    const seen = new Set(), d = Array.from({ length: poses }, () => []);
    const drift = (x, y, pose) => {
      const t = triangles[owner[y * RW + x]], { mesh, pos } = t.entry, k = t.ids.map(i => [pos[i], mesh.sway[i], 1 / 3]);
      const a = evalAt(k, 0), b = evalAt(k, pose);
      return [b[0] - a[0], b[1] - a[1]];
    };
    for (let y = 0; y < RH; y++) for (let x = 0; x < RW; x++) {
      if (!is(x, y) || is(x, y - 1) || seen.has(y * (RW + 1) + x)) continue;
      const loop = [];
      let cx = x, cy = y, dir = 0;
      do {
        if (dir === 0) seen.add(cy * (RW + 1) + cx);
        const [dx, dy] = [[1, 0], [0, 1], [-1, 0], [0, -1]][dir], inside = [[cx, cy], [cx - 1, cy], [cx - 1, cy - 1], [cx, cy - 1]][dir];
        loop.push({ at: [(cx + dx / 2) / S, (cy + dy / 2) / S], cell: inside });
        cx += dx; cy += dy;
        const left = [[cx, cy - 1], [cx, cy], [cx - 1, cy], [cx - 1, cy - 1]][dir], right = [[cx, cy], [cx - 1, cy], [cx - 1, cy - 1], [cx, cy - 1]][dir];
        if (is(...left)) dir = (dir + 3) % 4; else if (!is(...right)) dir = (dir + 1) % 4;
      } while (cx !== x || cy !== y || dir !== 0);
      if (loop.length < 26) continue;
      const pts = loop.map(l => l.at), half = pts.length >> 1;
      const keep = [...simplify(pts.slice(0, half + 1), 0.5), ...simplify(pts.slice(half), 0.5).slice(1).map(i => i + half)];
      if (keep.length < 3) continue;
      for (let pose = 0; pose < poses; pose++) d[pose].push(encode(keep.map(i => {
        if (!pose) return pts[i];
        const [ox, oy] = drift(...loop[i].cell, pose);
        return [pts[i][0] + ox, pts[i][1] + oy];
      }), true));
    }
    if (d[0].length) out.push({ tone, d: d.map(x => x.join('')) });
  }
  return out.sort((a, b) => ['bg', 'coat', 'sage-wash', 'light'].indexOf(a.tone) - ['bg', 'coat', 'sage-wash', 'light'].indexOf(b.tone));
}

const layers = [];
for (const name of LAYERS) {
  const own = meshes.filter(e => e.layer === name), sewn = own.filter(e => e.mesh.name === 'diamond');
  own.filter(e => !sewn.includes(e)).forEach(fill);
  if (sewn.length) sew(sewn);
  layers.push({ name, fills: name === 'floor' ? [] : shapes(name), strokes: collect(name) });
}

const at = p => flat(sight(p)).slice(0, 2).map(v => +v.toFixed(1));
const scene = {
  size: [W, H],
  unit: 0.2,
  anchors: { mouth: at(mouth), grip: at(G.add(mouth, move)), tip: at(G.caneAt(0)), hat: at([0.008, 1.72, -0.012]) },
  layers,
};
const file = resolve(opt.out || join(__dirname, '../src/data/hero_scene.json'));
const json = JSON.stringify(scene, null, 1) + '\n';
writeFileSync(file, json);
for (const l of layers) console.log(l.name.padEnd(8), l.fills.reduce((n, f) => n + f.d.join('').length, 0), l.strokes.reduce((n, s) => n + s.d.join('').length, 0));
console.log(file, (json.length / 1024).toFixed(0) + ' KB', JSON.stringify(scene.anchors));
