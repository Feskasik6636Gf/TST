// «Король, который велел охранять картошку» — ролик по озвучке пользователя. Все времена — секунды озвучки (words_potato.ts).
import React from "react";
import { AbsoluteFill, Audio, staticFile } from "remotion";
import * as THREE from "three";
import { Stage } from "../engine/Stage";
import { PostParams } from "../engine/post";
import { camAt, CamKey } from "../scenes/bridge/world";
import { FINAL_GRADE } from "../scenes/bridge/BridgeWorld";
import { PersonSprite, PersonPose, Look, setClock } from "./person";
import { L, glowSprite } from "./kit";
import { canvasTex, rng } from "../engine/tex";
import { proceduralLambert } from "../engine/mat";
import { Captions, groupWords } from "./Captions";
import { WORDS_P } from "./words_potato";

export const PFPS = 30;
export const PFRAMES = 2320; // 77.3 s
const ease = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x));
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const idle = (t: number, k: number) => Math.sin(Math.floor(t * 15) / 15 * 2.1 + k) * 0.6;
const blink = (t: number, k: number) => (Math.abs(((t + k * 0.37) % 3.1) - 1.5) < 0.07 ? 1 : 0);

// set origins
const FX = 0, FZ = 0; // royal field
const PX = 200; // palace
const VX = -200; // village
const GZ = -46; // garden (village)

type PX_ = Partial<PersonPose> & { extra?: any; y?: number };
type Ctx = {
  t: number; lt: number; dur: number;
  put: (p: PersonSprite, x: number, z: number, pose?: PX_, o?: { y?: number; flip?: boolean }) => void;
  potato: (i: number, x: number, y: number, z: number, s?: number) => void;
  sack: (i: number, x: number, y: number, z: number, s?: number) => void;
  guards: PersonSprite[]; king: PersonSprite; court: PersonSprite[]; men: PersonSprite[]; women: PersonSprite[]; hist: PersonSprite[];
  setGarden: (k: number) => void; setBowls: (full: number) => void; cart: (x: number, on: number) => void; gold: (x: number, y: number, z: number, s: number) => void;
  night: number; setNight: (n: number) => void;
};
type Shot = { a: number; b: number; keys: CamKey[]; night?: [number, number]; show: (c: Ctx) => void; far?: number };

const F = (eyes: any, brows: any, mouth: any, turn = 0, extra: any = {}) => ({ eyes, brows, mouth, turn, ...extra });
const HANGS = { sh: 0.25, el: -0.15 };

// ---------- cast ----------
const guardLook = (i: number): Look => ({ seed: 120 + i, coat: "#2c3e6e", vest: "#e6dfcf", tie: "#c0392b", trousers: "#f1ede2", hair: "none", hat: "spike", mustache: i % 2 === 0, bodyW: 250 });
const PEAS = [["#6e5a3e", "#d8c9a6"], ["#4f6a3a", "#cfc2a0"], ["#7a4a34", "#d9cfb2"], ["#5a5e6a", "#d4c8aa"], ["#8a6a3a", "#e0d4b4"], ["#496a6a", "#d6c9a8"], ["#7b5d78", "#d8ccb0"]];
const manLook = (i: number): Look => ({ seed: 200 + i * 3, coat: PEAS[i % 7][0], vest: PEAS[i % 7][1], tie: "none" as any, trousers: ["#4a3a2a", "#3a3a30", "#5a4a38"][i % 3], hair: (["side", "curly", "none", "side"] as any)[i % 4], hairColor: ["#3e2c22", "#8a5a2a", "#9a9488", "#2a2026"][i % 4], hat: (["cap", "none", "none", "cap"] as any)[i % 4], mustache: i % 3 === 0, beard: i % 5 === 2 ? "wedge" : "none", bodyW: 230 + (i % 3) * 18 });
const womanLook = (i: number): Look => ({ seed: 320 + i * 5, coat: ["#a8483a", "#5b7a9a", "#8a6a9a", "#b8903a"][i % 4], vest: "#efe7d4", skirt: ["#6a3a2a", "#3a4a6a", "#4a3a5a", "#6a5a2a"][i % 4], hair: "none", hat: "bonnet", hairColor: ["#e8dcc0", "#c9a46a", "#d9c9a8"][i % 3], bodyW: 230 });
const KING: Look = { seed: 400, coat: "#7a1f3a", coatShade: "#5a1228", vest: "#e8c76a", tie: "#d9a441", trousers: "#2b2230", hair: "side", hairColor: "#9a9488", mustache: true, bodyW: 300, bodyH: 450 };
const courtLook = (i: number): Look => ({ seed: 420 + i * 7, coat: ["#5a4a7a", "#2f6a6a", "#7a5a3a", "#6a3a5a", "#3a5a7a"][i % 5], vest: "#f0e8d6", tie: "#d9a441", trousers: "#2b2d3e", hat: (["top", "bowler", "none", "bowler", "top"] as any)[i % 5], hair: "curly", hairColor: "#c9c0b0", mustache: i % 2 === 1, bodyW: 250 });
const histLook = (i: number): Look => ({ seed: 460 + i * 11, coat: ["#3a3040", "#3a4038", "#4a3a30"][i], vest: "#e9e2d6", tie: "#7a2b32", trousers: "#2b2d3e", hat: i === 1 ? "top" : "none", hair: "side", hairColor: "#bdb7aa", beard: i === 0 ? "wedge" : "none", mustache: i !== 0, glasses: i !== 2, bodyW: 250 });

const crown = (g: CanvasRenderingContext2D) => {
  const cx = 350, y0 = 118, w = 128;
  g.fillStyle = "#e8b83a"; g.strokeStyle = "#3b2a16"; g.lineWidth = 8; g.lineJoin = "round";
  g.beginPath(); g.moveTo(cx - w, y0 + 70); g.lineTo(cx - w, y0 - 8); g.lineTo(cx - w / 2, y0 + 30); g.lineTo(cx, y0 - 30); g.lineTo(cx + w / 2, y0 + 30); g.lineTo(cx + w, y0 - 8); g.lineTo(cx + w, y0 + 70); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = "#c0392b"; for (const dx of [-w / 2, 0, w / 2]) { g.beginPath(); g.arc(cx + dx, y0 + 46, 11, 0, 7); g.fill(); }
};
const potatoHold = (g: CanvasRenderingContext2D, x: number, y: number) => {
  g.fillStyle = "#b98c52"; g.strokeStyle = "#3b2a16"; g.lineWidth = 7;
  g.beginPath(); g.ellipse(x, y - 18, 40, 30, -0.3, 0, 7); g.fill(); g.stroke();
  g.fillStyle = "#6b4a28"; for (const [dx, dy] of [[-14, -22], [12, -10], [4, -30]]) { g.beginPath(); g.arc(x + dx, y + dy, 4, 0, 7); g.fill(); }
};
const scrollHold = (g: CanvasRenderingContext2D, x: number, y: number) => {
  g.fillStyle = "#efe2bd"; g.strokeStyle = "#3b2a16"; g.lineWidth = 7;
  g.beginPath(); g.rect(x - 38, y - 90, 76, 100); g.fill(); g.stroke();
  g.strokeStyle = "#c0392b"; g.lineWidth = 9; g.beginPath(); g.moveTo(x - 24, y - 70); g.lineTo(x + 24, y - 20); g.moveTo(x + 24, y - 70); g.lineTo(x - 24, y - 20); g.stroke();
};
const bookHold = (g: CanvasRenderingContext2D, x: number, y: number) => {
  g.fillStyle = "#7a2b32"; g.strokeStyle = "#3b2a16"; g.lineWidth = 7; g.beginPath(); g.rect(x - 44, y - 80, 88, 70); g.fill(); g.stroke();
  g.fillStyle = "#e9e0c8"; g.fillRect(x - 36, y - 70, 70, 6);
};

