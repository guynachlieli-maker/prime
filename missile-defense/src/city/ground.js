// Everything flat: the sea, the land, sand, parks, roads and lane markings.
// These layers all lie at height zero and are painted one over the other in a
// fixed order, like paper cut-outs, so they can never flicker against each other.
import * as THREE from 'three';
import { Builder, points, fill, ribbon, slice } from './geometry.js';

const C = Object.fromEntries(Object.entries({
  sea: 0x3f93dc, shallow: 0x6fb6e6, foam: 0xe8f4fa, land: 0xccd1cb, sand: 0xf0dfb4, park: 0xa9d188,
  street: 0xa5a9ad, avenue: 0x989ca1, highway: 0x8b8f95, line: 0xf7f7f4,
}).map(([k, v]) => [k, new THREE.Color(v)]));
const FAR = 70000;

const layer = (builder, order, writesDepth = false) => {
  const mesh = new THREE.Mesh(builder.geometry(), new THREE.MeshLambertMaterial({ vertexColors: true, depthTest: false, depthWrite: writesDepth }));
  mesh.renderOrder = order;
  mesh.frustumCulled = false;
  return mesh;
};

export function buildGround(data) {
  const group = new THREE.Group();

  const sea = new Builder();
  fill(sea, [[-FAR, -FAR], [FAR, -FAR], [FAR, FAR], [-FAR, FAR]].map(p => new THREE.Vector2(...p)), [], C.sea);
  group.add(layer(sea, -100, true));

  // The coast line runs from south to north, so the land is on its right side.
  const coast = points(data.coast), flat = new Builder();
  const water = coast.filter((p, i) => !i || i === coast.length - 1 || Math.abs(p.y) < 6000);
  ribbon(flat, water, -70, 0, C.shallow);
  ribbon(flat, water, -5, 0, C.foam);
  const S = coast[0], N = coast.at(-1);
  fill(flat, [...coast, new THREE.Vector2(N.x, -FAR), new THREE.Vector2(FAR, -FAR), new THREE.Vector2(FAR, FAR), new THREE.Vector2(S.x, FAR)], [], C.land);
  for (const s of data.islands) fill(flat, points(s), [], C.land);
  ribbon(flat, water, 0, 26, C.sand);
  for (const s of data.sands) fill(flat, points(s.p), (s.i ?? []).map(points), C.sand);
  for (const s of data.parks) fill(flat, points(s.p), (s.i ?? []).map(points), C.park);
  group.add(layer(flat, -90));

  group.add(layer(buildRoads(data), -80));
  return group;
}

function buildRoads(data) {
  const b = new Builder();
  const degree = new Map();
  for (const r of data.roads) for (const n of [r.a, r.b]) degree.set(n, (degree.get(n) ?? 0) + 1);
  // Bridges are painted over what they cross, and wide roads over narrow ones.
  const roads = data.roads.map(r => ({ ...r, line: points(r.p) })).sort((p, q) => p.y - q.y || p.c - q.c);
  const levels = new Map();
  for (const r of roads) (levels.get(r.y) ?? levels.set(r.y, []).get(r.y)).push(r);

  for (const level of levels.values()) {
    for (const r of level) {
      const c = r.c === 6 ? C.highway : r.c >= 3 ? C.avenue : C.street;
      ribbon(b, r.line, -r.w / 2, r.w / 2, c);
      disc(b, r.line[0], r.w / 2, c); disc(b, r.line.at(-1), r.w / 2, c);
    }
    for (const r of level) markings(b, r, degree);
  }
  return b;
}

function disc(b, p, r, c) {
  const m = b.flat(p.x, p.y, c), n = 12;
  for (let i = 0; i < n; i++) b.flat(p.x + r * Math.cos(i / n * 6.2832), p.y + r * Math.sin(i / n * 6.2832), c);
  for (let i = 0; i < n; i++) b.tri(m, m + 1 + (i + 1) % n, m + 1 + i);
}

// The middle of every lane, in meters to the right of the road's line. Lanes
// that drive backwards are to the left.
export function lanesOf(r) {
  const edge = r.c === 6 && !r.k ? 2.25 : r.c >= 3 ? 0.6 : r.c ? 1.1 : 0.75, w = (r.w - edge * 2) / r.l, out = [];
  const back = r.o ? 0 : Math.floor(r.l / 2);
  for (let i = 0; i < r.l; i++) out.push({ x: -r.w / 2 + edge + w * (i + 0.5), dir: i < back ? -1 : 1 });
  return { lanes: out, width: w, edge, back };
}

function markings(b, r, degree) {
  if (r.c < 2) return;
  let len = 0; r.line.forEach((p, i) => { if (i) len += p.distanceTo(r.line[i - 1]); });
  const gap = n => degree.get(n) > 2 && r.c < 6 ? 11 : 0;
  const from = gap(r.a), to = len - gap(r.b);
  if (to - from < 6) return;
  const { lanes, width, edge, back } = lanesOf(r), half = r.c === 6 ? 0.17 : 0.13;
  const solid = x => ribbon(b, slice(r.line, from, to), x - half, x + half, C.line);
  for (let i = 1; i < lanes.length; i++) {
    const x = -r.w / 2 + edge + width * i;
    if (!r.o && i === back) { solid(x); continue; }
    const step = r.c === 6 ? 14 : 9, dash = r.c === 6 ? 5 : 3;
    for (let d = from; d + dash < to; d += step) ribbon(b, slice(r.line, d, d + dash), x - half, x + half, C.line);
  }
  if (r.c === 6) { solid(-r.w / 2 + edge - 0.4); solid(r.w / 2 - edge + 0.4); }
}
