// Cars on the real roads. Every car keeps to a lane on the right side, turns at
// crossings, and never takes a road that runs under or through a building.
import * as THREE from 'three';
import { Builder, points, inRing } from './geometry.js';
import { lanesOf } from './ground.js';

const COUNT = 2200;
const SPEED = [5, 9, 12, 14, 16, 18, 25];      // meters per second, by type of road
const TRAFFIC = [0.3, 0.5, 1.6, 3, 4.5, 6, 11]; // how busy each type is
const PAINT = [0xffffff, 0xf2f2f2, 0xdadde0, 0xaeb4ba, 0x3a3f46, 0x23272c, 0xc23b30, 0x2f62b0, 0xd8c9a8].map(h => new THREE.Color(h));

export class Cars {
  constructor(data) {
    this.inBuilding = footprints(data.buildings);
    this.roads = data.roads.filter(r => !r.x).map(r => {
      const line = points(r.p), at = [0];
      for (let i = 1; i < line.length; i++) at.push(at[i - 1] + line[i].distanceTo(line[i - 1]));
      return { ...r, line, at, len: at.at(-1), lanes: lanesOf(r).lanes };
    }).filter(r => r.len > 1);
    this.leaving = new Map(); // crossing -> roads a car can take from there
    this.roads.forEach((r, i) => {
      const add = (n, dir) => (this.leaving.get(n) ?? this.leaving.set(n, []).get(n)).push({ i, dir });
      add(r.a, 1); if (!r.o) add(r.b, -1);
    });
    let sum = 0;
    this.weights = this.roads.map(r => sum += r.len * TRAFFIC[r.c] * (r.k ? 0.4 : 1) * (r.len > 12 ? 1 : 0));

    this.mesh = new THREE.InstancedMesh(carGeometry(), new THREE.MeshLambertMaterial({ vertexColors: true }), COUNT);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false;
    this.cars = Array.from({ length: COUNT }, (_, i) => {
      this.mesh.setColorAt(i, PAINT[Math.floor(Math.random() ** 1.3 * PAINT.length)]);
      const bus = Math.random() < 0.05;
      const car = { size: bus ? [1.35, 2, 2.5] : [1, 1, 0.9 + Math.random() * 0.25], pace: 0.9 + Math.random() * 0.2, slow: 1, x: 0, z: 0, h: 0, ex: 0, ez: 0 };
      this.place(car);
      return car;
    });
    this.sinceGaps = 0;
    this.update(0.01);
  }

  place(car) {
    const w = Math.random() * this.weights.at(-1);
    let lo = 0, hi = this.weights.length - 1;
    while (lo < hi) { const m = (lo + hi) >> 1; if (this.weights[m] < w) lo = m + 1; else hi = m; }
    const r = this.roads[lo];
    this.enter(car, lo, r.o || Math.random() < 0.5 ? 1 : -1, Math.random() * r.len);
    car.ex = car.ez = 0; car.grow = 0; car.fresh = true;
  }

  enter(car, road, dir, s) {
    const lanes = this.roads[road].lanes, mine = lanes.filter(l => l.dir === dir);
    car.road = road; car.dir = dir; car.s = s; car.seg = -1;
    car.lane = (mine[Math.floor(Math.random() * mine.length)] ?? lanes[0]).x;
  }

  turn(car, over) {
    const r = this.roads[car.road], node = car.dir > 0 ? r.b : r.a;
    const end = car.dir > 0 ? [r.line.at(-2), r.line.at(-1)] : [r.line[1], r.line[0]];
    const hx = end[1].x - end[0].x, hz = end[1].y - end[0].y, hl = Math.hypot(hx, hz) || 1;
    let total = 0; const options = [];
    for (const o of this.leaving.get(node) ?? []) {
      if (o.i === car.road) continue;
      const q = this.roads[o.i], n = o.dir > 0 ? [q.line[0], q.line[1]] : [q.line.at(-1), q.line.at(-2)];
      const dx = n[1].x - n[0].x, dz = n[1].y - n[0].y, straight = (dx * hx + dz * hz) / (hl * (Math.hypot(dx, dz) || 1));
      if (straight < -0.5) continue;
      const weight = (straight + 0.6) ** 2 * TRAFFIC[q.c] * (q.k ? 0.25 : 1);
      total += weight; options.push([total, o]);
    }
    if (!options.length) return this.place(car); // a dead end or the edge of the map
    const pick = Math.random() * total, [, o] = options.find(([t]) => t >= pick), q = this.roads[o.i];
    this.enter(car, o.i, o.dir, o.dir > 0 ? Math.min(over, q.len) : Math.max(0, q.len - over));
    car.fresh = false; car.join = true;
  }

  // Cars slow down behind a slower car in the same lane.
  keepGaps() {
    const lanes = new Map();
    for (const c of this.cars) {
      const k = c.road * 64 + (c.dir > 0 ? 32 : 0) + Math.round(c.lane + 15);
      (lanes.get(k) ?? lanes.set(k, []).get(k)).push(c);
    }
    for (const list of lanes.values()) {
      list.sort((a, b) => (b.s - a.s) * a.dir);
      list.forEach((c, i) => {
        const gap = i ? Math.abs(list[i - 1].s - c.s) - 4.5 * c.size[2] : 99;
        c.slow = gap < 4 ? 0.45 : gap < 12 ? 0.8 : 1;
      });
    }
  }

