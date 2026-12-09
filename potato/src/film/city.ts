// A painted 1892 port city diorama (Hamburg) seen from above at ~40° — merged houses with gables,
// window rows, tile roofs, chimneys, courtyard trees, a church with a copper spire, the Elbe with ships
// and cranes, thousands of tiny camera-facing townspeople (each can "fall"), cholera crosses on roofs,
// a big counting notice board, and (border mode) the Hamburg|Altona border, the clean quarter and the
// Altona sand-filter waterworks with the pipe that feeds the quarter.
import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { proceduralLambert } from "../engine/mat";
import { rng, canvasTex } from "../engine/tex";
import { treeGeo, treeMaterial } from "../scenes/bridge/parts";
import { L, glowSprite } from "./kit";
import { loadModels } from "./models";

const cg = (g: THREE.BufferGeometry, c: string | THREE.Color) => {
  const col = typeof c === "string" ? new THREE.Color(c) : c;
  const gg = g.index ? g.toNonIndexed() : g;
  const n = gg.attributes.position.count;
  const arr = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { arr[i * 3] = col.r; arr[i * 3 + 1] = col.g; arr[i * 3 + 2] = col.b; }
  gg.setAttribute("color", new THREE.BufferAttribute(arr, 3));
  if (!gg.attributes.uv) gg.setAttribute("uv", new THREE.BufferAttribute(new Float32Array(n * 2), 2));
  return gg;
};

export const PITCH = 40; // block pitch (street centre to street centre)
const STREET = 7;
const DEPTH = 8; // house depth

const WALL_SURF = `vec3 surf(vec3 wp, vec3 wn, vec2 uv){
  if(wn.y > 0.5) return vec3(0.9);
  vec2 p = abs(wn.z) > 0.5 ? wp.xy : wp.zy;
  float row = floor((p.y - 1.4) / 3.1);
  float fy = fract((p.y - 1.4) / 3.1);
  float fx = fract(p.x / 2.2);
  float win = step(0.0, p.y - 1.4) * step(0.22, fx) * step(fx, 0.62) * step(0.18, fy) * step(fy, 0.72);
  float frame = step(0.0, p.y - 1.4) * step(0.17, fx) * step(fx, 0.67) * step(0.12, fy) * step(fy, 0.78);
  vec3 c = vec3(1.0) * (0.95 + 0.08 * vnoise(p * 0.7));
  float base = 1.0 - step(1.1, p.y);
  c = mix(c, c * 0.78, base);
  c = mix(c, vec3(1.18), frame * (1.0 - win));
  float lit = step(0.93, h21(vec2(floor(p.x / 2.2), row)));
  float wv = h21(vec2(floor(p.x / 2.2) * 1.7, row * 3.1 + floor(wp.x + wp.z)));
  vec3 glassC = wv < 0.3 ? vec3(0.16, 0.18, 0.3) : wv < 0.55 ? vec3(0.42, 0.5, 0.7) : wv < 0.75 ? vec3(1.15, 1.08, 0.92) : vec3(0.3, 0.36, 0.54);
  c = mix(c, mix(glassC, vec3(1.25, 1.05, 0.6), lit * uNight), win);
  return c;
}`;

const TIMBER_SURF = `vec3 surf(vec3 wp, vec3 wn, vec2 uv){
  if(wn.y > 0.5) return vec3(0.9);
  vec2 p = abs(wn.z) > 0.5 ? wp.xy : wp.zy;
  vec3 c = vec3(1.08) * (0.95 + 0.06 * vnoise(p * 0.8));
  float fy = fract((p.y - 1.4) / 3.1); float fx = fract(p.x / 2.2);
  float beamH = step(fy, 0.07) + step(0.95, fy); float beamV = step(fx, 0.06) + step(0.94, fx);
  float diag = step(abs(fract(p.x / 2.2 + fy * 0.5) - 0.5), 0.03) * step(0.0, p.y - 1.4);
  float win = step(0.0, p.y - 1.4) * step(0.3, fx) * step(fx, 0.7) * step(0.25, fy) * step(fy, 0.68);
  vec3 beam = vec3(0.32, 0.2, 0.15);
  c = mix(c, beam / max(vec3(0.3), vec3(1.0)), clamp(beamH + beamV + diag * (1.0 - win), 0.0, 1.0));
  c = mix(c, vec3(0.28, 0.33, 0.5), win);
  float lit = step(0.93, h21(floor(vec2(p.x / 2.2, (p.y - 1.4) / 3.1))));
  c = mix(c, vec3(1.25, 1.05, 0.6), win * lit * uNight);
  return c;
}`;

const BRICK_SURF = `vec3 surf(vec3 wp, vec3 wn, vec2 uv){
  if(wn.y > 0.5) return vec3(0.9);
  vec2 p = abs(wn.z) > 0.5 ? wp.xy : wp.zy;
  float row = floor(p.y / 0.35); float o = mod(row, 2.0) * 0.35;
  vec2 f = fract(vec2((p.x + o) / 0.7, p.y / 0.35));
  float d = min(min(f.x, 1.0 - f.x) * 0.7, min(f.y, 1.0 - f.y) * 0.35);
  vec3 c = mix(vec3(1.0), vec3(0.86), h21(vec2(row, floor((p.x + o) / 0.7))));
  c = mix(c, vec3(1.5), 1.0 - smoothstep(0.0, 0.03, d));
  float fy = fract((p.y - 1.4) / 3.1); float fx = fract(p.x / 2.4);
  float win = step(0.0, p.y - 1.4) * step(0.28, fx) * step(fx, 0.66) * step(0.2, fy) * step(fy, 0.76);
  float arch = step(0.0, p.y - 1.4) * step(0.24, fx) * step(fx, 0.7) * step(0.76, fy) * step(fy, 0.84);
  c = mix(c, vec3(1.6), arch);
  c = mix(c, vec3(0.3, 0.35, 0.52) * 1.6, win);
  float lit = step(0.93, h21(floor(vec2(p.x / 2.4, (p.y - 1.4) / 3.1))));
  c = mix(c, vec3(1.9, 1.6, 0.9), win * lit * uNight);
  return c;
}`;

const WARE_SURF = `vec3 surf(vec3 wp, vec3 wn, vec2 uv){
  if(wn.y > 0.5) return vec3(0.9);
  vec2 p = abs(wn.z) > 0.5 ? wp.xy : wp.zy;
  vec3 c = vec3(1.0) * (0.92 + 0.08 * vnoise(p * 1.5));
  float fx = fract(p.x / 4.2); float fy = fract((p.y) / 3.4);
  float door = step(0.35, fx) * step(fx, 0.65) * step(0.08, fy) * step(fy, 0.85);
  c = mix(c, vec3(0.45, 0.3, 0.22), door);
  float plank = step(0.92, fract(p.x / 0.4)) * door; c = mix(c, c * 0.7, plank);
  float band = step(fract(p.y / 3.4), 0.05); c = mix(c, vec3(0.6), band);
  return c;
}`;

