// The simple world: a flat green ground and gray boxes as a city.
import * as THREE from 'three';

export function buildWorld(scene) {
  scene.background = new THREE.Color(0x9cc4e4);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x667755, 1.6));
  const sun = new THREE.DirectionalLight(0xffffff, 1.8);
  sun.position.set(0.6, 1, 0.4);
  scene.add(sun);

  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(4000, 4000).rotateX(-Math.PI / 2),
    new THREE.MeshLambertMaterial({ color: 0x4f8a45 }));
  scene.add(ground);

  const spots = [];
  for (let x = -5; x <= 5; x++) for (let z = -5; z <= 5; z++)
    if ((x || z) && Math.random() < 0.8) spots.push([x * 26, z * 26]);
  const city = new THREE.InstancedMesh(
    new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0),
    new THREE.MeshLambertMaterial({ color: 0x8d9196 }), spots.length);
  const m = new THREE.Matrix4();
  spots.forEach(([x, z], i) => {
    const w = 11 + Math.random() * 7;
    m.makeScale(w, 10 + Math.random() * 45, w).setPosition(x, 0, z);
    city.setMatrixAt(i, m);
  });
  scene.add(city);
}
