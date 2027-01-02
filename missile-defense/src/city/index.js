// Puts the real Tel Aviv together from data/city.json (made by tools/).
import * as THREE from 'three';
import { buildBuildings } from './buildings.js';
import { buildGround } from './ground.js';
import { buildTrees } from './trees.js';
import { Cars } from './cars.js';

const SKY_TOP = new THREE.Color(0x6fb4ea), SKY_LOW = new THREE.Color(0xa9d9fb);

export async function buildCity(scene) {
  const res = await fetch('./data/city.json');
  if (!res.ok) throw new Error('The city map did not load (data/city.json).');
  const data = await res.json();

  scene.background = SKY_LOW;
  scene.fog = new THREE.Fog(SKY_LOW, 4500, 26000);
  scene.add(new THREE.HemisphereLight(0xe6f2ff, 0xc4bdae, 2.35));
  const sun = new THREE.DirectionalLight(0xfff0d6, 2.1); // morning sun, from the south-east
  sun.position.set(0.75, 0.9, 0.8);
  scene.add(sun, skyDome());

  const buildings = buildBuildings(data), cars = new Cars(data);
  scene.add(buildGround(data), buildings, buildTrees(data), cars.mesh);

  return {
    data, cars,
    area: data.area,
    sites: data.sites.map(([x, z]) => new THREE.Vector3(x, 0, z)),
    isClear: pathChecker(data),
    update(dt, camera) { cars.update(dt); buildings.userData.update(camera); },
  };
}

function skyDome() {
  const sky = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthTest: false, depthWrite: false,
    uniforms: { top: { value: SKY_TOP }, low: { value: SKY_LOW } },
    vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = (projectionMatrix * mat4(mat3(modelViewMatrix)) * vec4(position * 100., 1.)); }',
    fragmentShader: `uniform vec3 top, low; varying vec3 d;
      void main(){ gl_FragColor = vec4(mix(low, top, smoothstep(0., .75, normalize(d).y)), 1.);
      #include <colorspace_fragment>
      }`,
  }));
  sky.renderOrder = -200; sky.frustumCulled = false;
  return sky;
}

// Says if the straight line between two points passes above all buildings.
function pathChecker(data) {
  const CELL = 20, tops = new Map();
  for (const s of data.buildings) {
    let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9;
    for (let i = 0; i < s.p.length; i += 2) { x0 = Math.min(x0, s.p[i]); x1 = Math.max(x1, s.p[i]); z0 = Math.min(z0, s.p[i + 1]); z1 = Math.max(z1, s.p[i + 1]); }
    for (let i = Math.floor(x0 / 10 / CELL); i <= x1 / 10 / CELL; i++) for (let j = Math.floor(z0 / 10 / CELL); j <= z1 / 10 / CELL; j++) {
      const k = i * 4096 + j; if ((tops.get(k) ?? 0) < s.h / 10) tops.set(k, s.h / 10);
    }
  }
  return (a, b) => {
    const steps = Math.ceil(Math.hypot(b.x - a.x, b.z - a.z) / 10);
    for (let i = 3; i <= steps; i++) {
      const t = i / steps, y = a.y + (b.y - a.y) * t;
      if (y > 360) return true;
      if (y < (tops.get(Math.floor((a.x + (b.x - a.x) * t) / CELL) * 4096 + Math.floor((a.z + (b.z - a.z) * t) / CELL)) ?? 0) + 8) return false;
    }
    return true;
  };
}
