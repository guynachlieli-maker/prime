// Turns the raw OpenStreetMap download (data/raw/) into data/city.json, the one
// file the game loads. All positions become whole decimeters from the Azrieli
// towers: x grows to the east, z grows to the south.
//
//   node tools/build-city.mjs
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';

const RAW = new URL('../data/raw/', import.meta.url);
const FLOOR = 3.5;
const AREA = { south: 32.055, west: 34.755, north: 32.095, east: 34.808 };

// ---------- read, and drop objects that two neighbouring parts both hold
const objects = new Map();
let coastWays = [];
for (const f of readdirSync(RAW)) {
  const { elements } = JSON.parse(gunzipSync(readFileSync(new URL(f, RAW))));
  if (f.startsWith('coast')) { coastWays = elements; continue; }
  for (const e of elements) objects.set(e.type + e.id, e);
}
const all = [...objects.values()].sort((a, b) => a.id - b.id);

// ---------- degrees to meters, with the origin in the middle of the three towers
const TOWERS = JSON.parse(readFileSync(new URL('./landmarks.json', import.meta.url)));
const find = ref => objects.get(ref) ?? (() => { throw new Error(`Landmark ${ref} is not in the map data`); })();
const middle = g => {
  const pts = g.slice(0, -1);
  return pts.reduce((a, p) => [a[0] + p.lat / pts.length, a[1] + p.lon / pts.length], [0, 0]);
};
const centers = TOWERS.towers.map(t => middle(find(t.ref).geometry));
const lat0 = centers.reduce((s, c) => s + c[0], 0) / centers.length;
const lon0 = centers.reduce((s, c) => s + c[1], 0) / centers.length;
const phi = lat0 * Math.PI / 180;
const M_LAT = 111132.92 - 559.82 * Math.cos(2 * phi) + 1.175 * Math.cos(4 * phi);
const M_LON = 111412.84 * Math.cos(phi) - 93.5 * Math.cos(3 * phi);
const xz = p => [(p.lon - lon0) * M_LON, -(p.lat - lat0) * M_LAT];
const min = xz({ lat: AREA.north, lon: AREA.west }), max = xz({ lat: AREA.south, lon: AREA.east });

