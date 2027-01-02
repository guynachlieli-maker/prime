// The rules: waves, rockets, interceptors and the score.
// Nothing ever reaches the city. A rocket the player misses is stopped by an
// automatic interceptor at the last moment, and gives no points.
import * as THREE from 'three';

const UP = new THREE.Vector3(0, 1, 0);
const LAUNCH = new THREE.Vector3(0, 0, 0);
const TOP = 230, LOWEST_STOP = 75, CITY = 120, INTERCEPTOR_SPEED = 130;

export class Game {
  constructor(scene, camera, ui) {
    Object.assign(this, { scene, camera, ui });
    this.rocketGeo = new THREE.ConeGeometry(1.6, 9, 10).rotateX(Math.PI);
    this.rocketMat = new THREE.MeshLambertMaterial({ color: 0xe02b20, emissive: 0x500800 });
    this.interceptorGeo = new THREE.ConeGeometry(1.2, 7, 10);
    this.interceptorMat = new THREE.MeshLambertMaterial({ color: 0x2468ff, emissive: 0x001a60 });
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

  spawnRocket() {
    const r = Math.random, mesh = new THREE.Mesh(this.rocketGeo, this.rocketMat);
    const from = new THREE.Vector3((r() - 0.5) * 320, TOP, (r() - 0.5) * 200 - 40);
    const to = new THREE.Vector3((r() - 0.5) * 2 * CITY, 0, (r() - 0.5) * 2 * CITY);
    const vel = to.sub(from).setLength(15 + Math.min(this.wave, 10) * 1.2);
    mesh.position.copy(from);
    mesh.quaternion.setFromUnitVectors(UP.clone().negate(), vel.clone().normalize());
    mesh.scale.setScalar(1);
    this.scene.add(mesh);
    this.rockets.push({ mesh, vel, targeted: false });
  }

  // Where and when an interceptor launched now meets the rocket.
  meeting(rocket) {
    const p = new THREE.Vector3();
    for (let t = 0.3; t < 12; t += 0.05) {
      p.copy(rocket.mesh.position).addScaledVector(rocket.vel, t);
      if (p.distanceTo(LAUNCH) <= INTERCEPTOR_SPEED * t) return { p, t };
    }
    return { p, t: 12 };
  }

  launch(rocket, byPlayer) {
    if (rocket.targeted) return;
    rocket.targeted = true;
    const { p, t } = this.meeting(rocket);
    const mesh = new THREE.Mesh(this.interceptorGeo, this.interceptorMat);
    mesh.position.copy(LAUNCH);
    mesh.quaternion.setFromUnitVectors(UP, p.clone().sub(LAUNCH).normalize());
    this.scene.add(mesh);
    this.interceptors.push({ mesh, rocket, byPlayer, meet: p, age: 0, flight: t });
  }

  // The rocket nearest to a screen point (in pixels), if it is close enough.
  pick(x, y, width, height) {
    let best = null, bestD = 34;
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
        this.spawnIn = Math.max(0.6, 2.2 - this.wave * 0.15);
      }
    } else if (!this.rockets.length) {
      this.pause += dt;
      if (this.pause > 2.5) this.startWave(this.wave + 1);
    }

    for (const r of this.rockets) {
      r.mesh.position.addScaledVector(r.vel, dt);
      if (!r.targeted && this.meeting(r).p.y <= LOWEST_STOP) this.launch(r, false);
    }

    for (let i = this.interceptors.length - 1; i >= 0; i--) {
      const s = this.interceptors[i];
      s.age += dt;
      s.mesh.position.lerpVectors(LAUNCH, s.meet, Math.min(1, s.age / s.flight));
      if (s.age < s.flight) continue;
      this.scene.remove(s.mesh, s.rocket.mesh);
      this.interceptors.splice(i, 1);
      this.rockets.splice(this.rockets.indexOf(s.rocket), 1);
      if (s.byPlayer) { this.hits++; this.score += 100; } else this.auto++;
      this.lastStop = { height: s.meet.y, byPlayer: s.byPlayer };
      this.ui.stats(this);
    }
  }
}
