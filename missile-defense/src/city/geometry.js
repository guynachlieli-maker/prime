// Small helpers shared by the city parts.
import * as THREE from 'three';

// Collects triangles with a normal and a color, and turns them into one mesh.
export class Builder {
  constructor() { this.pos = []; this.nor = []; this.col = []; this.idx = []; }
  get count() { return this.pos.length / 3; }
  vertex(x, y, z, nx, ny, nz, c, shade = 1) {
    this.pos.push(x, y, z); this.nor.push(nx, ny, nz);
    this.col.push(c.r * shade, c.g * shade, c.b * shade);
    return this.count - 1;
  }
  flat(x, z, c, y = 0) { return this.vertex(x, y, z, 0, 1, 0, c); }
  tri(a, b, c) { this.idx.push(a, b, c); }
  geometry() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('normal', new THREE.Int8BufferAttribute(this.nor.map(v => Math.round(v * 127)), 3, true));
    g.setAttribute('color', new THREE.Uint8BufferAttribute(this.col.map(v => Math.round(Math.min(1, v) * 255)), 3, true));
    g.setIndex(this.idx);
    g.computeBoundingSphere();
    return g;
  }
}

// [x, z, x, z, ...] in decimeters  ->  points in meters
export const points = flat => {
  const out = [];
  for (let i = 0; i < flat.length; i += 2) out.push(new THREE.Vector2(flat[i] / 10, flat[i + 1] / 10));
  return out;
};

// Fills a flat shape (with holes) at height y, facing up.
export function fill(b, ring, holes, color, y = 0) {
  const all = [ring, ...holes].flat(), first = b.count;
  for (const p of all) b.flat(p.x, p.y, color, y);
  for (const [i, j, k] of THREE.ShapeUtils.triangulateShape(ring, holes)) {
    const A = all[i], B = all[j], C = all[k];
    const up = (B.x - A.x) * (C.y - A.y) - (B.y - A.y) * (C.x - A.x) < 0;
    b.tri(first + i, first + (up ? j : k), first + (up ? k : j));
  }
}

// A flat ribbon along a line, from `left` to `right` meters beside it
// (right is positive), between two distances along the line.
export function ribbon(b, line, left, right, color, y = 0) {
  const n = line.length;
  let prev = null;
  for (let i = 0; i < n; i++) {
    const p = line[i], a = line[Math.max(0, i - 1)], c = line[Math.min(n - 1, i + 1)];
    let ax = p.x - a.x, az = p.y - a.y, bx = c.x - p.x, bz = c.y - p.y;
    const la = Math.hypot(ax, az) || 1, lb = Math.hypot(bx, bz) || 1;
    ax /= la; az /= la; bx /= lb; bz /= lb;
    let tx = ax + bx, tz = az + bz; const lt = Math.hypot(tx, tz) || 1; tx /= lt; tz /= lt;
    const miter = Math.min(1.6, 1 / Math.max(0.3, i && i < n - 1 ? tx * ax + tz * az : 1));
    const rx = -tz * miter, rz = tx * miter;
    const l = b.flat(p.x + rx * left, p.y + rz * left, color, y), r = b.flat(p.x + rx * right, p.y + rz * right, color, y);
    if (prev) { b.tri(prev[0], prev[1], r); b.tri(prev[0], r, l); }
    prev = [l, r];
  }
}

// The piece of a line between two distances from its start.
export function slice(line, from, to) {
  const out = []; let d = 0;
  for (let i = 1; i < line.length; i++) {
    const a = line[i - 1], b = line[i], L = a.distanceTo(b); if (!L) continue;
    const s = Math.max(from, d), e = Math.min(to, d + L);
    if (s < e) {
      if (!out.length) out.push(a.clone().lerp(b, (s - d) / L));
      out.push(a.clone().lerp(b, (e - d) / L));
    }
    d += L;
  }
  return out;
}

// The same "random" number every time for the same input.
export const rand = (a, b = 0) => { const s = Math.sin(a * 12.9898 + b * 78.233) * 43758.5453; return s - Math.floor(s); };

// Is a point inside a closed shape?
export const inRing = (x, z, r) => {
  let c = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++)
    if ((r[i].y > z) !== (r[j].y > z) && x < (r[j].x - r[i].x) * (z - r[i].y) / (r[j].y - r[i].y) + r[i].x) c = !c;
  return c;
};
