// The rules: waves, rockets, interceptors and the score.
// Nothing ever reaches the city. A rocket the player misses is stopped by an
// automatic interceptor at the last moment, and gives no points.
// All distances are real meters.
import * as THREE from 'three';
import { rocketModel, interceptorModel } from './models.js';

const LOWEST = 300, HIGHEST = 1200;      // every interception happens between these heights
const AUTO_BELOW = 345;                  // the defense launches by itself when a stop would be this low
const INTERCEPTOR_SPEED = 430, SHORTEST_FLIGHT = 2.2;
const ROCKET_LENGTH = 34, INTERCEPTOR_LENGTH = 25, TRUE_SIZE_UP_TO = 450;

const UP = new THREE.Vector3(0, 1, 0);
const { clamp, lerp, randFloat } = THREE.MathUtils;

export class Game {
  constructor(scene, camera, city, ui) {
    Object.assign(this, { scene, camera, city, ui });
    this.rocketModel = rocketModel();
    this.interceptorModel = interceptorModel();
    this.rockets = []; this.interceptors = [];
    this.restart();
  }

  restart() {
    for (const o of [...this.rockets, ...this.interceptors]) this.scene.remove(o.mesh);
    this.rockets.length = this.interceptors.length = 0;
    Object.assign(this, { score: 0, hits: 0, auto: 0 });
    this.startWave(1);
  }

  startWave(n) {
    this.wave = n;
    this.toSpawn = 2 + n * 2;
    this.spawnIn = 1.5;
    this.pause = 0;
    this.ui.banner(`Wave ${n}`);
    this.ui.stats(this);
  }

  // A rocket starts just above the top edge of the picture and falls in a
  // straight line that stays inside the picture.
  spawnRocket() {
    const cam = this.camera;
    cam.updateMatrixWorld();
    const side = Math.min(0.72, 0.9 / cam.aspect * 1.3);
    const enter = randFloat(-side, side), aim = clamp(enter + randFloat(-0.55, 0.55), -side, side);
    const ray = (x, y) => new THREE.Vector3(x, y, 0.5).unproject(cam).sub(cam.position).normalize();
    const flat = v => { const L = Math.hypot(v.x, v.z) || 1; return new THREE.Vector3(v.x / L, 0, v.z / L); };

    const top = ray(enter, 1.03), ahead = look => flat(cam.getWorldDirection(new THREE.Vector3())).applyAxisAngle(UP, -look * 0.6);
    const steep = Math.atan2(top.y, Math.hypot(top.x, top.z));
    const inView = steep > 0.4 && steep < 0.95; // the player may be looking at the ground or straight up
    const angle = inView ? steep : clamp(steep, 0.55, 0.75);
    const far = randFloat(1450, 1900) * Math.tan(0.6) / Math.tan(angle) + 250;
    const from = (inView ? flat(top) : ahead(enter)).multiplyScalar(far).add(cam.position);
    from.y = cam.position.y + far * Math.tan(angle);

    const to = (inView ? flat(ray(aim, 0)) : ahead(aim)).multiplyScalar(randFloat(900, 1500)).add(cam.position);
    const [x0, z0, x1, z1] = this.city.area;
    to.set(clamp(to.x, x0 + 400, x1 - 100), 0, clamp(to.z, z0 + 200, z1 - 200));

    const path = to.clone().sub(from);
    const seconds = lerp(14.5, 12.8, Math.min(1, (this.wave - 1) / 8)); // from the top of the picture down to 300 m
    const vel = path.multiplyScalar((from.y - LOWEST) / from.y / seconds);

    const mesh = this.rocketModel.clone();
    mesh.position.copy(from);
    mesh.quaternion.setFromUnitVectors(UP, vel.clone().normalize());
    this.scene.add(mesh);
    this.rockets.push({ mesh, vel, targeted: false, age: 0 });
  }

  // Where and when an interceptor leaving `site` now can meet the rocket.
  meeting(rocket, site) {
    const p = new THREE.Vector3();
    for (let t = SHORTEST_FLIGHT; t < 14; t += 0.04) {
      p.copy(rocket.mesh.position).addScaledVector(rocket.vel, t);
      if (p.y < LOWEST) return null;
      if (p.y <= HIGHEST && p.distanceTo(site) <= INTERCEPTOR_SPEED * t) return { site, p, t };
    }
    return null;
  }

