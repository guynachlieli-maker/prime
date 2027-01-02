// The simple rocket and interceptor: a tube, a pointed nose and four fins.
// Both point up (+y) and are 1 meter long; the game sets their size.
import * as THREE from 'three';

function missile(body, nose, fins) {
  const mat = c => new THREE.MeshLambertMaterial({ color: c, flatShading: true, emissive: c, emissiveIntensity: 0.18, fog: false });
  const parts = [
    [new THREE.CylinderGeometry(0.105, 0.105, 0.62, 12).translate(0, -0.14, 0), mat(body)],
    [new THREE.ConeGeometry(0.105, 0.33, 12).translate(0, 0.335, 0), mat(nose)],
  ];
  const fin = new THREE.BufferGeometry().setFromPoints([[0.08, -0.16], [0.27, -0.34], [0.27, -0.5], [0.08, -0.45]].flatMap(([x, y]) => [new THREE.Vector3(x, y, 0.018), new THREE.Vector3(x, y, -0.018)]));
  fin.setIndex([0, 2, 4, 0, 4, 6, 1, 5, 3, 1, 7, 5, 0, 1, 3, 0, 3, 2, 2, 3, 5, 2, 5, 4, 4, 5, 7, 4, 7, 6]);
  fin.computeVertexNormals();
  const finMat = mat(fins);
  for (let i = 0; i < 4; i++) parts.push([fin.clone().rotateY(i * Math.PI / 2), finMat]);
  const g = new THREE.Group();
  for (const [geo, m] of parts) g.add(new THREE.Mesh(geo, m));
  return g;
}

export const rocketModel = () => missile(0xd8281f, 0xb81a14, 0xa81510);
export const interceptorModel = () => missile(0xf2f4f6, 0x1f56d8, 0x1f56d8);