// ---------- small geometry helpers
const area = r => { let s = 0; for (let i = 0, j = r.length - 1; i < r.length; j = i++) s += r[j][0] * r[i][1] - r[i][0] * r[j][1]; return s / 2; };
const centroid = r => {
  let x = 0, z = 0; const a = area(r), o = r[0];
  if (Math.abs(a) < 0.01) return o;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
    const ax = r[j][0] - o[0], az = r[j][1] - o[1], bx = r[i][0] - o[0], bz = r[i][1] - o[1], c = ax * bz - bx * az;
    x += (ax + bx) * c; z += (az + bz) * c;
  }
  return [o[0] + x / (6 * a), o[1] + z / (6 * a)];
};
const inRing = (x, z, r) => {
  let c = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++)
    if ((r[i][1] > z) !== (r[j][1] > z) && x < (r[j][0] - r[i][0]) * (z - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) c = !c;
  return c;
};
const inside = (x, z, s) => inRing(x, z, s.ring) && !s.holes.some(h => inRing(x, z, h));
const bounds = r => r.reduce((b, p) => [Math.min(b[0], p[0]), Math.min(b[1], p[1]), Math.max(b[2], p[0]), Math.max(b[3], p[1])], [1e9, 1e9, -1e9, -1e9]);
// Part of a's area that lies in b, from a grid of sample points.
const overlap = (a, b) => {
  const [x0, z0, x1, z1] = a.box, N = 14; let n = 0, k = 0;
  for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
    const x = x0 + (i + 0.5) / N * (x1 - x0), z = z0 + (j + 0.5) / N * (z1 - z0);
    if (inside(x, z, a)) { n++; if (inside(x, z, b)) k++; }
  }
  return n ? k / n : 0;
};
const clean = pts => {
  const r = pts.filter((p, i) => !i || Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > 0.15);
  if (r.length > 1 && Math.hypot(r[0][0] - r.at(-1)[0], r[0][1] - r.at(-1)[1]) < 0.15) r.pop();
  return r;
};
// Joins the separate lines of a relation into closed rings.
const joinRings = lines => {
  const same = (a, b) => a.lat === b.lat && a.lon === b.lon, rings = [];
  lines = lines.map(l => [...l]);
  while (lines.length) {
    const cur = lines.pop();
    while (!same(cur[0], cur.at(-1))) {
      const i = lines.findIndex(l => same(l[0], cur.at(-1)) || same(l.at(-1), cur.at(-1)));
      if (i < 0) break;
      const [l] = lines.splice(i, 1);
      cur.push(...(same(l[0], cur.at(-1)) ? l : l.reverse()).slice(1));
    }
    if (same(cur[0], cur.at(-1))) rings.push(cur);
  }
  return rings;
};
const shapes = e => {
  let outer = [], inner = [];
  if (e.type === 'way') outer = [e.geometry];
  else {
    const lines = role => (e.members ?? []).filter(m => m.geometry && (m.role || 'outer') === role).map(m => m.geometry);
    outer = joinRings(lines('outer')); inner = joinRings(lines('inner'));
  }
  const holes = inner.map(g => clean(g.map(xz))).filter(r => r.length > 2);
  return outer.map(g => clean(g.map(xz))).filter(r => r.length > 2 && Math.abs(area(r)) > 4).map(ring => {
    const s = { ring, holes: holes.filter(h => inRing(...h[0], ring)), box: bounds(ring), id: e.id, tags: e.tags ?? {}, ref: e.type + e.id };
    s.area = Math.abs(area(ring)); s.mid = centroid(ring);
    return s;
  });
};
const rand = (id, k = 0) => { const s = Math.sin(id * 12.9898 + k * 78.233) * 43758.5453; return s - Math.floor(s); };
const num = v => { const n = parseFloat(v); return Number.isFinite(n) ? n : null; };

// ---------- buildings
const SKIP = new Set(['roof', 'canopy', 'ruins', 'carport', 'no', 'bridge']);
const GLASS = /office|commercial|hotel|retail|hospital|public|government|civic/;
const pinned = new Map(TOWERS.towers.map(t => [t.ref, t]));
const dropped = new Set(TOWERS.drop ?? []);

function height(s) {
  const t = s.tags;
  const tagged = num(t.height), floors = num(t['building:levels']);
  if (tagged > 2) return tagged;
  if (floors >= 1) return floors * FLOOR;
  const r = rand(s.id);
  if (s.area < 45) return FLOOR;
  if (s.area < 110) return FLOOR * (1 + Math.floor(r * 2));
  if (s.area < 220) return FLOOR * (2 + Math.floor(r * 3));
  if (s.area < 1200) return FLOOR * (3 + Math.floor(r * 4));
  return FLOOR * (2 + Math.floor(r * 3));
}
const outlines = [], parts = [];
for (const e of all) {
  const t = e.tags ?? {}, isPart = t['building:part'] && t['building:part'] !== 'no';
  if (!t.building && !isPart || SKIP.has(t.building) || SKIP.has(t['building:part'])) continue;
  if (t.location === 'underground' || num(t.layer) < 0 || dropped.has(e.type + e.id)) continue;
  for (const s of shapes(e)) {
    s.top = height(s);
    s.base = num(t.min_height) ?? (num(t['building:min_level']) ?? 0) * FLOOR;
    s.guessed = !t.height && !t['building:levels'];
    const pin = pinned.get(s.ref);
    if (pin) {
      s.top = pin.height; s.pin = pin.name; s.base = 0;
      if (pin.name === 'round') { // the map has 21 corners; draw a true circle of the same size
        const r = s.ring.reduce((a, p) => a + Math.hypot(p[0] - s.mid[0], p[1] - s.mid[1]), 0) / s.ring.length;
        s.ring = Array.from({ length: 48 }, (_, i) => [s.mid[0] + r * Math.cos(i * Math.PI / 24), s.mid[1] + r * Math.sin(i * Math.PI / 24)]);
      }
    }
    if (s.base >= s.top) s.base = 0;
    (t.building ? outlines : parts).push(s);
  }
}
// A fast way to ask "what is near here".
const CELL = 60, grid = new Map();
const cells = b => { const o = []; for (let i = Math.floor(b[0] / CELL); i <= b[2] / CELL; i++) for (let j = Math.floor(b[1] / CELL); j <= b[3] / CELL; j++) o.push(i + ',' + j); return o; };
const near = b => { const o = new Set(); for (const c of cells(b)) for (const s of grid.get(c) ?? []) o.add(s); return o; };
const touch = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];

