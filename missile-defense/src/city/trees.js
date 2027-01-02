// Low trees in the parks and along the streets, drawn together in big groups.
import * as THREE from 'three';
import { Builder, rand } from './geometry.js';

const BLOCK = 800;
const GREENS = [0x7fb85f, 0x6aa84f, 0x8cc56b, 0x5f9a4a].map(h => new THREE.Color(h));

export function buildTrees(data) {
  const ball = new THREE.IcosahedronGeometry(1, 0), b = new Builder(), white = new THREE.Color(1, 1, 1), brown = new THREE.Color(0.55, 0.4, 0.3);
  const p = ball.attributes.position, n = ball.attributes.normal;
  for (let i = 0; i < p.count; i++) b.vertex(p.getX(i), p.getY(i) * 0.9 + 1.5, p.getZ(i), n.getX(i), n.getY(i), n.getZ(i), white, 0.8 + 0.2 * p.getY(i));
  for (let i = 0; i < p.count; i += 3) b.tri(i, i + 1, i + 2);
  for (let i = 0; i < 3; i++) {
    const a = i * 2.0944, c = a + 2.0944, q = [[a, 0], [a, 1], [c, 1], [c, 0]].map(([t, y]) => b.vertex(Math.cos(t) * 0.14, y, Math.sin(t) * 0.14, Math.cos(a + 1), 0, Math.sin(a + 1), brown));
    b.tri(q[0], q[1], q[2]); b.tri(q[0], q[2], q[3]);
  }
  const geometry = b.geometry(), material = new THREE.MeshLambertMaterial({ vertexColors: true });

  const blocks = new Map(), t = data.trees;
  for (let i = 0; i < t.length; i += 3) {
    const k = Math.floor(t[i] / 10 / BLOCK) + ',' + Math.floor(t[i + 1] / 10 / BLOCK);
    (blocks.get(k) ?? blocks.set(k, []).get(k)).push(i);
  }
  const group = new THREE.Group(), m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
  for (const list of blocks.values()) {
    const mesh = new THREE.InstancedMesh(geometry, material, list.length);
    list.forEach((i, j) => {
      const s = t[i + 2] / 10;
      m.compose(new THREE.Vector3(t[i] / 10, 0, t[i + 1] / 10), q.setFromAxisAngle(up, i), new THREE.Vector3(s, s * (0.9 + 0.35 * rand(i)), s));
      mesh.setMatrixAt(j, m);
      mesh.setColorAt(j, GREENS[i / 3 % GREENS.length]);
    });
    mesh.computeBoundingSphere();
    group.add(mesh);
  }
  return group;
}