// ---------- world ----------
const buildPotato = (W: number, H: number) => {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#a9d0ee");
  scene.fog = new THREE.Fog(new THREE.Color("#cfdbe6"), 70, 380);
  const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 5000);

  // sky dome with day/night
  const skyU = { top: { value: new THREE.Color() }, bot: { value: new THREE.Color() } };
  const sky = new THREE.Mesh(new THREE.SphereGeometry(2500, 24, 12), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyU,
    vertexShader: "varying vec3 vP; void main(){ vP=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);} ",
    fragmentShader: "uniform vec3 top; uniform vec3 bot; varying vec3 vP; void main(){ float h=clamp(normalize(vP).y*1.6,0.0,1.0); gl_FragColor=vec4(mix(bot,top,pow(h,0.7)),1.0);} " }));
  sky.userData.ndHide = true; sky.renderOrder = -10; scene.add(sky);
  const stars = (() => { const R = rng(5); const n = 500, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const u = R() * 6.283, v = 0.12 + R() * 0.85; a[i * 3] = Math.cos(u) * Math.sqrt(1 - v * v) * 2300; a[i * 3 + 1] = v * 2300; a[i * 3 + 2] = Math.sin(u) * Math.sqrt(1 - v * v) * 2300; }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(a, 3)); const p = new THREE.Points(g, new THREE.PointsMaterial({ color: "#fff6dc", size: 7, sizeAttenuation: false, transparent: true, fog: false, depthWrite: false })); p.userData.ndHide = true; scene.add(p); return p; })();
  const moon = new THREE.Mesh(new THREE.CircleGeometry(95, 40), new THREE.MeshBasicMaterial({ color: "#fff3cf", fog: false, transparent: true, depthWrite: false })); moon.userData.ndHide = true; moon.position.set(-420, 700, -1500); moon.lookAt(0, 0, 0); scene.add(moon);
  const halo = glowSprite("rgba(255,240,200,0.7)", 700); halo.position.copy(moon.position); (halo.material as THREE.SpriteMaterial).fog = false; scene.add(halo);

  // lights
  const hemi = new THREE.HemisphereLight("#eee6f6", "#9a8a7a", 1.9); scene.add(hemi);
  const sun = new THREE.DirectionalLight("#ffe6c0", 2.8); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, near: 1, far: 140 }); scene.add(sun, sun.target);
  const moonL = new THREE.DirectionalLight("#9db4ff", 0); moonL.position.set(-30, 50, -30); scene.add(moonL, moonL.target);

  // ground
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(3000, 3000, 1, 1), proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){
    float n = fbm(wp.xz*0.05); float n2 = fbm(wp.xz*0.6+3.0);
    vec3 c = mix(hexc(122.,172.,76.), hexc(160.,200.,98.), n); c = mix(c, c*0.92, smoothstep(0.5,0.8,n2)*0.5);
    // royal field soil
    vec2 f = abs(wp.xz - vec2(0.0,0.0)); float inF = (1.0-smoothstep(14.0,15.2,f.x))*(1.0-smoothstep(10.0,11.2,f.y));
    vec3 soil = mix(hexc(122.,86.,56.), hexc(140.,100.,66.), n2) * (0.9+0.1*sin(wp.z*5.5)); c = mix(c, soil, inF);
    // village dirt
    float dv = length(wp.xz - vec2(-200.0, 4.0)); c = mix(c, mix(hexc(176.,146.,100.), hexc(190.,160.,112.), n2), 1.0-smoothstep(22.0,30.0,dv));
    // garden soil
    vec2 g = abs(wp.xz - vec2(-200.0, -46.0)); c = mix(c, hexc(116.,82.,54.)*(0.92+0.1*sin(wp.z*4.2)), (1.0-smoothstep(7.0,8.0,g.x))*(1.0-smoothstep(4.0,5.0,g.y)));
    // farm patches far away
    vec2 pc = floor(vec2(wp.x/34.0, wp.z/26.0)); float hh = h21(pc); if (wp.x < -90.0 && wp.x > -330.0 && wp.z < -70.0) c = mix(c, hh<0.35 ? hexc(86.,150.,64.) : hh<0.7 ? hexc(196.,176.,94.) : hexc(120.,170.,80.), 0.65);
    return c; }`));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);

  // plant rows
  const bushG = new THREE.IcosahedronGeometry(0.4, 1); bushG.scale(1.1, 0.7, 1.0); bushG.translate(0, 0.25, 0);
  const plants = (cx: number, cz: number, nx: number, nz: number, dx: number, dz: number, seed: number) => {
    const m = new THREE.InstancedMesh(bushG, new THREE.MeshLambertMaterial({ color: "#ffffff" }), nx * nz); const R = rng(seed); const d = new THREE.Object3D(); const col = new THREE.Color(); let i = 0;
    for (let a = 0; a < nx; a++) for (let b = 0; b < nz; b++) { d.position.set(cx + (a - (nx - 1) / 2) * dx + (R() - 0.5) * 0.15, 0, cz + (b - (nz - 1) / 2) * dz + (R() - 0.5) * 0.15); d.scale.setScalar(0.85 + R() * 0.5); d.rotation.y = R() * 6; d.updateMatrix(); m.setMatrixAt(i, d.matrix); col.set(R() < 0.5 ? "#4f8f35" : "#5ea23f").offsetHSL(0, 0, (R() - 0.5) * 0.06); m.setColorAt(i, col); i++; }
    m.castShadow = true; m.receiveShadow = true; scene.add(m); return m;
  };
  plants(FX, FZ, 18, 14, 1.6, 1.4, 1);
  const garden = new THREE.Group(); garden.position.set(VX, 0, GZ); { const g = plants(0, 0, 9, 4, 1.4, 1.5, 2); scene.remove(g); garden.add(g); } scene.add(garden);
  const farm = new THREE.Group(); for (let i = 0; i < 9; i++) { const g = plants((i % 3) * 36 - 36, 0, 12, 8, 2, 2.4, 10 + i); scene.remove(g); const w = new THREE.Group(); w.add(g); w.position.set(VX - 20 + (i % 3) * 36 - 36, 0, -90 - Math.floor(i / 3) * 24); farm.add(w); } scene.add(farm); farm.visible = false;

  // fence round the royal field
  { const post = new THREE.CylinderGeometry(0.08, 0.1, 1.5, 6); const rail = new THREE.BoxGeometry(2, 0.09, 0.09); const wood = L("#7a5232");
    const seg = (x0: number, z0: number, x1: number, z1: number) => { const n = Math.round(Math.hypot(x1 - x0, z1 - z0) / 2); for (let i = 0; i <= n; i++) { const p = new THREE.Mesh(post, wood); p.position.set(lerp(x0, x1, i / n), 0.75, lerp(z0, z1, i / n)); p.castShadow = true; scene.add(p); if (i < n) for (const y of [0.55, 1.05]) { const r = new THREE.Mesh(rail, wood); r.position.set(lerp(x0, x1, (i + 0.5) / n), y, lerp(z0, z1, (i + 0.5) / n)); r.rotation.y = -Math.atan2(z1 - z0, x1 - x0); r.castShadow = true; scene.add(r); } } };
    seg(-15.5, -11.5, 15.5, -11.5); seg(-15.5, 11.5, 15.5, 11.5); seg(-15.5, -11.5, -15.5, 11.5); seg(15.5, -11.5, 15.5, 11.5); }
  // tents / flag of the king at the field
  { const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, 6, 8), L("#5a3a22")); pole.position.set(-17, 3, 13); scene.add(pole);
    const fl = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 1.4), new THREE.MeshLambertMaterial({ color: "#d9a441", side: THREE.DoubleSide })); fl.position.set(-15.9, 5.2, 13); scene.add(fl); }

  let tableG: THREE.Group;
  // village
  { const R = rng(9); const hutM = L("#d8c4a0"), roofM = L("#a8843c"), doorM = L("#4a3020");
    const hut = (x: number, z: number, ry: number, s = 1) => { const g = new THREE.Group(); const b = new THREE.Mesh(new THREE.BoxGeometry(5, 2.8, 4), hutM); b.position.y = 1.4; const r = new THREE.Mesh(new THREE.ConeGeometry(4.4, 2.4, 4), roofM); r.position.y = 4; r.rotation.y = Math.PI / 4; r.scale.set(1, 1, 0.8);
      const d = new THREE.Mesh(new THREE.BoxGeometry(0.9, 1.8, 0.1), doorM); d.position.set(0, 0.9, 2.03); const wdw = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.8, 0.1), L("#f2d48a")); wdw.position.set(1.7, 1.7, 2.03);
      g.add(b, r, d, wdw); g.position.set(VX + x, 0, z); g.rotation.y = ry; g.scale.setScalar(s); g.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } }); scene.add(g); };
    hut(-14, -6, 0.3); hut(-9, -16, -0.2, 1.1); hut(13, -4, -0.4); hut(10, -17, 0.2, 1.1); hut(-19, 8, 0.8); hut(18, 7, -0.9);
    // ditch
    const ditch = new THREE.Mesh(new THREE.BoxGeometry(18, 0.04, 2.4), L("#3a2a1a")); ditch.position.set(VX, 0.03, 15); scene.add(ditch);
    for (const s of [-1, 1]) { const rim = new THREE.Mesh(new THREE.BoxGeometry(18, 0.25, 0.6), L("#8a6a46")); rim.position.set(VX, 0.12, 15 + s * 1.5); rim.castShadow = true; scene.add(rim); }
    // well
    const well = new THREE.Mesh(new THREE.CylinderGeometry(0.9, 0.9, 0.9, 14), L("#8a8478")); well.position.set(VX + 7, 0.45, 0); scene.add(well);
    // table with bowls
    const table = new THREE.Group(); const top = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.12, 1.5), L("#8a5a32")); top.position.y = 0.82; table.add(top);
    for (const [x, z] of [[-1.9, -0.6], [1.9, -0.6], [-1.9, 0.6], [1.9, 0.6]]) { const l = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.8, 0.12), L("#6a4426")); l.position.set(x, 0.4, z); table.add(l); }
    table.position.set(VX, 0, 0); tableG = table; table.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } }); scene.add(table);
    void R; }
  const bowls: { bowl: THREE.Mesh; pots: THREE.Mesh[] }[] = [];
  const potatoGeo = new THREE.SphereGeometry(0.17, 10, 8); potatoGeo.scale(1.2, 0.8, 0.9);
  const potatoMat = L("#b98c52");
  const mkPotato = () => { const m = new THREE.Mesh(potatoGeo, potatoMat); m.castShadow = true; return m; };
  for (let i = 0; i < 4; i++) { const b = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.18, 0.14, 12), L("#d9d2c2")); b.position.set(VX - 1.5 + i, 0.95, 0.1); scene.add(b); const pots: THREE.Mesh[] = []; for (let k = 0; k < 3; k++) { const p = mkPotato(); p.position.set(b.position.x + (k - 1) * 0.12, 1.06 + (k === 1 ? 0.08 : 0), 0.1 + (k % 2) * 0.06); p.scale.setScalar(0.8); scene.add(p); pots.push(p); } bowls.push({ bowl: b, pots }); }
  // cart
  const cartG = new THREE.Group(); { const bed = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.3, 1.8), L("#7a5232")); bed.position.y = 0.8; cartG.add(bed); for (const z of [-1, 1]) { const w = new THREE.Mesh(new THREE.TorusGeometry(0.6, 0.1, 6, 14), L("#5a3a22")); w.position.set(0, 0.6, z * 1.0); cartG.add(w); } scene.add(cartG); cartG.visible = false; }
  // pooled props
  const potatoes: THREE.Mesh[] = []; for (let i = 0; i < 40; i++) { const p = mkPotato(); p.visible = false; scene.add(p); potatoes.push(p); }
  const sackGeo = new THREE.CapsuleGeometry(0.32, 0.5, 4, 10); const sackMat = L("#c9b48a");
  const sacks: THREE.Mesh[] = []; for (let i = 0; i < 10; i++) { const s = new THREE.Mesh(sackGeo, sackMat); s.castShadow = true; s.visible = false; scene.add(s); sacks.push(s); }
  const goldP = new THREE.Mesh(new THREE.SphereGeometry(0.45, 16, 12), new THREE.MeshLambertMaterial({ color: "#f2c040", emissive: "#a87810" })); goldP.scale.set(1.25, 0.8, 0.95); goldP.visible = false; scene.add(goldP);
  const goldGlow = glowSprite("rgba(255,214,90,0.95)", 3.4); goldGlow.visible = false; scene.add(goldGlow);

  // palace
  { const fl = canvasTex(256, 256, (g) => { for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { g.fillStyle = (i + j) % 2 ? "#d9cdb4" : "#a89878"; g.fillRect(i * 32, j * 32, 32, 32); } }, { repeat: true });
    fl.repeat.set(9, 7); const floor = new THREE.Mesh(new THREE.PlaneGeometry(36, 28), new THREE.MeshLambertMaterial({ map: fl })); floor.rotation.x = -Math.PI / 2; floor.position.set(PX, 0.02, 0); floor.receiveShadow = true; scene.add(floor);
    const wallM = L("#caa66a"); const back = new THREE.Mesh(new THREE.BoxGeometry(36, 10, 0.6), wallM); back.position.set(PX, 5, -14); scene.add(back);
    for (const s of [-1, 1]) { const w = new THREE.Mesh(new THREE.BoxGeometry(0.6, 10, 28), wallM); w.position.set(PX + s * 18, 5, 0); scene.add(w); }
    const carpet = new THREE.Mesh(new THREE.PlaneGeometry(4.5, 26), L("#a8283a")); carpet.rotation.x = -Math.PI / 2; carpet.position.set(PX, 0.04, 0); scene.add(carpet);
    for (const x of [-9, -4.5, 4.5, 9]) { const c = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 0.7, 9.6, 12), L("#efe4cc")); c.position.set(PX + x, 4.8, -9); c.castShadow = true; scene.add(c); }
    for (const x of [-11, 0, 11]) { const wd = new THREE.Mesh(new THREE.PlaneGeometry(2, 3.2), new THREE.MeshBasicMaterial({ color: "#f4e4b4" })); wd.position.set(PX + x, 5.2, -13.65); scene.add(wd); }
    for (const x of [-6.5, 6.5]) { const b = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 5), new THREE.MeshLambertMaterial({ color: "#7a1f3a", side: THREE.DoubleSide })); b.position.set(PX + x, 6, -13.6); scene.add(b); }
    const th = new THREE.Group(); const seat = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.8, 1.4), L("#7a1f3a")); seat.position.y = 0.4; const bk = new THREE.Mesh(new THREE.BoxGeometry(1.8, 3, 0.3), L("#e8b83a")); bk.position.set(0, 1.6, -0.6); th.add(seat, bk); th.position.set(PX, 0, -9); th.traverse((o: any) => { if (o.isMesh) o.castShadow = true; }); scene.add(th);
    const pl = new THREE.PointLight("#ffd9a0", 55, 40, 1.4); pl.position.set(PX, 7, -1); scene.add(pl);
    const lt = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.12, 1.4), L("#6a4426")); lt.position.set(PX + 6, 0.85, -3); scene.add(lt); // library table
    for (let i = 0; i < 4; i++) { const b = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.1, 0.38), L(["#7a2b32", "#2f5a6a", "#8a6a2a", "#4a3a6a"][i])); b.position.set(PX + 5 + i * 0.7, 0.96 + (i % 2) * 0.1, -3); scene.add(b); } }

  // cast
  const mk = (look: Look, h = 1.8) => { const p = new PersonSprite(look, h); p.mesh.visible = false; scene.add(p.mesh); return p; };
  const guards = Array.from({ length: 16 }, (_, i) => mk(guardLook(i), 1.85));
  const king = mk(KING, 1.8);
  const court = Array.from({ length: 5 }, (_, i) => mk(courtLook(i), 1.78));
  const men = Array.from({ length: 16 }, (_, i) => mk(manLook(i), 1.72 + (i % 4) * 0.03));
  const women = Array.from({ length: 6 }, (_, i) => mk(womanLook(i), 1.65));
  const hist = Array.from({ length: 3 }, (_, i) => mk(histLook(i), 1.75));
  const all = [...guards, king, ...court, ...men, ...women, ...hist];
  const guardsRing: [number, number][] = []; for (let i = 0; i < 6; i++) guardsRing.push([-12 + i * 4.8, 12.4]); for (let i = 0; i < 6; i++) guardsRing.push([-12 + i * 4.8, -12.4]); guardsRing.push([-16.4, -4], [-16.4, 4], [16.4, -4], [16.4, 4]);

  let nightV = 0;
  const setNight = (n: number) => {
    nightV = n;
    const dayTop = new THREE.Color("#5fa9e8"), dayBot = new THREE.Color("#d2e9f6"), nTop = new THREE.Color("#0a1030"), nBot = new THREE.Color("#2d4070");
    skyU.top.value.copy(dayTop).lerp(nTop, n); skyU.bot.value.copy(dayBot).lerp(nBot, n);
    (scene.background as THREE.Color).copy(skyU.bot.value);
    hemi.intensity = lerp(1.9, 0.7, n); hemi.color.set("#eee6f6").lerp(new THREE.Color("#8fa3e0"), n); hemi.groundColor.set("#9a8a7a").lerp(new THREE.Color("#2a2f44"), n);
    sun.intensity = lerp(2.8, 0.0, Math.min(1, n * 1.4)); sun.color.set("#ffe6c0").lerp(new THREE.Color("#ff9a60"), Math.min(1, n * 1.6) * (1 - n)); moonL.intensity = lerp(0, 1.5, n);
    (scene.fog as THREE.Fog).color.set("#cfdbe6").lerp(new THREE.Color("#1c2650"), n);
    stars.visible = n > 0.3; (stars.material as THREE.PointsMaterial).opacity = Math.max(0, (n - 0.3) / 0.7);
    moon.visible = n > 0.25; (moon.material as THREE.MeshBasicMaterial).opacity = Math.min(1, (n - 0.25) * 2); halo.visible = moon.visible; (halo.material as THREE.SpriteMaterial).opacity = Math.min(1, (n - 0.25) * 2);
  };
  setNight(0);

  const SHOTS = buildShots();
  const update = (t: number, _f: number, post: PostParams) => {
    setClock(t);
    let si = SHOTS.findIndex((s) => t >= s.a && t < s.b); if (si < 0) si = SHOTS.length - 1; const S = SHOTS[si];
    const lt = t - S.a;
    setNight(S.night ? lerp(S.night[0], S.night[1], ease(lt / (S.b - S.a))) : 0);
    for (const p of all) p.mesh.visible = false; for (const p of potatoes) p.visible = false; for (const s of sacks) s.visible = false; goldP.visible = false; goldGlow.visible = false; cartG.visible = false;
    farm.visible = false; garden.scale.set(1, 0.01, 1);
    tableG.visible = false; for (const b of bowls) { b.bowl.visible = false; for (const p of b.pots) p.visible = false; }
    const c = camAt(S.keys, lt); camera.position.copy(c.p); camera.fov = c.fov; camera.updateProjectionMatrix(); camera.lookAt(c.q);
    sun.target.position.set(c.q.x, 0, c.q.z); sun.position.set(c.q.x - 30, 45, c.q.z + 22); moonL.target.position.copy(sun.target.position);
    const ctx: Ctx = {
      t, lt, dur: S.b - S.a, guards, king, court, men, women, hist, night: nightV, setNight,
      put: (p, x, z, pose = {}, o = {}) => { p.mesh.visible = true; p.mesh.position.set(x, o.y ?? (pose as any).y ?? 0, z); p.draw({ face: F("half", "flat", "line"), sway: idle(t, p.look.seed), armL: HANGS, armR: HANGS, ...pose } as PersonPose, pose.extra as any); p.face(camera); },
      potato: (i, x, y, z, s = 1) => { const m = potatoes[i % potatoes.length]; m.visible = true; m.position.set(x, y, z); m.scale.setScalar(s); },
      sack: (i, x, y, z, s = 1) => { const m = sacks[i % sacks.length]; m.visible = true; m.position.set(x, y, z); m.scale.setScalar(s); m.rotation.z = 0.3 + i; },
      setGarden: (k) => { garden.scale.set(1, Math.max(0.01, k), 1); },
      setBowls: (full) => { tableG.visible = true; for (const b of bowls) { b.bowl.visible = true; b.pots.forEach((p, i) => (p.visible = full > 0 && i < full * 3)); } },
      cart: (x, on) => { cartG.visible = true; cartG.position.set(x, 0, 6); for (let i = 0; i < 4; i++) { const s = sacks[i]; s.visible = true; s.position.set(x + (i % 2 - 0.5) * 1.2, 1.35, 6 + (i < 2 ? -0.4 : 0.4)); s.rotation.set(0, 0, 1.3); s.scale.setScalar(on); } },
      gold: (x, y, z, s) => { goldP.visible = true; goldP.position.set(x, y + Math.sin(t * 3) * 0.06, z); goldP.scale.set(1.25 * s, 0.8 * s, 0.95 * s); goldP.rotation.y = t * 1.5; goldGlow.visible = true; goldGlow.position.copy(goldP.position); goldGlow.scale.setScalar(3.4 * s); },
    };
    // shared scene bits that depend on the shot
    (S as any).ring ??= guardsRing;
    S.show(ctx);
    if (S.far) farm.visible = true;
    const d = c.p.distanceTo(c.q);
    FINAL_GRADE(post); post.edgeThin = 0; post.ao = 0.36; post.aoRadius = Math.max(0.12, d * 0.09);
    post.lift.setRGB(0.025, 0.012, 0.025); post.shadowTint.setRGB(0.008, -0.006, 0.01);
    post.focus = d; post.focusRange = Math.max(2.5, d * 0.7); post.maxBlur = 3.2; post.nearBlur = 1.5; post.edgeFadeFar = 300;
    post.bloom = 0.4 + 0.2 * nightV; post.bloomThreshold = 0.985; post.vignette = 0.28;
    const g = lerp(1.1, 1.0, nightV); post.tint.setRGB(g, g, g * 1.04);
  };
  return { scene, camera, update };
};

// ---------- shots ----------
const pointing = { sh: 1.7, el: 0.15 };
const walkP = (t: number, k = 0) => ((t * 1.7 + k * 0.23) % 1);
const guardPos = (i: number): [number, number] => { const r: [number, number][] = []; for (let k = 0; k < 6; k++) r.push([-12 + k * 4.8, 12.4]); for (let k = 0; k < 6; k++) r.push([-12 + k * 4.8, -12.4]); r.push([-16.4, -4], [-16.4, 4], [16.4, -4], [16.4, 4]); return r[i % 16]; };
const guardStand = (c: Ctx, i: number, x: number, z: number, away = true, extra: PX_ = {}) => c.put(c.guards[i], x, z, { face: F("half", "flat", away ? "o" : "line", away ? 0.55 : 0, { look: away ? [0.9, -0.3] : undefined, blink: blink(c.t, i) }), armR: { sh: 0.2, el: 0.1 }, ...extra });
const peas = (c: Ctx, i: number, x: number, z: number, face: any, extra: PX_ = {}) => c.put(i < 100 ? c.men[i % 16] : c.women[i - 100], x, z, { face: { blink: blink(c.t, i), ...face }, ...extra });
const wom = (c: Ctx, i: number, x: number, z: number, face: any, extra: PX_ = {}) => peas(c, 100 + i, x, z, face, extra);
const kingAt = (c: Ctx, x: number, z: number, face: any, extra: any = {}) => c.put(c.king, x, z, { face: { blink: blink(c.t, 9), ...face }, ...extra, extra: crown } as any);
const sadFace = F("half", "worried", "frown", 0.2), grumpy = F("half", "angry", "frown", 0.3), happy = F("happy", "up", "smile", 0.1);

function buildShots(): Shot[] {
  const S: Shot[] = [];
  const add = (a: number, b: number, keys: CamKey[], show: (c: Ctx) => void, o: Partial<Shot> = {}) => S.push({ a, b, keys, show, ...o });
  const fieldGuards = (c: Ctx, row: number[], away = true) => row.forEach((x, k) => guardStand(c, k, x, 12.4, away));

  // 1 — HOOK: soldiers guard the potato field, looking the other way
  add(0, 1.6, [[0, [-18, 1.1, 18], [-4, 1.4, 11], 44], [1.6, [-6, 1.3, 17], [2, 1.4, 11], 40]], (c) => { for (let k = 0; k < 6; k++) guardStand(c, k, -12 + k * 4.8, 12.4, true); });
  add(1.6, 3.2, [[0, [6, 1.6, 26], [1, 1.5, 14], 34], [1.6, [4, 1.6, 23], [0, 1.5, 14], 32]], (c) => {
    kingAt(c, -2.5, 17, F("open", "angry", "open", 0.4), { armR: pointing, armL: { sh: 0.4, el: 0.2 } });
    for (let k = 0; k < 4; k++) guardStand(c, k, 2 + k * 3, 12.4, true);
  });
  add(3.2, 4.8, [[0, [0, 1.55, 18.5], [0, 1.5, 12], 36], [1.6, [0.3, 1.55, 16], [0, 1.55, 12], 33]], (c) => { [-3.6, -1.2, 1.2, 3.6].forEach((x, k) => guardStand(c, k, x, 12.4, true, { face: F("half", "flat", k % 2 ? "o" : "line", 0.5, { look: [k % 2 ? -0.9 : 0.9, -0.4], sweat: k === 1 }) })); });
  // 2 — courtiers laugh
  add(4.8, 6.4, [[0, [PX + 2, 1.5, 6], [PX, 1.6, -3], 40], [1.6, [PX - 1, 1.6, 5], [PX, 1.6, -3], 36]], (c) => {
    c.court.forEach((p, i) => c.put(p, PX - 4 + i * 2, -3 + (i % 2) * 0.8, { face: F("happy", "up", "open", i % 2 ? 0.4 : -0.4), sway: Math.sin(c.t * 14 + i) * 3, bob: Math.round(Math.sin(c.t * 16 + i) * 14), armR: { sh: 0.5, el: 0.8 } }));
    kingAt(c, PX, -8, F("half", "smug", "smirk"), { sit: true });
  });
  add(6.4, 9.1, [[0, [PX + 0.5, 1.5, 2], [PX, 1.55, -4], 34], [2.7, [PX + 0.3, 1.62, -0.6], [PX, 1.62, -4], 28]], (c) => {
    c.put(c.court[0], PX, -4, { face: F("half", "worried", "o", 0.1), armR: { sh: 1.1, el: 1.0, hold: potatoHold }, armL: { sh: 0.5, el: 0.4 } });
    c.put(c.court[1], PX - 3, -5, { face: F("happy", "up", "open", 0.5), sway: Math.sin(c.t * 14) * 3 }); c.put(c.court[2], PX + 3, -5, { face: F("happy", "up", "open", -0.5), sway: Math.sin(c.t * 13) * 3 });
  });
  // 3 — famine / potato grows everywhere
  add(9.1, 12.2, [[0, [VX, 7, 15], [VX, 0.8, 0], 45], [3.1, [VX + 6, 2.4, 9], [VX, 1.0, 0], 38]], (c) => {
    c.setBowls(0);
    [-1.5, -0.5, 0.5, 1.5].forEach((x, i) => peas(c, i, VX + x * 1.0, -1.2, sadFace, { sit: true, bob: 0 })); wom(c, 0, VX - 3.5, 3, sadFace); wom(c, 1, VX + 3.8, 2.6, sadFace);
  });
  add(12.2, 14.0, [[0, [VX - 50, 40, -30], [VX, 0, -100], 50], [1.8, [VX - 30, 14, -50], [VX, 0, -100], 44]], (c) => { c.setGarden(1); }, { far: 1 });
  add(14.0, 16.4, [[0, [VX - 0.5, 1.8, 6], [VX, 1.1, 0], 38], [2.4, [VX + 1.5, 1.6, 4.4], [VX, 1.1, 0], 33]], (c) => {
    c.setBowls(1);
    [-1.5, -0.5, 0.5, 1.5].forEach((x, i) => peas(c, i, VX + x, -1.2, happy, { sit: true, armR: { sh: 0.8, el: 1.3 } })); wom(c, 0, VX - 3, -0.4, happy); wom(c, 1, VX + 3.2, -0.2, happy);
  });
  // 4 — peasants hate it
  add(16.4, 18.0, [[0, [VX, 1.65, 4.4], [VX, 1.62, 0], 30], [1.6, [VX + 0.2, 1.65, 3.4], [VX, 1.62, 0], 26]], (c) => { peas(c, 3, VX, 0, F("half", "angry", "frown", 0.1), { armR: { sh: 0.9, el: 1.2, hold: potatoHold } }); });
  add(18.0, 20.1, [[0, [VX - 5, 1.1, 7], [VX, 1.2, 0], 44], [2.1, [VX + 4, 1.2, 6.5], [VX, 1.2, 0], 40]], (c) => {
    [-3.2, -1.6, 0, 1.6, 3.2].forEach((x, i) => peas(c, i + 4, VX + x, -0.5 + Math.abs(x) * 0.15, F("half", "angry", "frown", x < 0 ? 0.4 : -0.4), { armL: { sh: 0.8, el: 1.9 }, armR: { sh: 0.8, el: 1.9 } }));
    c.potato(0, VX, 0.15, 3.3, 1.8); c.potato(1, VX + 0.5, 0.15, 3.6, 1.6); c.potato(2, VX - 0.4, 0.15, 3.0, 1.7);
  });
  add(20.1, 21.7, [[0, [VX, 1.62, 3.6], [VX, 1.6, 0], 30], [1.6, [VX, 1.62, 3.0], [VX, 1.6, 0], 27]], (c) => { const bite = c.lt > 0.6; peas(c, 6, VX, 0, bite ? F("squint", "worried", "frown", 0.1) : F("half", "flat", "line", 0.1), { armR: { sh: 1.4, el: 1.6, hold: potatoHold }, bob: bite ? 8 : undefined }); });
  add(21.7, 24.3, [[0, [VX + 3, 1.5, 6], [VX, 1.5, 0], 36], [2.6, [VX + 2, 1.5, 5.4], [VX, 1.5, 0], 34]], (c) => {
    const th = c.lt > 0.8; peas(c, 7, VX - 0.5, 0, F("squint", "angry", "o", 0.3), { armR: { sh: th ? 2.4 : 1.0, el: th ? 0.3 : 1.4, hold: th ? undefined : potatoHold } });
    wom(c, 2, VX + 1.8, 0.5, F("half", "worried", "frown", -0.4), { armL: { sh: 1.1, el: 1.6 } });
    if (th) { const k = (c.lt - 0.8) / 1.2; c.potato(0, VX + 1 + k * 5, 1.8 + Math.sin(k * 3.14) * 2.2, 0, 2); }
  });
  // 5 — the king sends sacks, they dump them
  add(24.3, 26.7, [[0, [VX - 12, 2.2, 17], [VX - 12, 1, 6], 38], [2.4, [VX - 2, 2.2, 17], [VX - 2, 1, 6], 38]], (c) => {
    const x = VX - 12 + c.lt * 4.4; c.cart(x, 1.2);
    c.put(c.guards[0], x - 2.5, 6.2, { face: F("half", "flat", "line", 0.5), walk: walkP(c.t), armR: { sh: 0.8, el: 0.4 } });
    peas(c, 1, VX + 3, 3, F("half", "worried", "frown", -0.4)); wom(c, 3, VX + 7, 2, F("half", "worried", "frown", -0.4));
  });
  add(26.7, 28.5, [[0, [VX - 8, 2.2, 3], [VX, 0.9, 11], 42], [1.8, [VX + 6, 2.2, 3], [VX, 0.9, 11], 40]], (c) => {
    [-4, -1.5, 1.5, 4].forEach((x, i) => { const ph = ease((c.lt - i * 0.18) / 0.4); peas(c, 8 + i, VX + x, 9, F("squint", "angry", "o", 0.4), { armR: { sh: lerp(0.4, 2.5, ph), el: lerp(1.2, 0.2, ph) } });
      const k = Math.min(1, Math.max(0, (c.lt - i * 0.18 - 0.1) / 0.6)); c.potato(i * 2, VX + x * 0.9, 1.4 + Math.sin(k * 3.14) * 2.6 - k * 1.2, lerp(9, 14.8, k), 2); c.potato(i * 2 + 1, VX + x * 0.9 + 0.7, 0.12, 14.6, 2); });
    c.potato(10, VX - 6, 0.12, 14.8, 2); c.potato(11, VX + 5, 0.12, 15.2, 2); c.potato(12, VX - 2, 0.12, 15, 2);
  });
  // 6 — threats, orders don't work
  add(28.5, 30.2, [[0, [VX + 1, 1.5, 6.5], [VX, 1.75, 2], 36], [1.7, [VX + 0.3, 1.65, 4.6], [VX, 1.75, 2], 29]], (c) => { kingAt(c, VX, 2, F("open", "angry", "open", 0.2), { armR: { sh: 1.9, el: 0.3, hold: scrollHold }, sway: Math.sin(c.t * 12) * 3 }); });
  add(30.2, 31.8, [[0, [VX + 2, 1.5, 9], [VX, 1.45, 1], 40], [1.6, [VX - 2, 1.5, 8.5], [VX, 1.45, 1], 38]], (c) => {
    [-3, -1, 1, 3].forEach((x, i) => peas(c, 10 + i, VX + x, 1 + (i % 2) * 0.5, F("half", "flat", "smirk", x < 0 ? -0.6 : 0.6, { look: [0.9, 0] }), { armL: { sh: 0.8, el: 1.9 }, armR: { sh: 0.8, el: 1.9 } }));
    kingAt(c, VX, -3.5, F("open", "angry", "open", 0.2), { armR: { sh: 1.8, el: 0.3 } });
  });
  add(31.8, 33.5, [[0, [VX + 4, 3.5, -30], [VX, 0.6, -46], 42], [1.7, [VX + 1, 2.2, -36], [VX, 0.6, -46], 38]], (c) => {
    kingAt(c, VX + 6, -41, F("half", "angry", "frown", -0.4), { armR: { sh: 0.6, el: 1.5 }, lean: -0.05 }); peas(c, 14, VX - 4, -38, F("half", "smug", "smirk", 0.5), { walk: walkP(c.t) });
  });
  add(33.5, 35.3, [[0, [PX, 1.6, 3], [PX, 1.7, -3], 34], [1.8, [PX, 1.7, 0.4], [PX, 1.78, -3], 26]], (c) => { kingAt(c, PX, -3, F("half", "smug", "smirk", 0.1), { armL: { sh: 0.4, el: 1.2 }, armR: { sh: 1.9, el: 1.5 } }); c.gold(PX + 1.2, 3.3, -3, 0.45 + 0.05 * Math.sin(c.t * 8)); });
  // 7 — day: guards ring; night: guards leave
  add(35.3, 37.0, [[0, [-24, 9, 28], [0, 0.5, 0], 44], [1.7, [2, 8, 31], [0, 0.5, 0], 42]], (c) => { for (let i = 0; i < 16; i++) { const [x, z] = guardPos(i); guardStand(c, i, x, z, false); } }, { night: [0, 0.35] });
  add(37.0, 39.6, [[0, [26, 6, 22], [0, 1, 0], 44], [2.6, [18, 4, 15], [0, 1, 0], 40]], (c) => { const k = ease(c.lt / 2.3); for (let i = 0; i < 16; i++) { const [x, z] = guardPos(i); const dx = x < 0 ? -1 : 1, dz = z < 0 ? -1 : 1; const away = Math.abs(z) > 8 ? 1 : 0; guardStand(c, i, x + (away ? 0 : dx * k * 40), z + (away ? dz * k * 40 : 0), false, { walk: k > 0.02 && k < 0.98 ? walkP(c.t, i) : 0 }); } }, { night: [0.35, 1] });
  // 8 — peasants watch
  add(39.6, 42.5, [[0, [-31, 1.5, 27], [-4, 1.2, 0], 42], [2.9, [-27, 1.6, 22], [-3, 1.2, 0], 38]], (c) => { [0, 1, 2].forEach((i) => peas(c, i + 3, -33 + i * 1.5, 24 + (i % 2) * 0.7, F("half", "worried", "line", 0.9, { look: [0.8, 0] }))); wom(c, 4, -30.5, 24.8, F("half", "worried", "line", 0.9)); }, { night: [1, 1] });
  add(42.5, 45.6, [[0, [-26, 1.6, 20], [-33, 1.65, 24], 34], [3.1, [-27, 1.6, 20], [-33, 1.65, 24], 28]], (c) => { peas(c, 5, -33, 24, F("half", "up" as any, "line", -0.4, { look: [-0.8, 0.2] }), { armR: { sh: 1.5, el: 2.2 } }); peas(c, 6, -34.4, 24.6, F("half", "worried", "o", -0.5)); c.gold(-28, 2.0, 22, 0.8 + 0.2 * Math.sin(c.t * 4)); }, { night: [1, 1] });
  add(45.6, 48.1, [[0, [-30, 1.6, 21], [-33, 1.6, 24], 36], [2.5, [-31, 1.7, 21.5], [-33, 1.6, 24], 30]], (c) => { peas(c, 7, -33, 24, F("half", "angry", "o", -0.5), { armR: { sh: 1.5, el: 0.2 }, sway: Math.sin(c.t * 9) * 2 }); peas(c, 8, -34.5, 24.5, F("half", "angry", "frown", -0.5)); wom(c, 5, -31.5, 24.5, F("squint", "angry", "o", -0.5)); c.gold(-24, 1.4, 18, 0.7); }, { night: [1, 1] });
  // 9 — first night: one climbs the fence; tens follow; digging; carrying; planting
  add(48.1, 50.5, [[0, [-8, 1.5, -17], [-6, 1.2, -11], 40], [2.4, [-10, 2.2, -16], [-6, 1.4, -11], 36]], (c) => { const k = ease(c.lt / 1.6); const over = c.lt > 1.7; peas(c, 9, -6, over ? -9.8 : -11.9, F("half", "worried", "o", 0.4, { look: [0, 0.5], sweat: true }), { y: over ? 0 : lerp(0, 1.3, k) * (c.lt > 1.5 ? 0.3 : 1), armL: { sh: 2.6, el: 0.2 }, armR: { sh: 2.6, el: 0.2 } }); }, { night: [1, 1] });
  add(50.5, 52.7, [[0, [0, 8, -26], [0, 0.5, -8], 46], [2.2, [3, 5, -19], [0, 0.8, -6], 42]], (c) => { for (let i = 0; i < 14; i++) { const k = ease((c.lt - i * 0.07) / 1.6); const x = -12 + i * 1.9; if (i < 12) peas(c, i, x, lerp(-14 - (i % 3), -6 - (i % 4) * 2, k), F("half", "worried", "line", 0), { walk: k > 0 && k < 1 ? walkP(c.t, i) : 0 }); else wom(c, i - 12, x, lerp(-14, -5, k), F("half", "worried", "line", 0), { walk: k > 0 && k < 1 ? walkP(c.t, i) : 0 }); } }, { night: [1, 1] });
  add(52.7, 54.2, [[0, [3, 0.9, -1], [-1, 0.8, -6], 40], [1.5, [1, 1.0, -1.5], [-1, 0.8, -6], 36]], (c) => { for (let i = 0; i < 5; i++) peas(c, i, -4 + i * 2.2, -6 - (i % 2) * 1.2, F("half", "flat", "line", 0.3, { look: [0.2, -0.4] }), { lean: 0.35, armR: { sh: 0.5 + Math.abs(Math.sin(c.t * 7 + i)) * 0.8, el: 0.9 }, bob: 20 }); for (let k = 0; k < 6; k++) c.potato(k, -3 + k * 1.7, 0.1, -3.5 - (k % 2), 2); }, { night: [1, 1] });
  add(54.2, 55.3, [[0, [-14, 1.5, -2], [-8, 1.5, -6], 38], [1.1, [-12, 1.4, -4], [-8, 1.5, -6], 34]], (c) => { for (let i = 0; i < 3; i++) peas(c, i + 3, -7 - i * 2.3 - c.lt * 2, -6 + i, F("half", "worried", "line", -0.6, { look: [-0.7, 0.2] }), { walk: walkP(c.t, i), armR: { sh: 1.0, el: 1.7, hold: potatoHold } }); }, { night: [1, 1] });
  add(55.3, 57.3, [[0, [VX - 3, 1.3, -39], [VX, 0.6, -46], 40], [2.0, [VX + 3, 1.5, -39], [VX, 0.6, -46], 36]], (c) => { c.setGarden(0.45); for (let i = 0; i < 3; i++) peas(c, 6 + i, VX - 3 + i * 3, -46 + (i % 2) * 1.2, F("half", "worried", "line", 0.5, { look: [0.9 * (i % 2 ? 1 : -1), 0], sweat: true }), { lean: 0.4, bob: 22, armR: { sh: 0.6 + Math.abs(Math.sin(c.t * 6 + i)) * 0.7, el: 0.9 } }); }, { night: [1, 0.85] });
  // 10 — soldiers honestly look away
  add(57.3, 60.3, [[0, [3, 1.45, 19], [0, 1.5, 12], 40], [3.0, [0, 1.5, 17], [0, 1.5, 12], 36]], (c) => { guardStand(c, 0, 0, 12.4, true, { face: F("half", "flat", "o", 0.5, { look: [-0.9, -0.3] }), armR: { sh: 0.3, el: 0.1 } }); guardStand(c, 1, -4, 12.4, true); guardStand(c, 2, 4, 12.4, true); peas(c, 5, 1.5 - c.lt * 0.8, 9, F("half", "worried", "line", -0.5), { lean: 0.3, walk: walkP(c.t * 0.5), bob: 12, armR: { sh: 1.0, el: 1.7, hold: potatoHold } }); }, { night: [0.8, 0.35] });
  // 11 — years later
  add(60.3, 61.7, [[0, [VX - 10, 3, 40], [VX, 2, -46], 44], [1.4, [VX - 4, 7, 30], [VX, 1, -40], 44]], (c) => { c.setGarden(ease(c.lt / 1.2)); peas(c, 3, VX - 5, -38, happy); wom(c, 3, VX + 5, -38, happy); }, { far: 1 });
  add(61.7, 65.0, [[0, [VX + 6, 2.4, 8], [VX, 1.1, 0], 38], [3.3, [VX - 5, 1.8, 7], [VX, 1.15, 0], 36]], (c) => { c.setGarden(1); c.setBowls(1); [-1.5, -0.5, 0.5, 1.5].forEach((x, i) => peas(c, i + 10, VX + x * 1.05, -1.2, happy, { sit: true, bodyW: 1, armR: { sh: 0.8, el: 1.3 } } as any)); wom(c, 1, VX - 3.5, 0, happy); wom(c, 2, VX + 3.5, 0, happy); }, { far: 0 });
  add(65.0, 67.7, [[0, [VX - 3, 1.3, 8], [VX, 1.5, 0], 40], [2.7, [VX + 3, 1.4, 6], [VX, 1.5, 0], 34]], (c) => { [-1.5, 0, 1.5].forEach((x, i) => peas(c, i + 12, VX + x, 0, F("happy", "smug", "grin", x < 0 ? 0.5 : -0.5), { armR: { sh: 2.7, el: 0.1 }, sway: Math.sin(c.t * 6 + i) * 2 })); wom(c, 4, VX + 3, 0.5, F("happy", "smug", "grin", -0.5)); }, {});
  add(67.7, 68.9, [[0, [PX, 1.6, 2.4], [PX, 1.72, -3], 32], [1.2, [PX, 1.68, 1.2], [PX, 1.74, -3], 27]], (c) => { kingAt(c, PX, -3, F("closed" as any, "smug", "smile", 0.1), { armL: { sh: 0.5, el: 1.0 }, armR: { sh: 0.5, el: 1.0 } }); });
  add(68.9, 71.3, [[0, [PX + 4, 1.5, 4], [PX + 5.5, 1.5, -3], 38], [2.4, [PX + 8, 1.6, 3], [PX + 5, 1.5, -3], 34]], (c) => { c.hist.forEach((p, i) => c.put(p, PX + 3 + i * 2.2, -4 + (i % 2) * 0.4, { face: F("open" as any, "angry", "open", i % 2 ? -0.5 : 0.5), armR: { sh: 1.5 + Math.sin(c.t * 8 + i) * 0.4, el: 0.3, hold: i === 1 ? bookHold : undefined }, armL: { sh: 0.9, el: 0.8 }, sway: Math.sin(c.t * 10 + i) * 3 })); });
  add(71.3, 74.0, [[0, [VX - 40, 3, -60], [VX, 1.5, -100], 50], [2.7, [VX - 30, 50, -20], [VX, 0, -105], 56]], (c) => { c.setGarden(1); }, { far: 1 });
  // finale — echo of the hook at night
  add(74.0, 75.6, [[0, [3, 1.5, 18], [0, 1.5, 10], 40], [1.6, [0, 1.6, 16], [0, 1.5, 10], 36]], (c) => { guardStand(c, 0, -2, 12.4, true, { face: F("half", "flat", "o", 0.5, { look: [-0.9, -0.3] }) }); guardStand(c, 1, 3, 12.4, true); peas(c, 2, 0.5 + c.lt * 0.4, 8.6, F("happy", "smug", "grin", -0.5), { lean: 0.15, walk: walkP(c.t), armR: { sh: 1.0, el: 1.7, hold: potatoHold } }); }, { night: [0.5, 0.9] });
  add(75.6, 77.4, [[0, [12, 14, 40], [0, 0.5, 2], 44], [1.8, [4, 9, 34], [0, 0.5, 2], 42]], (c) => { for (let k = 0; k < 6; k++) guardStand(c, k, -12 + k * 4.8, 12.4, true); for (let i = 0; i < 8; i++) { const k = (c.lt * 0.5 + i * 0.13) % 1; peas(c, i, -12 + i * 3.2, lerp(6, 14.5, k), F("happy", "smug", "grin", 0), { walk: walkP(c.t, i), armR: { sh: 1.0, el: 1.7, hold: potatoHold } }); } }, { night: [0.9, 1] });
  return S;
}

const CARDS = groupWords(WORDS_P as any);
export const PotatoFilm: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: "#000" }}>
    <Stage build={(W, H) => { const w = buildPotato(W, H); return { scene: w.scene, camera: w.camera, update: w.update }; }} />
    <Captions cards={CARDS} />
    <Audio src={staticFile("audio/mix.mp3")} />
  </AbsoluteFill>
);