const list = [...outlines.map(s => (s.outline = true, s)), ...parts];
for (const s of list) for (const c of cells(s.box)) (grid.get(c) ?? grid.set(c, []).get(c)).push(s);

// 1. The same tower twice, as an outline and as parts: the parts win when they
//    cover the outline. Parts that cover only some of it stand on it as a podium.
const stats = { outline: 0, double: 0, podium: 0 };
const own = new Map();
for (const p of parts) {
  const o = [...near(p.box)].filter(o => o.outline && !o.pin && touch(o.box, p.box) && overlap(p, o) > 0.6).sort((a, b) => a.area - b.area)[0];
  if (o) (own.get(o) ?? own.set(o, []).get(o)).push(p);
}
for (const [o, ps] of own) {
  for (const p of ps) p.family = o.id; // all parts of one building get one color
  const [x0, z0, x1, z1] = o.box, N = 18; let n = 0, k = 0;
  for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
    const x = x0 + (i + 0.5) / N * (x1 - x0), z = z0 + (j + 0.5) / N * (z1 - z0);
    if (inside(x, z, o)) { n++; if (ps.some(p => inside(x, z, p))) k++; }
  }
  if (!n || k / n > 0.6) { o.dead = true; stats.outline++; }
  else if (ps.some(p => p.top > o.top - 1)) o.top = Math.min(o.top, 3 * FLOOR);
}
// 2. Two shapes on the same spot: a near copy is dropped, and a tower inside a
//    wider, lower building starts at that building's roof.
const alive = list.filter(s => !s.dead).sort((a, b) => (b.pin ? 1 : 0) - (a.pin ? 1 : 0) || b.top - a.top);
// Nothing floats: a part that starts high needs something under it.
function settle() { for (const a of alive) {
  if (a.dead || a.base < 1) continue;
  const under = [...near(a.box)].filter(b => b !== a && !b.dead && b.top > a.base - 4 && b.base < a.base && touch(a.box, b.box) && overlap(a, b) > 0.4);
  if (!under.length) a.base = 0;
} }
settle();
for (let i = 0; i < alive.length; i++) {
  const a = alive[i]; if (a.dead) continue; // a is never lower than b below
  a.order = i;
  for (const b of near(a.box)) {
    if (b === a || b.dead || b.pin || !touch(a.box, b.box) || (b.order ?? alive.indexOf(b)) < i) continue;
    const bInA = overlap(b, a);
    if (bInA > 0.85 && b.base >= a.base - 0.5) { b.dead = true; stats.double++; continue; }
    if (overlap(a, b) > 0.85 && a.base < b.top && b.base < 1 && b.top < a.top) { a.base = Math.max(a.base, b.top); stats.podium++; if (a.area > b.area * 0.5) a.family = b.family ?? b.id; }
  }
}
settle();
const buildings = alive.filter(s => !s.dead && s.mid[0] > min[0] - 60 && s.mid[0] < max[0] + 60 && s.mid[1] > min[1] - 60 && s.mid[1] < max[1] + 60);
const familyKind = new Map();
for (const s of buildings) { const f = s.family ?? s.id; if (!(familyKind.get(f)?.top >= s.top)) familyKind.set(f, s); }
const kind = one => { const s = familyKind.get(one.family ?? one.id); return one.pin ? 3 : kindOf(s); };
const kindOf = s => s.pin ? 3 : s.top > 45 ? (/apart|resid/.test(s.tags.building ?? '') ? 1 : 2) : GLASS.test(s.tags.building ?? '') ? 2 : s.top > 30 ? 1 : 0;