const ROOF_SURF = `vec3 surf(vec3 wp, vec3 wn, vec2 uv){
  float r = fract(wp.y * 2.6 + wp.x * 0.0);
  float t = fract((wp.x + wp.z) * 1.1 + floor(wp.y * 2.6) * 0.5);
  float line = smoothstep(0.0, 0.12, r) * smoothstep(1.0, 0.85, r);
  vec3 c = vec3(1.0) * (0.86 + 0.14 * line);
  c *= 0.94 + 0.1 * vnoise(wp.xz * 0.9);
  c *= 0.97 + 0.05 * step(0.5, t);
  return c;
}`;

export type CityWorld = {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  update: (t: number, p?: { crosses?: number; fall?: number; count?: number; pipes?: number; night?: number; quarterGlow?: number }) => void;
  board: THREE.Group | null;
  quarterCenter: THREE.Vector3;
  ready: Promise<void>;
};

// tiny townspeople atlas: 16 figures (8 x 2), 64x128 each: men, women, kids, workers, sailors, a nurse, a priest...
const peopleAtlas = () =>
  canvasTex(512, 512, (g) => {
    g.clearRect(0, 0, 512, 512);
    for (let pass = 0; pass < 2; pass++) {
    const ink = "#3e3941";
    const coats = ["#3b3f58", "#7a3a34", "#5b6e3e", "#6b5a7a", "#2f6f8a", "#8a6a3e", "#4a4a52", "#9a4a5a", "#c9a24a", "#2c3e6e", "#e8e4dc", "#a8603a", "#4f7a6a", "#7a2b52", "#26222b", "#5a7ab0"];
    for (let i = 0; i < 16; i++) {
      const cx = (i % 8) * 64 + 32, oy = Math.floor(i / 8) * 128 + pass * 256;
      const kind = i % 8; // 0 top hat, 1 dress, 2 cap worker, 3 bonnet dress, 4 sailor, 5 kid, 6 apron/basket woman, 7 bowler
      const kid = kind === 5; const s = kid ? 0.7 : 1; const base = oy + 124;
      g.save(); g.translate(cx, base); g.scale(s, s); g.translate(-cx, -base);
      g.lineWidth = 3; g.strokeStyle = ink; g.lineCap = "round";
      const dress = kind === 1 || kind === 3 || kind === 6;
      if (!dress) { g.strokeStyle = i % 3 ? "#2b2730" : "#5a3a28"; g.lineWidth = 6; g.beginPath(); g.moveTo(cx - 5, oy + 92); g.lineTo(cx - 6 + (i % 2) * 3, oy + 124); g.moveTo(cx + 5, oy + 92); g.lineTo(cx + 6 - (i % 2) * 3, oy + 124); g.stroke(); }
      g.strokeStyle = ink; g.lineWidth = 3;
      g.fillStyle = coats[i];
      g.beginPath();
      g.save(); g.strokeStyle = ink; g.lineWidth = 4; g.beginPath(); g.moveTo(cx - 11, oy + 58); g.lineTo(cx - 19 - (i % 2) * 4, oy + 88); g.moveTo(cx + 11, oy + 58); g.lineTo(cx + 18 + (i % 3) * 3, oy + 86 - (i % 4 === 3 ? 30 : 0)); g.stroke(); g.restore();
      g.beginPath();
      if (dress) { g.moveTo(cx - 9, oy + 52); g.lineTo(cx + 9, oy + 52); g.lineTo(cx + 18 + (i % 3) * 2, oy + 122); g.lineTo(cx - 18 - (i % 3) * 2, oy + 122); }
      else { const bw = kind === 4 ? 11 : 12 + (i % 3); g.moveTo(cx - bw, oy + 52); g.lineTo(cx + bw, oy + 52); g.lineTo(cx + bw + 1, oy + 98); g.lineTo(cx - bw - 1, oy + 98); }
      g.closePath(); g.fill(); g.stroke();
      if (kind === 4) { g.fillStyle = "#f4f0e6"; for (let k = 0; k < 3; k++) g.fillRect(cx - 11, oy + 60 + k * 10, 22, 4); }
      if (kind === 6) { g.fillStyle = "#f4efe2"; g.fillRect(cx - 8, oy + 64, 16, 40); g.strokeRect(cx - 8, oy + 64, 16, 40); g.fillStyle = "#b8864a"; g.beginPath(); g.ellipse(cx + 20, oy + 84, 10, 7, 0, 0, 7); g.fill(); g.stroke(); }
      if (kind === 2) { g.fillStyle = "#6a4a30"; g.fillRect(cx - 12, oy + 74, 24, 6); }
      // head
      g.fillStyle = "#fbf7f2"; g.beginPath(); g.ellipse(cx + (i % 3 - 1), oy + 36, 15 - (i % 2), 16, (i % 5 - 2) * 0.05, 0, 7); g.fill(); g.stroke();
      g.fillStyle = ink; g.strokeStyle = ink;
      if (pass === 0) { g.fillRect(cx - 6, oy + 35, 3, 4); g.fillRect(cx + 4, oy + 35, 3, 4); g.lineWidth = 2; g.beginPath(); g.moveTo(cx - 9, oy + 31); g.lineTo(cx - 3, oy + 29); g.moveTo(cx + 9, oy + 31); g.lineTo(cx + 3, oy + 29); g.stroke(); g.beginPath(); g.arc(cx, oy + 47, 3, Math.PI * 1.15, Math.PI * 1.85); g.stroke(); }
      else { g.lineWidth = 2.2; for (const ex of [-5, 6]) { g.beginPath(); g.moveTo(cx + ex - 3, oy + 33); g.lineTo(cx + ex + 3, oy + 39); g.moveTo(cx + ex + 3, oy + 33); g.lineTo(cx + ex - 3, oy + 39); g.stroke(); } g.beginPath(); g.ellipse(cx, oy + 46, 3, 2.5, 0, 0, 7); g.fill(); }
      g.lineWidth = 3;
      // headwear
      const hatC = ["#26222b", "#c94a5a", "#5a3a28", "#e8d8b8", "#f4f0e6", "#c9a24a", "#8a3a3a", "#2a2a36"][kind];
      g.fillStyle = hatC;
      if (kind === 0) { g.fillRect(cx - 10, oy + 6, 20, 16); g.fillRect(cx - 16, oy + 20, 32, 4); g.strokeRect(cx - 10, oy + 6, 20, 16); }
      else if (kind === 1 || kind === 6) { g.beginPath(); g.ellipse(cx, oy + 22, 17, 6, 0, 0, 7); g.fill(); g.stroke(); }
      else if (kind === 2) { g.beginPath(); g.ellipse(cx + 3, oy + 24, 16, 6, 0, Math.PI, 0); g.fill(); g.stroke(); g.fillRect(cx + 6, oy + 22, 14, 4); }
      else if (kind === 3) { g.beginPath(); g.ellipse(cx, oy + 30, 18, 18, 0, Math.PI, 0); g.fill(); g.stroke(); }
      else if (kind === 4) { g.beginPath(); g.ellipse(cx, oy + 22, 14, 5, 0, 0, 7); g.fill(); g.stroke(); }
      else if (kind === 7) { g.beginPath(); g.ellipse(cx, oy + 22, 15, 8, 0, Math.PI, 0); g.fill(); g.stroke(); g.fillRect(cx - 17, oy + 21, 34, 3); }
      else if (kind === 5) { g.fillStyle = "#5a3a28"; g.beginPath(); g.ellipse(cx, oy + 24, 14, 7, 0, Math.PI, 0); g.fill(); }
      g.restore();
    }
    }
  });

