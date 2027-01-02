// Starts everything: the picture, the camera, the mouse and the main loop.
import * as THREE from 'three';
import { buildWorld } from './world.js';
import { Game } from './game.js';

const $ = id => document.getElementById(id);
const canvas = $('view');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, 1, 0.5, 5000);
camera.position.set(0, 55, 260);
camera.rotation.order = 'YXZ';
const look = { yaw: 0, pitch: 0.16 };

buildWorld(scene);

let bannerTimer;
const game = new Game(scene, camera, {
  banner(text) {
    $('banner').textContent = text;
    $('banner').classList.add('on');
    clearTimeout(bannerTimer);
    bannerTimer = setTimeout(() => $('banner').classList.remove('on'), 1800);
  },
  stats(g) {
    for (const k of ['wave', 'score', 'hits', 'auto']) $(k).textContent = g[k];
  },
});

// Dragging looks around. A press that hardly moves is a click on a rocket.
let drag = null;
canvas.addEventListener('pointerdown', e => {
  drag = { x: e.clientX, y: e.clientY, moved: 0 };
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener('pointermove', e => {
  if (!drag) return;
  const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
  drag.x = e.clientX; drag.y = e.clientY;
  drag.moved += Math.abs(dx) + Math.abs(dy);
  if (drag.moved < 6) return;
  const k = THREE.MathUtils.degToRad(camera.fov) / innerHeight;
  look.yaw += dx * k;
  look.pitch = THREE.MathUtils.clamp(look.pitch + dy * k, -1.4, 1.4);
});
canvas.addEventListener('pointerup', e => {
  if (drag && drag.moved < 6) game.click(e.clientX, e.clientY, innerWidth, innerHeight);
  drag = null;
});
canvas.addEventListener('pointercancel', () => { drag = null; });
addEventListener('keydown', e => { if (e.key === 'Enter') game.restart(); });

function resize() {
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
}
addEventListener('resize', resize);
resize();

let last = performance.now();
function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  game.update(dt);
  camera.rotation.set(look.pitch, look.yaw, 0);
  renderer.render(scene, camera);
}
renderer.setAnimationLoop(frame);

window.__game = { game, camera, look, renderer, scene };