const bGrid = new Map();
for (const s of buildings) for (const c of cells(s.box)) (bGrid.get(c) ?? bGrid.set(c, []).get(c)).push(s);
const hitsBuilding = (x, z) => (bGrid.get(Math.floor(x / CELL) + ',' + Math.floor(z / CELL)) ?? []).some(s => s.base < 5 && inside(x, z, s));

// ---------- roads, cut into pieces at every crossing so cars can turn there
const LANES = { motorway: 4, trunk: 3, primary: 3, secondary: 2, tertiary: 2, unclassified: 2, residential: 2, living_street: 1 };
const RANK = { motorway: 6, trunk: 5, primary: 4, secondary: 3, tertiary: 2, unclassified: 1, residential: 1, living_street: 0 };
const ways = all.filter(e => e.type === 'way' && e.tags?.highway && !(e.tags.tunnel && e.tags.tunnel !== 'no') && e.tags.area !== 'yes' && !(num(e.tags.layer) < -1));
// Roads that meet share a point with exactly the same coordinates.
for (const w of ways) w.nodes = w.geometry.map(p => p.lat + ',' + p.lon);
const uses = new Map();
for (const w of ways) w.nodes.forEach((n, i) => uses.set(n, (uses.get(n) ?? 0) + (i && i < w.nodes.length - 1 ? 1 : 2)));
function touchesBuilding(pts, w) {
  for (let k = 1; k < pts.length; k++) {
    const [ax, az] = pts[k - 1], [bx, bz] = pts[k], L = Math.hypot(bx - ax, bz - az), n = Math.ceil(L / 2);
    if (!L) continue;
    const rx = -(bz - az) / L, rz = (bx - ax) / L, half = w / 2;
    for (let q = 0; q <= n; q++) for (const o of [-half, -half / 2, 0, half / 2, half])
      if (hitsBuilding(ax + (bx - ax) * q / n + rx * o, az + (bz - az) * q / n + rz * o)) return true;
  }
  return false;
}
const nodeId = new Map(), roads = [];
const idOf = n => nodeId.get(n) ?? (nodeId.set(n, nodeId.size), nodeId.size - 1);
for (const w of ways) {
  const t = w.tags, link = t.highway.endsWith('_link'), cls = t.highway.replace('_link', '');
  const oneway = t.oneway === 'yes' || t.oneway === '1' || cls === 'motorway' || t.junction === 'roundabout' ? 1 : t.oneway === '-1' ? -1 : 0;
  let lanes = num(t.lanes) ?? (link ? 1 : oneway && cls !== 'motorway' ? Math.max(1, Math.ceil(LANES[cls] / 2)) : LANES[cls]);
  if (!oneway && lanes < 2 && cls !== 'living_street') lanes = 2;
  const laneW = cls === 'motorway' ? 3.7 : RANK[cls] >= 3 ? 3.4 : 3.1;
  const width = lanes * laneW + (cls === 'motorway' && !link ? 4.5 : RANK[cls] >= 3 ? 1.2 : RANK[cls] ? 2.2 : 1.5);
  let g = w.geometry.map(xz), ns = w.nodes;
  if (oneway < 0) { g = [...g].reverse(); ns = [...ns].reverse(); }
  let from = 0;
  for (let i = 1; i < g.length; i++) {
    if (i < g.length - 1 && uses.get(ns[i]) < 2) continue;
    const pts = g.slice(from, i + 1), a = ns[from], b = ns[i]; from = i;
    // Where a building's corner touches the road, the road gets a little
    // narrower. If that is not enough, cars stay away from this piece.
    let w = width, blocked = 0;
    while (touchesBuilding(pts, w)) { w -= 0.5; if (w < lanes * 2.5) { w = width; blocked = 1; break; } }
    roads.push({ p: pts, w, l: lanes, o: oneway ? 1 : 0, c: RANK[cls], k: link ? 1 : 0, y: num(t.layer) ?? 0, a: idOf(a), b: idOf(b), x: blocked });
  }
}