  update(dt) {
    if ((this.sinceGaps += dt) > 0.3) { this.sinceGaps = 0; this.keepGaps(); }
    const out = this.mesh.instanceMatrix.array, fade = Math.exp(-dt * 4), steer = 1 - Math.exp(-dt * 5);
    for (let i = 0; i < this.cars.length; i++) {
      const c = this.cars[i];
      let r = this.roads[c.road];
      c.s += c.dir * SPEED[r.c] * c.pace * c.slow * dt;
      if (c.s < 0 || c.s > r.len) { this.turn(c, c.s < 0 ? -c.s : c.s - r.len); r = this.roads[c.road]; }

      let k = c.seg < 0 ? 1 : c.seg;
      while (k < r.at.length - 1 && r.at[k] < c.s) k++;
      while (k > 1 && r.at[k - 1] > c.s) k--;
      c.seg = k;
      const a = r.line[k - 1], b = r.line[k], L = r.at[k] - r.at[k - 1] || 1, t = (c.s - r.at[k - 1]) / L;
      const dx = (b.x - a.x) / L, dz = (b.y - a.y) / L;
      const px = a.x + (b.x - a.x) * t - dz * c.lane, pz = a.y + (b.y - a.y) * t + dx * c.lane;
      const heading = Math.atan2(dx * c.dir, dz * c.dir);
      if (c.join) { c.ex = c.x - px; c.ez = c.z - pz; c.join = false; } // glide into the new lane
      if (c.fresh) { c.h = heading; c.fresh = false; }
      c.ex *= fade; c.ez *= fade;
      // Never cut the corner of a building while changing lanes in a turn.
      if (Math.abs(c.ex) + Math.abs(c.ez) > 0.3 && this.inBuilding(px + c.ex, pz + c.ez)) c.ex = c.ez = 0;
      c.x = px + c.ex; c.z = pz + c.ez;
      let dh = heading - c.h; dh -= Math.round(dh / 6.28318) * 6.28318; c.h += dh * steer;
      c.grow = Math.min(1, c.grow + dt * 2);

      const [sx, sy, sz] = c.size, g = c.grow, cos = Math.cos(c.h) * g, sin = Math.sin(c.h) * g, o = i * 16;
      out[o] = cos * sx; out[o + 2] = -sin * sx; out[o + 5] = sy * g; out[o + 8] = sin * sz; out[o + 10] = cos * sz;
      out[o + 1] = out[o + 3] = out[o + 4] = out[o + 6] = out[o + 7] = out[o + 9] = out[o + 11] = 0;
      out[o + 12] = c.x; out[o + 13] = 0; out[o + 14] = c.z; out[o + 15] = 1;
    }
    this.mesh.instanceMatrix.needsUpdate = true;
  }
}

// A fast way to ask if a point on the ground is inside a building.
function footprints(buildings) {
  const CELL = 50, grid = new Map();
  for (const b of buildings) {
    if (b.b > 50) continue;
    const ring = points(b.p), box = new THREE.Box2().setFromPoints(ring), s = { ring, holes: (b.i ?? []).map(points) };
    for (let i = Math.floor(box.min.x / CELL); i <= box.max.x / CELL; i++) for (let j = Math.floor(box.min.y / CELL); j <= box.max.y / CELL; j++) {
      const k = i * 4096 + j; (grid.get(k) ?? grid.set(k, []).get(k)).push(s);
    }
  }
  return (x, z) => (grid.get(Math.floor(x / CELL) * 4096 + Math.floor(z / CELL)) ?? []).some(s => inRing(x, z, s.ring) && !s.holes.some(h => inRing(x, z, h)));
}

// A simple car, 4.4 m long, with its nose toward +z.
function carGeometry() {
  const b = new Builder(), white = new THREE.Color(1, 1, 1), glass = new THREE.Color(0.25, 0.3, 0.36);
  const box = (x, y0, y1, z0, z1, side, topInset, roof) => {
    const B = [[-x, z0], [x, z0], [x, z1], [-x, z1]], T = [[-x + 0.1, z0 + topInset], [x - 0.1, z0 + topInset], [x - 0.1, z1 - topInset], [-x + 0.1, z1 - topInset]];
    [[0, 0, -1], [1, 0, 0], [0, 0, 1], [-1, 0, 0]].forEach(([nx, , nz], i) => {
      const j = (i + 1) % 4, q = [b.vertex(B[i][0], y0, B[i][1], nx, 0, nz, side), b.vertex(T[i][0], y1, T[i][1], nx, 0, nz, side), b.vertex(T[j][0], y1, T[j][1], nx, 0, nz, side), b.vertex(B[j][0], y0, B[j][1], nx, 0, nz, side)];
      b.tri(q[0], q[1], q[2]); b.tri(q[0], q[2], q[3]);
    });
    const t = T.map(([X, Z]) => b.vertex(X, y1, Z, 0, 1, 0, roof));
    b.tri(t[0], t[2], t[1]); b.tri(t[0], t[3], t[2]);
  };
  box(0.95, 0.3, 0.85, -2.2, 2.2, white, 0.05, white);
  box(0.85, 0.85, 1.5, -1.7, 0.9, glass, 0.5, white);
  return b.geometry();
}