  // The best open place to launch from: a clear way up, near, and in the picture.
  bestLaunch(rocket) {
    const v = new THREE.Vector3(), p = rocket.mesh.position;
    const sites = this.city.sites.map(site => {
      v.copy(site).project(this.camera);
      const seen = v.z < 1 && Math.abs(v.x) < 0.95 && Math.abs(v.y) < 0.95;
      const d = Math.hypot(site.x - p.x - rocket.vel.x * 4, site.z - p.z - rocket.vel.z * 4);
      return { site, cost: d + (seen ? 0 : 500) + Math.random() * 250 };
    }).sort((a, b) => a.cost - b.cost);
    let spare = null;
    for (const { site } of sites.slice(0, 24)) {
      const m = this.meeting(rocket, site);
      if (!m) continue;
      spare ??= m;
      if (this.city.isClear(site, m.p)) return m;
    }
    return spare;
  }

  launch(rocket, byPlayer) {
    if (rocket.targeted) return;
    const plan = this.bestLaunch(rocket);
    if (!plan) return;
    rocket.targeted = true;
    const mesh = this.interceptorModel.clone();
    mesh.position.copy(plan.site);
    mesh.quaternion.setFromUnitVectors(UP, plan.p.clone().sub(plan.site).normalize());
    this.scene.add(mesh);
    this.interceptors.push({ mesh, rocket, byPlayer, site: plan.site, meet: plan.p, age: 0, flight: plan.t });
  }

  // The rocket nearest to a screen point (in pixels), if it is close enough.
  pick(x, y, width, height) {
    let best = null, bestD = 42;
    const v = new THREE.Vector3();
    for (const r of this.rockets) {
      if (r.targeted) continue;
      v.copy(r.mesh.position).project(this.camera);
      if (v.z > 1) continue;
      const d = Math.hypot((v.x + 1) / 2 * width - x, (1 - v.y) / 2 * height - y);
      if (d < bestD) { bestD = d; best = r; }
    }
    return best;
  }

  click(x, y, width, height) {
    const r = this.pick(x, y, width, height);
    if (r) this.launch(r, true);
  }

  update(dt) {
    if (this.toSpawn > 0) {
      this.spawnIn -= dt;
      if (this.spawnIn <= 0) {
        this.spawnRocket();
        this.toSpawn--;
        this.spawnIn = Math.max(0.7, 2.8 - this.wave * 0.2);
      }
    } else if (!this.rockets.length) {
      this.pause += dt;
      if (this.pause > 2.5) this.startWave(this.wave + 1);
    }

    for (const r of this.rockets) {
      r.age += dt;
      r.mesh.position.addScaledVector(r.vel, dt);
      // The last moment to act, for a rocket nobody clicked.
      if (!r.targeted && r.mesh.position.y + r.vel.y * SHORTEST_FLIGHT < AUTO_BELOW + 250) {
        const m = this.bestLaunch(r);
        if (!m || m.p.y <= AUTO_BELOW) this.launch(r, false);
      }
      this.size(r.mesh, ROCKET_LENGTH);
    }

    for (let i = this.interceptors.length - 1; i >= 0; i--) {
      const s = this.interceptors[i];
      s.age += dt;
      s.mesh.position.lerpVectors(s.site, s.meet, Math.min(1, s.age / s.flight));
      this.size(s.mesh, INTERCEPTOR_LENGTH);
      if (s.age < s.flight) continue;
      this.scene.remove(s.mesh, s.rocket.mesh);
      this.interceptors.splice(i, 1);
      this.rockets.splice(this.rockets.indexOf(s.rocket), 1);
      if (s.byPlayer) { this.hits++; this.score += 100; } else this.auto++;
      this.onStop?.({ height: s.meet.y, byPlayer: s.byPlayer, seen: s.rocket.age, flight: s.flight });
      this.ui.stats(this);
    }
  }

  // Far away things are drawn larger than they are, so they stay visible.
  size(mesh, length) {
    const d = mesh.position.distanceTo(this.camera.position);
    mesh.scale.setScalar(length * Math.max(1, (d / TRUE_SIZE_UP_TO) ** 0.9));
  }
}