// ---------- parks, beaches
const greens = all.filter(e => /park|garden/.test(e.tags?.leisure ?? '') || /grass|recreation_ground|village_green/.test(e.tags?.landuse ?? '')).flatMap(shapes).filter(s => s.area > 120);
const sands = all.filter(e => /beach|sand/.test(e.tags?.natural ?? '')).flatMap(shapes);

// ---------- the coastline, from south to north (OSM keeps the land on the left,
// so on this coast the lines already run north to south or the other way: sort it out here)
const lines = coastWays.map(w => w.geometry.map(xz));
const key = p => p.map(v => v.toFixed(1)).join();
const chains = [];
while (lines.length) {
  let c = lines.pop(), grew = true;
  while (grew) {
    grew = false;
    for (let i = 0; i < lines.length; i++) {
      if (key(lines[i][0]) === key(c.at(-1))) { c = c.concat(lines[i].slice(1)); lines.splice(i, 1); grew = true; break; }
      if (key(lines[i].at(-1)) === key(c[0])) { c = lines[i].concat(c.slice(1)); lines.splice(i, 1); grew = true; break; }
    }
  }
  chains.push(c);
}
const closed = c => key(c[0]) === key(c.at(-1));
const islands = chains.filter(closed).map(clean).filter(r => Math.abs(area(r)) > 30);
const coast = chains.filter(c => !closed(c)).sort((a, b) => b.length - a.length)[0];
if (coast[0][1] < coast.at(-1)[1]) coast.reverse(); // south (large z) first
while (coast[1][1] > 40000) coast.shift();
while (coast.at(-2)[1] < -40000) coast.pop();

// ---------- open places an interceptor can leave from: wide, and not a roof
const sites = [];
const clear = (x, z, r) => { for (let a = 0; a < 16; a++) for (const k of [0, 0.5, 1]) if (hitsBuilding(x + Math.cos(a * Math.PI / 8) * r * k, z + Math.sin(a * Math.PI / 8) * r * k)) return false; return true; };
const onRoad = (x, z) => roads.some(r => r.p.some((p, i) => i && distSeg(x, z, r.p[i - 1], p) < r.w / 2 + 4));
function distSeg(x, z, a, b) { const dx = b[0] - a[0], dz = b[1] - a[1], t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1))); return Math.hypot(x - a[0] - t * dx, z - a[1] - t * dz); }
for (const g of [...greens].sort((a, b) => b.area - a.area)) {
  let best = null;
  for (let i = 0; i < 9; i++) for (let j = 0; j < 9; j++) {
    const x = g.box[0] + (i + 0.5) / 9 * (g.box[2] - g.box[0]), z = g.box[1] + (j + 0.5) / 9 * (g.box[3] - g.box[1]);
    if (!inside(x, z, g)) continue;
    for (const r of [45, 35, 26, 20]) if (clear(x, z, r)) { if (!best || r > best.r) best = { x, z, r }; break; }
  }
  if (best && !onRoad(best.x, best.z) && sites.every(s => Math.hypot(s.x - best.x, s.z - best.z) > 220)) sites.push(best);
}

