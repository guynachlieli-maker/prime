// Real footprints, pulled up to their real height and merged into blocks of
// about 400 m. three.js skips every block the camera does not see.
import * as THREE from 'three';
import { Builder, points, fill, rand } from './geometry.js';

const BLOCK = 400, DETAIL_DISTANCE = 1500;
const color = h => new THREE.Color(h);
const PALETTES = [
  [0xf1eee7, 0xf1eee7, 0xe9e2d3, 0xefdcc0, 0xe6e6e4, 0xe9cdb4, 0xdcdedd, 0xf3e7d4].map(color), // homes: white, cream, peach
  [0xf0ece4, 0xe3e6e8, 0xe9d9c0, 0xd5dde2, 0xefe4d2].map(color),                               // tall homes
  [0xa9c3d3, 0xb7cad6, 0xc9d6dc, 0x9db9cb, 0xdfe3e4, 0xbcd0d3].map(color),                     // offices: glass blue
];
const AZRIELI = { round: color(0xe9ebec), triangular: color(0xdfe3e6), square: color(0xe4e7e9) };
const ROOF = color(0xd9d7d1), BOX = color(0xc4c6c6), TANK = color(0xf4f4f2), PANEL = color(0x4a5b70);

export function buildBuildings(data) {
  const group = new THREE.Group(), details = [];
  const material = new THREE.MeshLambertMaterial({ vertexColors: true });
  const blocks = new Map();
  const blockAt = (x, z) => {
    const k = Math.floor(x / BLOCK) + ',' + Math.floor(z / BLOCK);
    return blocks.get(k) ?? blocks.set(k, { walls: new Builder(), small: new Builder() }).get(k);
  };

  data.buildings.forEach((s, id) => {
    const ring = points(s.p), holes = (s.i ?? []).map(points);
    const base = s.b / 10, top = s.h / 10;
    const pal = PALETTES[s.k] ?? PALETTES[0];
    const c = AZRIELI[s.n] ?? pal[Math.floor(rand(s.c, 1) * pal.length)];
    const { walls, small } = blockAt(ring[0].x, ring[0].y);
    wallsOf(walls, ring, base, top, c, false);
    for (const h of holes) wallsOf(walls, h, base, top, c, true);
    fill(walls, ring, holes, c.clone().lerp(ROOF, 0.6), top);
    roofBoxes(small, ring, holes, top, id, s);
  });

  for (const { walls, small } of blocks.values()) {
    group.add(new THREE.Mesh(walls.geometry(), material));
    if (small.count) {
      const m = new THREE.Mesh(small.geometry(), material);
      details.push(m); group.add(m);
    }
  }
  // Small things on roofs are only drawn when they are near enough to see.
  group.userData.update = camera => {
    for (const m of details) m.visible = camera.position.distanceTo(m.geometry.boundingSphere.center) < DETAIL_DISTANCE;
  };
  return group;
}

function wallsOf(b, ring, base, top, c, isHole) {
  const n = ring.length, turn = (THREE.ShapeUtils.area(ring) > 0) !== isHole ? 1 : -1;
  const normals = ring.map((p, i) => {
    const q = ring[(i + 1) % n], dx = q.x - p.x, dz = q.y - p.y, L = Math.hypot(dx, dz) || 1;
    return [dz / L * turn, -dx / L * turn];
  });
  // Walls that bend gently, like the round tower, get a smooth shade.
  const soft = (i, j) => {
    const A = normals[i], B = normals[j];
    if (A[0] * B[0] + A[1] * B[1] < 0.9) return A;
    const x = A[0] + B[0], z = A[1] + B[1], L = Math.hypot(x, z);
    return [x / L, z / L];
  };
  const foot = base < 1 ? 0.8 : 0.92;
  for (let i = 0; i < n; i++) {
    const p = ring[i], q = ring[(i + 1) % n];
    const P = soft(i, (i + n - 1) % n), Q = soft(i, (i + 1) % n);
    const a = b.vertex(p.x, base, p.y, P[0], 0, P[1], c, foot), d = b.vertex(p.x, top, p.y, P[0], 0, P[1], c);
    const e = b.vertex(q.x, top, q.y, Q[0], 0, Q[1], c), f = b.vertex(q.x, base, q.y, Q[0], 0, Q[1], c, foot);
    if (turn > 0) { b.tri(a, d, e); b.tri(a, e, f); } else { b.tri(a, e, d); b.tri(a, f, e); }
  }
}

const inRing = (x, z, r) => {
  let c = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++)
    if ((r[i].y > z) !== (r[j].y > z) && x < (r[j].x - r[i].x) * (z - r[i].y) / (r[j].y - r[i].y) + r[i].x) c = !c;
  return c;
};

// Stair rooms, water tanks and solar panels, like on real Tel Aviv roofs.
function roofBoxes(b, ring, holes, y, id, s) {
  const area = Math.abs(THREE.ShapeUtils.area(ring));
  if (area < 90 || s.n) return;
  const box = new THREE.Box2().setFromPoints(ring), w = box.max.x - box.min.x, d = box.max.y - box.min.y;
  const a = ring[0], e = ring[1], L = a.distanceTo(e) || 1, ux = (e.x - a.x) / L, uz = (e.y - a.y) / L;
  const want = Math.min(7, 2 + Math.floor(area / 160));
  for (let i = 0, made = 0; i < want * 3 && made < want; i++) {
    const x = box.min.x + rand(id, i * 2 + 5) * w, z = box.min.y + rand(id, i * 2 + 6) * d;
    const kind = made === 0 ? 0 : 1 + Math.floor(rand(id, i + 40) * 2);
    const [hw, hd, h, c] = [[1.9, 2.4, 2.6, BOX], [0.6, 0.6, 1.7, TANK], [1.5, 0.9, 0.9, PANEL]][kind];
    const corners = [[-hw, -hd], [hw, -hd], [hw, hd], [-hw, hd]].map(([u, v]) => new THREE.Vector2(x + ux * u - uz * v, z + uz * u + ux * v));
    if (!corners.every(p => inRing(p.x, p.y, ring) && !holes.some(q => inRing(p.x, p.y, q)))) continue;
    wallsOf(b, corners, y, y + h, c, false);
    fill(b, corners, [], c, y + h);
    made++;
  }
}