const PEOPLE_VS = `
  attribute vec3 iPos; attribute float iVar; attribute float iLie; attribute float iDir; attribute float iScale;
  uniform float uTime; uniform float uFall;
  varying vec2 vUv; varying float vDepth; varying float vDead;
  void main(){
    float fallen0 = step(0.5, clamp(uFall * 1.6 - iLie * 0.6, 0.0, 1.0) * step(0.0, iLie));
    vUv = vec2((uv.x + mod(iVar, 8.0)) / 8.0, (uv.y + 3.0 - floor(iVar / 8.0) - 2.0 * fallen0) / 4.0);
    vec3 camRight = normalize(vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]));
    vec3 camUp = normalize(vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]));
    float fall = clamp(uFall * 1.6 - iLie * 0.6, 0.0, 1.0) * step(0.0, iLie);
    float a = fall * 1.5708 * iDir;
    vec2 lp = vec2(position.x, position.y);
    lp = vec2(lp.x * cos(a) - lp.y * sin(a), lp.x * sin(a) + lp.y * cos(a));
    float walk = (1.0 - step(0.0, iLie) * step(0.01, uFall)) * floor(fract(uTime * 2.0 + iVar * 0.37) * 2.0) * 0.08;
    vec3 wp = iPos + camRight * lp.x * 1.8 * iScale + camUp * (lp.y + walk) * 1.8 * iScale;
    vDead = fall;
    vec4 mv = viewMatrix * vec4(wp, 1.0);
    vDepth = -mv.z;
    gl_Position = projectionMatrix * mv;
  }`;