// ---------- trees: in the parks, and along the streets where there is room
const treeList = [], roadGrid = new Map();
roads.forEach(r => r.p.forEach((p, i) => {
  if (!i) return;
  const q = r.p[i - 1], m = r.w / 2 + 3;
  for (const c of cells([Math.min(p[0], q[0]) - m, Math.min(p[1], q[1]) - m, Math.max(p[0], q[0]) + m, Math.max(p[1], q[1]) + m])) (roadGrid.get(c) ?? roadGrid.set(c, []).get(c)).push([q, p, r.w / 2]);
}));
const offRoad = (x, z, m) => !(roadGrid.get(Math.floor(x / CELL) + ',' + Math.floor(z / CELL)) ?? []).some(([a, b, w]) => distSeg(x, z, a, b) < w + m);
const offSite = (x, z) => sites.every(s => Math.hypot(s.x - x, s.z - z) > 14);
const plant = (x, z, size, k) => { if (clear(x, z, 2.5) && offRoad(x, z, 1) && offSite(x, z)) treeList.push([x, z, size * (0.75 + 0.5 * rand(x + 7, k))]); };
greens.forEach((g, gi) => {
  const n = Math.min(900, g.area / 130);
  for (let i = 0; i < n; i++) {
    const x = g.box[0] + rand(gi + 1, i * 2 + 1) * (g.box[2] - g.box[0]), z = g.box[1] + rand(gi + 1, i * 2 + 2) * (g.box[3] - g.box[1]);
    if (inside(x, z, g)) plant(x, z, 4.2, i);
  }
});
roads.forEach((r, ri) => {
  if (r.c > 4 || r.k) return;
  let left = 8 + rand(ri, 1) * 12;
  for (let i = 1; i < r.p.length; i++) {
    const [a, b] = [r.p[i - 1], r.p[i]], L = Math.hypot(b[0] - a[0], b[1] - a[1]); if (!L) continue;
    const dx = (b[0] - a[0]) / L, dz = (b[1] - a[1]) / L;
    for (; left < L; left += 11 + rand(ri, left) * 16) {
      const side = rand(ri, left + 3) < 0.5 ? 1 : -1, o = side * (r.w / 2 + 2.4);
      plant(a[0] + dx * left - dz * o, a[1] + dz * left + dx * o, 3.1, ri);
    }
    left -= L;
  }
});

// ---------- write
const dm = r => r.flatMap(p => [Math.round(p[0] * 10), Math.round(p[1] * 10)]);
const poly = s => s.holes.length ? { p: dm(s.ring), i: s.holes.map(dm) } : { p: dm(s.ring) };
const city = {
  about: 'Map data © OpenStreetMap contributors, ODbL. Units: decimeters from the Azrieli towers, x east, z south.',
  origin: { lat: lat0, lon: lon0, metersPerLat: M_LAT, metersPerLon: M_LON },
  area: [...min, ...max].map(Math.round),
  buildings: buildings.map(s => ({ ...poly(s), b: Math.round(s.base * 10), h: Math.round(s.top * 10), k: kind(s), c: (s.family ?? s.id) % 9973, ...(s.pin ? { n: s.pin } : {}) })),
  roads: roads.map(r => ({ ...r, p: dm(r.p), w: +r.w.toFixed(1) })),
  parks: greens.map(poly), sands: sands.map(poly), coast: dm(coast), islands: islands.map(dm),
  trees: treeList.flatMap(t => t.map(v => Math.round(v * 10))),
  sites: sites.map(s => [Math.round(s.x), Math.round(s.z), s.r]),
};
writeFileSync(new URL('../data/city.json', import.meta.url), JSON.stringify(city));
console.log({ buildings: buildings.length, guessedHeights: buildings.filter(s => s.guessed).length, ...stats, roads: roads.length,
  blockedRoads: roads.filter(r => r.x).length, parks: greens.length, sands: sands.length, coastPoints: coast.length, chains: chains.map(c => c.length + (closed(c) ? 'o' : '')).join(' '), trees: treeList.length, sites: sites.length, origin: [lat0, lon0], area: city.area });