export const buildCity = (W: number, H: number, opts: { mode: "hamburg" | "border"; seed?: number }): CityWorld => {
  const scene = new THREE.Scene();
  const R = rng(opts.seed ?? 11);
  const border = opts.mode === "border";
  scene.background = new THREE.Color("#b9d6ec");
  scene.fog = new THREE.Fog(new THREE.Color("#c9dfee"), 140, 760);
  const camera = new THREE.PerspectiveCamera(40, W / H, 1, 4000);
  const hemi = new THREE.HemisphereLight("#eee6f6", "#b0a090", 1.9);
  scene.add(hemi);
  const sun = new THREE.DirectionalLight("#fff0d6", 2.7);
  sun.position.set(-120, 220, 140); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow.camera, { left: -260, right: 260, top: 260, bottom: -260, near: 1, far: 900 });
  sun.shadow.bias = -0.0006;
  scene.add(sun, sun.target);
  const uNight = { value: 0 };

  // ---- ground: cobbled streets, courtyards (grass / dirt), squares ----
  const RIVER_Z0 = border ? 1e9 : -230, RIVER_Z1 = -330;
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(2400, 2400), proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){
    float P = ${PITCH.toFixed(1)};
    vec2 q = mod(wp.xz + P*0.5, P) - P*0.5;
    float street = 1.0 - step(${(STREET / 2).toFixed(2)}, min(abs(q.x - P*0.5 + P*0.5), 99.0));
    float inner = step(${(STREET / 2 + DEPTH).toFixed(2)}, P*0.5 - abs(q.x)) * step(${(STREET / 2 + DEPTH).toFixed(2)}, P*0.5 - abs(q.y));
    vec2 bi = floor((wp.xz + P*0.5)/P);
    float hh = h21(bi);
    vec3 cob = hexc(184.,170.,152.);
    vec2 cs = fract(wp.xz*1.6); cob *= 0.9 + 0.1*step(0.12, min(cs.x, cs.y)) + 0.05*vnoise(wp.xz*3.0);
    vec3 yard = mix(hexc(132.,176.,88.), hexc(170.,150.,112.), step(0.62, hh));
    yard *= 0.92 + 0.12*fbm(wp.xz*0.15);
    vec3 c = mix(cob, yard, inner);
    float edge = smoothstep(0.0, 0.5, abs(abs(q.x) - ${(STREET / 2).toFixed(2)})) * smoothstep(0.0, 0.5, abs(abs(q.y) - ${(STREET / 2).toFixed(2)}));
    c *= 0.9 + 0.1 * edge;
    // quay and river
    float qz = ${RIVER_Z0.toFixed(1)};
    if (wp.z < qz + 6.0 && wp.z > qz - 4.0) c = hexc(196.,186.,170.) * (0.92 + 0.08*step(0.1, fract(wp.x*0.5)));
    return c;
  }`));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);

  // ---- river (hamburg mode) ----
  const uTime = { value: 0 };
  if (!border) {
    const water = new THREE.Mesh(new THREE.PlaneGeometry(2400, RIVER_Z0 - RIVER_Z1 + 600), proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){
      vec3 c = mix(hexc(112.,156.,190.), hexc(146.,184.,212.), smoothstep(-0.2, 0.9, fbm(vec2(wp.x*0.02, wp.z*0.05 - uTime*0.05))));
      float d = vnoise(vec2(wp.x*0.5 - uTime*0.4, wp.z*2.2));
      c = mix(c, vec3(0.95,0.97,1.0), smoothstep(0.95,0.975,d)*0.7);
      float qd = ${RIVER_Z0.toFixed(1)} - 4.0 - wp.z;
      c = mix(c * 0.82, c, smoothstep(0.0, 8.0, qd));
      return c; }`, { uTime }, {}, 0.12));
    water.rotation.x = -Math.PI / 2; water.position.set(0, 0.3, (RIVER_Z0 - 4 + RIVER_Z1 - 600) / 2); water.receiveShadow = true; scene.add(water);
    // quay wall
    const quay = new THREE.Mesh(new THREE.BoxGeometry(2400, 2.4, 2), L("#9a8a7a")); quay.position.set(0, -0.6, RIVER_Z0 - 4); scene.add(quay);
  }

  // ---- houses (merged) ----
  const walls: THREE.BufferGeometry[] = [], wallsT: THREE.BufferGeometry[] = [], wallsB: THREE.BufferGeometry[] = [], wallsW: THREE.BufferGeometry[] = [], roofs: THREE.BufferGeometry[] = [], darks: THREE.BufferGeometry[] = [];
  const wallCols = border
    ? ["#e8d9bd", "#d9c39f", "#efe2c8", "#cfd8c4", "#e6cfb6", "#d8c8b0", "#c9d2dc", "#e9d4a8"]
    : ["#e8d9bd", "#d9b48a", "#efe2c8", "#c9a07a", "#e6cfb6", "#b9c8b0", "#c9d2dc", "#e9d4a8", "#c87a5a", "#d6a46a"];
  const roofCols = ["#a54a38", "#8c3c34", "#b35a40", "#6a5a6a", "#7a4a3a", "#4f6e6a"];
  const roofTops: { x: number; y: number; z: number; ry: number; side: number; clean: boolean }[] = [];
  const QX0 = -PITCH, QX1 = 0, QZ0 = 0, QZ1 = PITCH; // clean quarter block (border mode), Hamburg side
  const quarterCenter = new THREE.Vector3((QX0 + QX1) / 2, 0, (QZ0 + QZ1) / 2);
  const inQuarter = (x: number, z: number) => border && x > QX0 && x < QX1 && z > QZ0 && z < QZ1;
  const VFLOORS = [3, 4, 2, 5];
  const glbInst: { v: number; m: THREE.Matrix4; c: THREE.Color }[] = [];
  const NEAR = 110;
  const house = (cx: number, cz: number, w: number, ry: number, h: number, gableToStreet: boolean) => {
    if (Math.abs(cx) < NEAR && Math.abs(cz) < NEAR && (border || cz > RIVER_Z0 + 8)) {
      const fl = Math.round((h - 1.4) / 3.1);
      let cand = border ? (cx > 0 ? [1, 3] : [0, 2]) : [0, 1, 2, 3];
      const v = cand.reduce((a, b) => (Math.abs(VFLOORS[b] - fl) < Math.abs(VFLOORS[a] - fl) ? b : a), cand[Math.floor(R() * cand.length)]);
      const vv = R() < 0.3 ? cand[Math.floor(R() * cand.length)] : v;
      const m = new THREE.Matrix4().makeTranslation(cx, 0, cz).multiply(new THREE.Matrix4().makeRotationY(ry + Math.PI)).multiply(new THREE.Matrix4().makeScale(w / 5, 1, 1));
      const tint = new THREE.Color(1, 1, 1).lerp(new THREE.Color(wallCols[Math.floor(R() * wallCols.length)]), 0.3).multiplyScalar(1.08);
      glbInst.push({ v: vv, m, c: tint });
      const H = 1.4 + VFLOORS[vv] * 3.1;
      const top = new THREE.Vector3(0, H + 3.3 + 0.2, 0).applyMatrix4(m);
      roofTops.push({ x: top.x, y: top.y, z: top.z, ry, side: Math.sign(cx) || -1, clean: inQuarter(cx, cz) });
      return;
    }
    const m = new THREE.Matrix4().makeRotationY(ry).setPosition(cx, 0, cz);
    const wc = new THREE.Color(wallCols[Math.floor(R() * wallCols.length)]);
    const rcs = border ? (cx > 0 ? ["#3f7f86", "#2f8f9a", "#4f6e7a", "#5a7a8a", "#3a6a70"] : ["#a54a38", "#8c3c34", "#b35a40", "#c0603e", "#7a4a3a"]) : roofCols;
    const rc = new THREE.Color(rcs[Math.floor(R() * rcs.length)]);
    const ft = R(); const nearQuay = !border && cz < RIVER_Z0 + PITCH * 1.2;
    const bucket = nearQuay && ft < 0.55 ? wallsW : ft < 0.42 ? walls : ft < 0.7 ? wallsT : wallsB;
    const wcol = bucket === wallsB ? new THREE.Color(["#b5583e", "#a04a36", "#c0684a"][Math.floor(R() * 3)]) : bucket === wallsW ? new THREE.Color(["#8a5a42", "#7a4a3a", "#9a6a4a"][Math.floor(R() * 3)]) : wc;
    const b = new THREE.BoxGeometry(w, h, DEPTH); b.translate(0, h / 2, 0); b.applyMatrix4(m); bucket.push(cg(b, wcol));
    // roof prism
    const span = gableToStreet ? w : DEPTH, len = gableToStreet ? DEPTH : w;
    const rh = span * (0.55 + R() * 0.25);
    const s = new THREE.Shape(); s.moveTo(-span / 2 - 0.35, 0); s.lineTo(0, rh); s.lineTo(span / 2 + 0.35, 0); s.closePath();
    const rg = new THREE.ExtrudeGeometry(s, { depth: len + 0.5, bevelEnabled: false }); rg.translate(0, 0, -(len + 0.5) / 2);
    if (!gableToStreet) rg.rotateY(Math.PI / 2);
    rg.translate(0, h, 0); rg.applyMatrix4(m); roofs.push(cg(rg, rc));
    if (gableToStreet) { // gable wall triangle at the street face (wall colour)
      const gs = new THREE.Shape(); gs.moveTo(-w / 2, 0); gs.lineTo(0, rh * 0.98); gs.lineTo(w / 2, 0); gs.closePath();
      const gg = new THREE.ShapeGeometry(gs); gg.translate(0, h, DEPTH / 2 + 0.01); gg.applyMatrix4(m); bucket.push(cg(gg, wcol));
    }
    // chimney
    if (R() < 0.7) { const c = new THREE.BoxGeometry(0.9, 2.4, 0.9); c.translate((R() - 0.5) * w * 0.5, h + rh * 0.6, (R() - 0.5) * 2); c.applyMatrix4(m); darks.push(cg(c, new THREE.Color("#8a5a48"))); }
    if (bucket === walls && R() < 0.5) { const shc = new THREE.Color(["#3f7f6a", "#7a3a34", "#2f5a7a"][Math.floor(R() * 3)]); for (let fl = 0; fl < Math.floor((h - 1.4) / 3.1); fl++) for (let k = 0; k < Math.floor(w / 2.2); k++) { const x0 = -w / 2 + k * 2.2 + 0.25; const sb = new THREE.BoxGeometry(0.28, 1.6, 0.08); sb.translate(x0, 1.4 + fl * 3.1 + 1.4, DEPTH / 2 + 0.05); sb.applyMatrix4(m); darks.push(cg(sb, shc)); } }
    // door
    const d = new THREE.BoxGeometry(1.2, 2.2, 0.1); d.translate((R() - 0.5) * (w - 2), 1.1, DEPTH / 2 + 0.06); d.applyMatrix4(m); darks.push(cg(d, new THREE.Color("#4a3428")));
    const top = new THREE.Vector3(0, h + rh + 0.15, 0).applyMatrix4(m);
    roofTops.push({ x: top.x, y: top.y, z: top.z, ry, side: Math.sign(cx) || -1, clean: inQuarter(cx, cz) });
  };
  const NB = border ? 7 : 8;
  const zMin = border ? -6 : -5, zMax = border ? 6 : 6;
  for (let bx = -NB; bx < NB; bx++) for (let bz = zMin; bz < zMax; bz++) {
    const x0 = bx * PITCH + PITCH / 2, z0 = bz * PITCH + PITCH / 2; // block centre
    if (!border && z0 - PITCH / 2 < RIVER_Z0 + 8) continue;
    if (!border && bx === 0 && bz === -1) continue; // the square with the notice board
    if (border && bx === 1 && bz === -1) continue; // waterworks site (Altona side)
    const half = PITCH / 2 - STREET / 2; // from block centre to house front
    // four sides; houses along each side
    for (let side = 0; side < 4; side++) {
      const ry = side * Math.PI / 2;
      let u = -half + DEPTH;
      while (u < half - DEPTH - 0.5) {
        const w = Math.min(half - DEPTH - u, 4 + R() * 3.4);
        if (w < 2.5) break;
        const lx = u + w / 2, lz = half - DEPTH / 2; // local (facing +z = street)
        const cx = x0 + lx * Math.cos(ry) + lz * Math.sin(ry), cz = z0 - lx * Math.sin(ry) + lz * Math.cos(ry);
        house(cx, cz, w - 0.1, ry, 1.4 + 3.1 * (1 + Math.floor(Math.pow(R(), 0.8) * 5)), R() < 0.6);
        u += w;
      }
      // corner house
      const lx = -half + DEPTH / 2, lz = half - DEPTH / 2;
      const cx = x0 + lx * Math.cos(ry) + lz * Math.sin(ry), cz = z0 - lx * Math.sin(ry) + lz * Math.cos(ry);
      house(cx, cz, DEPTH, ry, 11 + R() * 3, false);
    }
  }
  const wallMat = proceduralLambert(WALL_SURF, { uNight }, { vertexColors: true });
  const timberMat = proceduralLambert(TIMBER_SURF, { uNight }, { vertexColors: true });
  const brickMat = proceduralLambert(BRICK_SURF, { uNight }, { vertexColors: true });
  const wareMat = proceduralLambert(WARE_SURF, {}, { vertexColors: true });
  const roofMat = proceduralLambert(ROOF_SURF, {}, { vertexColors: true });
  const darkMat = new THREE.MeshLambertMaterial({ vertexColors: true });
  for (const [geos, mat] of [[walls, wallMat], [wallsT, timberMat], [wallsB, brickMat], [wallsW, wareMat], [roofs, roofMat], [darks, darkMat]] as [THREE.BufferGeometry[], THREE.Material][]) {
    if (!geos.length) continue;
    const mesh = new THREE.Mesh(mergeGeometries(geos), mat); mesh.castShadow = true; mesh.receiveShadow = true; scene.add(mesh);
  }

  // ---- street props: water pumps (the story!), gas lamps, carts, barrels ----
  const props: THREE.BufferGeometry[] = [];
  const P = (g: THREE.BufferGeometry, c: string, x: number, y: number, z: number, ry = 0) => { g.rotateY(ry); g.translate(x, y, z); props.push(cg(g, c)); };
  for (let bx = -NB; bx <= NB; bx++) for (let bz = zMin; bz <= zMax; bz++) {
    const sx = bx * PITCH, sz = bz * PITCH;
    if (!border && sz < RIVER_Z0 + 4) continue;
    const r = R();
    if (r < 0.45) { P(new THREE.CylinderGeometry(0.35, 0.45, 2.6, 10), "#3f6f5a", sx + 2.5, 1.3, sz + 2.5); P(new THREE.BoxGeometry(1.4, 0.18, 0.18), "#2f5a4a", sx + 3.1, 2.3, sz + 2.5); P(new THREE.CylinderGeometry(0.6, 0.6, 0.3, 12), "#8a8a92", sx + 2.5, 0.15, sz + 3.3); }
    if (r > 0.3) { P(new THREE.CylinderGeometry(0.12, 0.16, 5, 6), "#2b2a33", sx - 3.0, 2.5, sz - 3.0); P(new THREE.BoxGeometry(0.7, 0.8, 0.7), "#f0d48a", sx - 3.0, 5.2, sz - 3.0); }
    if (R() < 0.3) { const ox = sx + (R() - 0.5) * 20, oz = sz + 1.5; P(new THREE.BoxGeometry(3.2, 0.9, 1.6), "#8a5a32", ox, 1.2, oz); for (const d of [-1.1, 1.1]) P(new THREE.CylinderGeometry(0.6, 0.6, 0.15, 12).rotateX(Math.PI / 2), "#5a3a22", ox + d, 0.6, oz + 0.85); }
    if (R() < 0.35) for (let k = 0; k < 3; k++) P(new THREE.CylinderGeometry(0.45, 0.4, 1.1, 10), "#9a6a3a", sx + 3.2 + k * 0.95, 0.55, sz - 3.4);
  }
  if (props.length) { const pm = new THREE.Mesh(mergeGeometries(props), new THREE.MeshLambertMaterial({ vertexColors: true })); pm.castShadow = true; pm.receiveShadow = true; scene.add(pm); }

  // ---- courtyard trees ----
  const tp: THREE.Vector3[] = [];
  for (let bx = -NB; bx < NB; bx++) for (let bz = zMin; bz < zMax; bz++) {
    const x0 = bx * PITCH + PITCH / 2, z0 = bz * PITCH + PITCH / 2;
    if (!border && z0 - PITCH / 2 < RIVER_Z0 + 8) continue;
    const n = (!border && bx === 0 && bz === -1) ? 0 : Math.floor(R() * 3);
    for (let k = 0; k < n; k++) tp.push(new THREE.Vector3(x0 + (R() - 0.5) * 10, 0, z0 + (R() - 0.5) * 10));
  }
  const tmat = treeMaterial(false);
  [0, 1, 2].forEach((vi) => {
    const list = tp.filter((_, i) => i % 3 === vi); if (!list.length) return;
    const im = new THREE.InstancedMesh(treeGeo("round", 300 + vi), tmat, list.length);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion();
    list.forEach((p, i) => { q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), R() * 6.28); m4.compose(p, q, new THREE.Vector3().setScalar(1.6 + R() * 0.8)); im.setMatrixAt(i, m4); });
    im.castShadow = true; im.receiveShadow = true; scene.add(im);
  });

  // ---- landmarks ----
  const church = (x: number, z: number, s: number) => {
    const g = new THREE.Group();
    const stone = L("#d8c9ad"), cu = L("#5fae96");
    g.add(new THREE.Mesh(new THREE.BoxGeometry(9, 34, 9), stone)); g.children[0].position.y = 17;
    const b2 = new THREE.Mesh(new THREE.BoxGeometry(7, 10, 7), stone); b2.position.y = 39; g.add(b2);
    const dome = new THREE.Mesh(new THREE.CylinderGeometry(2.6, 4.2, 8, 8), cu); dome.position.y = 48; g.add(dome);
    const sp = new THREE.Mesh(new THREE.ConeGeometry(2.2, 16, 8), cu); sp.position.y = 60; g.add(sp);
    const clock = new THREE.Mesh(new THREE.CircleGeometry(2.2, 20), L("#f4ecd8")); clock.position.set(0, 30, 4.55); g.add(clock);
    const nave = new THREE.Mesh(new THREE.BoxGeometry(20, 18, 30), stone); nave.position.set(0, 9, -19); g.add(nave);
    const nr = new THREE.Mesh(new THREE.CylinderGeometry(0.01, 12, 9, 4, 1), L("#5fae96")); nr.rotation.y = Math.PI / 4; nr.scale.set(1, 1, 1.8); nr.position.set(0, 22.5, -19); g.add(nr);
    g.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    g.position.set(x, 0, z); g.scale.setScalar(s); scene.add(g);
  };
  if (!border) { church(-PITCH * 2.5, -PITCH * 2.5, 1.15); church(PITCH * 3.5, PITCH * 1.5, 0.9); }
  else church(-PITCH * 3.5, -PITCH * 2.5, 1.0);

  // ships + cranes on the Elbe
  if (!border) {
    for (let i = 0; i < 9; i++) {
      const g = new THREE.Group();
      const len = 16 + R() * 10;
      const hull = new THREE.Mesh(new THREE.BoxGeometry(len, 3, 5), L(i % 2 ? "#3a3440" : "#6a2e2a")); hull.position.y = 1.2; g.add(hull);
      const deck = new THREE.Mesh(new THREE.BoxGeometry(len * 0.9, 0.4, 4.4), L("#c9a46a")); deck.position.y = 2.9; g.add(deck);
      const nm = 1 + Math.floor(R() * 2);
      for (let k = 0; k < nm; k++) {
        const mx = (k - (nm - 1) / 2) * len * 0.35;
        const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.25, 15, 6), L("#5a3a22")); mast.position.set(mx, 10, 0); g.add(mast);
        const sail = new THREE.Mesh(new THREE.PlaneGeometry(6, 7), L("#f4efe2", { side: THREE.DoubleSide })); sail.position.set(mx, 11, 0.3); sail.rotation.y = Math.PI / 2 + 0.2; g.add(sail);
      }
      if (i % 3 === 0) { const st = new THREE.Mesh(new THREE.CylinderGeometry(1, 1.1, 6, 10), L("#c94a3a")); st.position.set(len * 0.15, 6, 0); g.add(st); }
      g.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
      g.position.set(-260 + i * 62 + R() * 20, 0, RIVER_Z0 - 20 - R() * 60); g.rotation.y = (R() - 0.5) * 0.3; scene.add(g);
    }
    for (let i = 0; i < 7; i++) {
      const g = new THREE.Group(); const m = L("#7a3a2e");
      const tw = new THREE.Mesh(new THREE.BoxGeometry(2, 14, 2), m); tw.position.y = 7; g.add(tw);
      const jib = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 14), m); jib.position.set(0, 14, -5); jib.rotation.x = -0.35; g.add(jib);
      g.position.set(-220 + i * 70, 0, RIVER_Z0 - 2); g.traverse((o: any) => { if (o.isMesh) o.castShadow = true; }); scene.add(g);
    }
  }

  // ---- crosses on roofs (instanced) ----
  // black mourning flags on the roofs of sick houses (in-world, instead of UI crosses)
  const crossTex = canvasTex(128, 128, (g) => { g.clearRect(0, 0, 128, 128); g.strokeStyle = "#141017"; g.lineWidth = 7; g.lineCap = "round"; g.beginPath(); g.moveTo(40, 124); g.lineTo(40, 8); g.stroke(); g.fillStyle = "#1c1a22"; g.beginPath(); g.moveTo(42, 10); g.quadraticCurveTo(80, 4, 112, 18); g.quadraticCurveTo(96, 36, 116, 56); g.quadraticCurveTo(80, 44, 42, 54); g.closePath(); g.fill(); g.lineWidth = 4; g.stroke(); });
  const crossCand = roofTops.filter((r) => !r.clean && (!border || r.x < -2));
  const crossOrder = crossCand.map(() => R());
  const crossIM = new THREE.InstancedMesh(new THREE.PlaneGeometry(3.6, 3.6), new THREE.MeshBasicMaterial({ map: crossTex, transparent: true, depthWrite: false }), crossCand.length);
  crossIM.userData.ndHide = true; crossIM.frustumCulled = false; scene.add(crossIM);
  const setCrosses = (k: number, camQ: THREE.Quaternion) => {
    const m4 = new THREE.Matrix4(), zero = new THREE.Vector3(0, 0, 0), one = new THREE.Vector3(1, 1, 1);
    crossCand.forEach((r, i) => {
      const vis = crossOrder[i] < k * 0.55; // ~55 % of houses get a cross at full count
      const pop = vis ? Math.min(1, (k * 0.55 - crossOrder[i]) * 30) : 0;
      m4.compose(new THREE.Vector3(r.x, r.y + 0.6, r.z), camQ, pop > 0 ? one.clone().multiplyScalar(pop * (pop < 1 ? 1.3 : 1)) : zero);
      crossIM.setMatrixAt(i, m4);
    });
    crossIM.instanceMatrix.needsUpdate = true;
  };

  // ---- townspeople ----
  const ppos: number[] = [], pvar: number[] = [], plie: number[] = [], pdir: number[] = [], pscl: number[] = [];
  const addPerson = (x: number, z: number, lie0: boolean) => { const lie = lie0 && !inQuarter(x, z) && !(border && x > 2); ppos.push(x, 0, z); pvar.push(Math.floor(R() * 16)); pscl.push(0.85 + R() * 0.3); plie.push(lie ? R() * 0.9 : -1); pdir.push(R() < 0.5 ? 1 : -1); };
  let idx = 0;
  for (let bx = -NB; bx <= NB; bx++) for (let bz = zMin; bz <= zMax; bz++) {
    const sx = bx * PITCH, sz = bz * PITCH; // street crossing
    if (!border && sz < RIVER_Z0 + 4) continue;
    for (let k = 0; k < 9; k++) {
      const along = (R() - 0.5) * (PITCH - 4);
      const off = (R() - 0.5) * (STREET - 1.5);
      if (R() < 0.5) addPerson(sx + off, sz + along, idx++ % 2 === 1);
      else addPerson(sx + along, sz + off, idx++ % 2 === 1);
    }
  }
  if (!border) for (let k = 0; k < 160; k++) addPerson(PITCH / 2 + (R() - 0.5) * 30, -PITCH / 2 + 2 + R() * 14, idx++ % 2 === 1); // square crowd
  if (!border) for (let k = 0; k < 220; k++) addPerson((R() - 0.5) * 560, RIVER_Z0 + 1 + R() * 3, idx++ % 2 === 1); // quay
  const quad = new THREE.PlaneGeometry(1, 2); quad.translate(0, 1, 0);
  const pg = new THREE.InstancedBufferGeometry(); pg.index = quad.index; pg.attributes.position = quad.attributes.position; pg.attributes.uv = quad.attributes.uv;
  pg.setAttribute("iPos", new THREE.InstancedBufferAttribute(new Float32Array(ppos), 3));
  pg.setAttribute("iVar", new THREE.InstancedBufferAttribute(new Float32Array(pvar), 1));
  pg.setAttribute("iLie", new THREE.InstancedBufferAttribute(new Float32Array(plie), 1));
  pg.setAttribute("iDir", new THREE.InstancedBufferAttribute(new Float32Array(pdir), 1));
  pg.setAttribute("iScale", new THREE.InstancedBufferAttribute(new Float32Array(pscl), 1));
  pg.instanceCount = pvar.length;
  const uFall = { value: 0 };
  const pmat = new THREE.ShaderMaterial({
    uniforms: { map: { value: peopleAtlas() }, uTime, uFall, fogColor: { value: (scene.fog as THREE.Fog).color }, fogNear: { value: 140 }, fogFar: { value: 760 } },
    vertexShader: PEOPLE_VS,
    fragmentShader: `uniform sampler2D map; uniform vec3 fogColor; uniform float fogNear, fogFar; varying vec2 vUv; varying float vDepth; varying float vDead;
      void main(){ vec4 c = texture2D(map, vUv, 1.0); if(c.a < 0.05) discard; vec3 col = pow(c.rgb, vec3(2.2));
        col = mix(col, col*0.55 + vec3(0.08), vDead*0.6);
        col = mix(col, fogColor, smoothstep(fogNear, fogFar, vDepth)); gl_FragColor = vec4(col, smoothstep(0.2, 0.7, c.a)); }`,
    side: THREE.DoubleSide, alphaToCoverage: true,
  });
  const people = new THREE.Mesh(pg, pmat); people.frustumCulled = false; people.userData.ndHide = true; scene.add(people);

  // ---- notice board on the square (hamburg) ----
  let board: THREE.Group | null = null;
  let boardTex: THREE.CanvasTexture | null = null;
  let lastCount = -1;
  const drawBoard = (n: number) => {
    const c = boardTex!.image as HTMLCanvasElement; const g = c.getContext("2d")!;
    g.fillStyle = "#f2e8d2"; g.fillRect(0, 0, c.width, c.height);
    g.strokeStyle = "#3e3941"; g.lineWidth = 16; g.strokeRect(8, 8, c.width - 16, c.height - 16);
    g.fillStyle = "#c0392b"; g.fillRect(24, 24, c.width - 48, 120);
    g.fillStyle = "#fff6e6"; g.font = "bold 92px Georgia"; g.textAlign = "center"; g.fillText("ХОЛЕРА · 1892", c.width / 2, 116);
    g.fillStyle = "#3e3941"; g.font = "bold 70px Georgia"; g.fillText("ЗАБОЛЕЛИ", c.width / 2, 230);
    g.font = "bold 190px Georgia"; g.fillText(n.toLocaleString("ru-RU").replace(/ /g, " "), c.width / 2, 430);
    boardTex!.needsUpdate = true;
  };
  if (!border) {
    board = new THREE.Group();
    const cv = document.createElement("canvas"); cv.width = 1024; cv.height = 512;
    boardTex = new THREE.CanvasTexture(cv); boardTex.colorSpace = THREE.SRGBColorSpace; boardTex.anisotropy = 8;
    drawBoard(0);
    const panel = new THREE.Mesh(new THREE.BoxGeometry(20, 10, 0.6), [L("#6a4426"), L("#6a4426"), L("#6a4426"), L("#6a4426"), new THREE.MeshLambertMaterial({ map: boardTex, emissive: new THREE.Color(1, 1, 1), emissiveMap: boardTex, emissiveIntensity: 0.15 }), L("#6a4426")]);
    panel.position.y = 9; board.add(panel);
    for (const sx of [-8, 8]) { const post = new THREE.Mesh(new THREE.BoxGeometry(0.9, 9, 0.9), L("#5a3a22")); post.position.set(sx, 4.5, -0.2); board.add(post); }
    const roofB = new THREE.Mesh(new THREE.BoxGeometry(21.5, 0.8, 2.2), L("#8c3c34")); roofB.position.set(0, 14.4, 0.2); board.add(roofB);
    board.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    board.position.set(PITCH / 2, 0, -PITCH / 2 - 4); scene.add(board);
  }

  // ---- border mode: border line, flags, waterworks, pipe, quarter glow ----
  let pipes: THREE.Group | null = null;
  let qGlow: THREE.Sprite | null = null;
  let qRing: THREE.Mesh | null = null;
  if (border) {
    const stones = new THREE.Group();
    for (let z = -260; z < 260; z += 6) { const s = new THREE.Mesh(new THREE.BoxGeometry(0.6, 1.0, 0.6), L("#e8e2d4")); s.position.set(0, 0.5, z); stones.add(s); }
    scene.add(stones);
    const paint = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 520), new THREE.MeshBasicMaterial({ color: "#f6f2e6" })); paint.rotation.x = -Math.PI / 2; paint.position.y = 0.05; paint.userData.ndHide = true; scene.add(paint);
    const banner = (text: string, col: string, x: number, z: number) => {
      const t = canvasTex(512, 256, (g, w, h) => { g.fillStyle = col; g.fillRect(0, 0, w, h); g.strokeStyle = "#3e3941"; g.lineWidth = 14; g.strokeRect(7, 7, w - 14, h - 14); g.fillStyle = "#fff8ea"; g.font = "bold 84px Georgia"; g.textAlign = "center"; g.fillText(text, w / 2, h / 2 + 30); });
      const g = new THREE.Group();
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.4, 26, 8), L("#3e3941")); pole.position.y = 13; g.add(pole);
      const fl = new THREE.Mesh(new THREE.PlaneGeometry(16, 8), new THREE.MeshLambertMaterial({ map: t, side: THREE.DoubleSide, emissive: new THREE.Color(1, 1, 1), emissiveMap: t, emissiveIntensity: 0.15 })); fl.position.set(x < 0 ? -8.4 : 8.4, 21, 0); g.add(fl);
      g.position.set(x, 0, z); g.traverse((o: any) => { if (o.isMesh) o.castShadow = true; }); scene.add(g);
    };
    banner("ГАМБУРГ", "#c0392b", -1.5, -PITCH * 1.5); banner("АЛЬТОНА", "#2f8f9a", 1.5, -PITCH * 1.5);
    banner("ГАМБУРГ", "#c0392b", -1.5, PITCH * 2.5); banner("АЛЬТОНА", "#2f8f9a", 1.5, PITCH * 2.5);
    // Altona waterworks: sand-filter basins in the empty block (bx=1,bz=-1)
    const wx = PITCH * 1.5, wz = -PITCH / 2;
    for (let i = 0; i < 3; i++) for (let j = 0; j < 2; j++) {
      const rim = new THREE.Mesh(new THREE.BoxGeometry(9, 1.6, 9), L("#d8cbb4")); rim.position.set(wx - 10 + i * 10, 0.8, wz - 5 + j * 10); scene.add(rim);
      const sand = new THREE.Mesh(new THREE.PlaneGeometry(7.6, 7.6), L("#e2c890")); sand.rotation.x = -Math.PI / 2; sand.position.set(wx - 10 + i * 10, 1.62, wz - 5 + j * 10); scene.add(sand);
      const wat = new THREE.Mesh(new THREE.PlaneGeometry(7.6, 7.6 * (j ? 0.5 : 1)), new THREE.MeshLambertMaterial({ color: "#7fb4da", emissive: new THREE.Color("#1a4a70") })); wat.rotation.x = -Math.PI / 2; wat.position.set(wx - 10 + i * 10, 1.66, wz - 5 + j * 10 + (j ? 1.9 : 0)); scene.add(wat);
    }
    const ww = new THREE.Mesh(new THREE.BoxGeometry(10, 8, 7), L("#b8603e")); ww.position.set(wx + 6, 4, wz + 9); ww.castShadow = true; scene.add(ww);
    const ch = new THREE.Mesh(new THREE.CylinderGeometry(0.9, 1.1, 16, 10), L("#8a4a38")); ch.position.set(wx + 9, 8, wz + 7); ch.castShadow = true; scene.add(ch);
    // pipe Altona works -> under the border -> the clean quarter
    pipes = new THREE.Group();
    const pm = new THREE.MeshBasicMaterial({ color: "#5fc0ff", depthTest: false, depthWrite: false, transparent: true, opacity: 0.95 });
    const curve = new THREE.CatmullRomCurve3([[wx - 10, 1.2, wz + 2], [wx - 22, 1.2, wz + 2], [8, 1.2, wz + 4], [-2, 1.2, 4], [-STREET / 2 - 1, 1.2, (QZ0 + QZ1) / 2 - 6], [(QX0 + QX1) / 2, 1.2, (QZ0 + QZ1) / 2]].map((p) => new THREE.Vector3(p[0], p[1], p[2])));
    const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 120, 1.6, 10), pm); tube.userData.curve = curve; tube.userData.ndHide = true; tube.renderOrder = 10; pipes.add(tube);
    const core = new THREE.Mesh(new THREE.TubeGeometry(curve, 120, 0.7, 8), new THREE.MeshBasicMaterial({ color: "#e8f8ff", depthTest: false, depthWrite: false, transparent: true })); core.userData.ndHide = true; core.renderOrder = 11; pipes.add(core);
    pipes.visible = false; scene.add(pipes);
    qGlow = glowSprite("rgba(255,240,170,0.8)", PITCH * 1.9); qGlow.position.set(quarterCenter.x, 16, quarterCenter.z); qGlow.userData.ndHide = true; scene.add(qGlow);
  }

  const update: CityWorld["update"] = (t, p = {}) => {
    uTime.value = t;
    uFall.value = p.fall ?? 0;
    uNight.value = p.night ?? 0;
    setCrosses(p.crosses ?? 0, camera.quaternion);
    if (board && p.count !== undefined) { const n = Math.round(p.count); if (n !== lastCount) { drawBoard(n); lastCount = n; } }
    if (pipes) { pipes.visible = (p.pipes ?? 0) > 0; const tube = pipes.children[0] as THREE.Mesh; const k = p.pipes ?? 0; for (const ch of pipes.children) { const gg = (ch as THREE.Mesh).geometry as THREE.BufferGeometry; gg.setDrawRange(0, Math.floor(k * gg.index!.count / 6) * 6); } }
    if (qGlow) qGlow.material.opacity = p.quarterGlow ?? 0;
    if (qRing) { (qRing.material as THREE.MeshBasicMaterial).opacity = p.quarterGlow ?? 0; qRing.visible = (p.quarterGlow ?? 0) > 0.01; }
  };
  const ready = loadModels(["house0", "house1", "house2", "house3"]).then((mods) => {
    for (let v = 0; v < 4; v++) {
      const list = glbInst.filter((q) => q.v === v); if (!list.length) continue;
      let mesh: THREE.Mesh | null = null; (mods as any)["house" + v].traverse((o: any) => { if (o.isMesh && !mesh) mesh = o; });
      if (!mesh) continue;
      const src = mesh as THREE.Mesh; src.updateWorldMatrix(true, false);
      const geo = src.geometry.clone(); geo.applyMatrix4(src.matrixWorld);
      const im = new THREE.InstancedMesh(geo, new THREE.MeshLambertMaterial({ vertexColors: true }), list.length);
      list.forEach((q, i) => { im.setMatrixAt(i, q.m); im.setColorAt(i, q.c); });
      im.castShadow = true; im.receiveShadow = true; im.frustumCulled = false; scene.add(im);
    }
  });
  return { scene, camera, update, board, quarterCenter, ready };
};
