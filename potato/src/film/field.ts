// "…like a soldier on a battlefield": a painted hill under smoke, cannons, bursts, a line of tiny soldiers;
// the professor in a spiked helmet stands on the crest holding his glass like a banner.
import * as THREE from "three";
import { proceduralLambert } from "../engine/mat";
import { canvasTex, rng } from "../engine/tex";
import { makeSky, treeGeo, treeMaterial } from "../scenes/bridge/parts";
import { L, glowSprite, box, dust } from "./kit";
import { PersonSprite, PETT_SOLDIER, Look } from "./person";
import { loadModels } from "./models";

export type FieldWorld = { scene: THREE.Scene; camera: THREE.PerspectiveCamera; hero: PersonSprite; troops: PersonSprite[]; update: (t: number) => void; ready: Promise<void> };

const hillH = (x: number, z: number) => 2.2 * Math.exp(-(x * x) / 60 - (z * z) / 40) + 0.35 * Math.sin(x * 0.11) * Math.cos(z * 0.09) - 0.004 * z * z * 0;

const smokeTex = (seed: number) => canvasTex(256, 256, (g, w, h) => {
  const R = rng(seed);
  g.clearRect(0, 0, w, h);
  const puffs: [number, number, number][] = [];
  for (let i = 0; i < 8; i++) puffs.push([60 + R() * 136, 70 + R() * 120, 34 + R() * 34]);
  g.fillStyle = "#b7b2c8"; for (const [x, y, r] of puffs) { g.beginPath(); g.arc(x + 6, y + 8, r, 0, 7); g.fill(); }
  g.fillStyle = "#ece9f2"; for (const [x, y, r] of puffs) { g.beginPath(); g.arc(x - 4, y - 4, r * 0.85, 0, 7); g.fill(); }
});

export const buildField = (W: number, H: number): FieldWorld => {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#a9d0ee");
  scene.fog = new THREE.Fog(new THREE.Color("#c9d9e6"), 90, 420);
  const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 5000);
  scene.add(makeSky());
  scene.add(new THREE.HemisphereLight("#eee6f6", "#9a8a7a", 1.9));
  const sun = new THREE.DirectionalLight("#ffe6c0", 2.8); sun.position.set(-30, 40, 20); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -30, right: 30, top: 30, bottom: -30, near: 1, far: 120 }); scene.add(sun, sun.target);

  const N = 220, S = 1600;
  const g = new THREE.PlaneGeometry(S, S, N, N); g.rotateX(-Math.PI / 2);
  const pa = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < pa.count; i++) pa.setY(i, hillH(pa.getX(i), pa.getZ(i)) + (pa.getZ(i) < -60 ? Math.min(30, (-60 - pa.getZ(i)) * 0.12) * (0.6 + 0.4 * Math.sin(pa.getX(i) * 0.03)) : 0));
  g.computeVertexNormals();
  const ground = new THREE.Mesh(g, proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){
    float n = fbm(wp.xz*0.06); float n2 = fbm(wp.xz*0.5+3.0);
    vec3 c = mix(hexc(118.,170.,74.), hexc(156.,198.,96.), n);
    c = mix(c, c*0.9, smoothstep(0.55,0.8,n2)*0.5);
    // craters / trampled mud
    float cr = vnoise(wp.xz*0.09+11.0);
    c = mix(c, hexc(150.,118.,84.), smoothstep(0.72,0.78,cr)*0.9);
    c = mix(c, hexc(110.,84.,62.), smoothstep(0.8,0.86,cr)*0.8);
    // far fields
    if (wp.z < -50.0) { vec2 cell = floor(vec2(wp.x/26.0, wp.z/18.0)); float hh = h21(cell); c = mix(c, hh<0.3 ? hexc(214.,192.,100.) : hh<0.6 ? hexc(130.,182.,90.) : hexc(160.,200.,104.), 0.6); }
    return c; }`));
  ground.receiveShadow = true; scene.add(ground);

  // hero on the crest
  const hero = new PersonSprite(PETT_SOLDIER, 1.85);
  hero.mesh.position.set(0, hillH(0, 0), 0); scene.add(hero.mesh);
  // a few soldiers behind, smaller and further away
  const looks: Look[] = [0, 1, 2, 3, 4, 5].map((i) => ({ seed: 120 + i, coat: "#2c3e6e", vest: "#c0392b", tie: "#d9a441", hair: "none", trousers: "#2b2d3e", hat: "spike", mustache: i % 2 === 0 }));
  const troops: PersonSprite[] = [];
  looks.forEach((lk, i) => { const p = new PersonSprite(lk, 1.75); const x = -3.2 + i * 1.3 + (i % 2) * 0.3, z = -4 - (i % 3) * 1.6; p.mesh.position.set(x, hillH(x, z), z); scene.add(p.mesh); troops.push(p); });

  const cannonSpots: [THREE.Vector3, number][] = [];
  { const bt = canvasTex(64, 64, (g) => { const gr = g.createRadialGradient(32, 32, 2, 32, 32, 32); gr.addColorStop(0, "rgba(40,50,30,0.55)"); gr.addColorStop(1, "rgba(40,50,30,0)"); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); });
    for (const p of [hero, ...troops]) { const b = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 0.45), new THREE.MeshBasicMaterial({ map: bt, transparent: true, depthWrite: false })); b.rotation.x = -Math.PI / 2; b.position.set(p.mesh.position.x, p.mesh.position.y + 0.02, p.mesh.position.z); b.userData.ndHide = true; scene.add(b); } }
  // cannons on the far slope
  const R = rng(7);
  for (let i = 0; i < 4; i++) {
    const c = new THREE.Group();
    const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.35, 3, 12), L("#3a3640")); barrel.rotation.z = Math.PI / 2 - 0.3; barrel.position.y = 1.2; c.add(barrel);
    for (const s of [-0.6, 0.6]) { const wh = new THREE.Mesh(new THREE.TorusGeometry(0.7, 0.12, 6, 14), L("#6a4426")); wh.position.set(0.3, 0.75, s); c.add(wh); }
    const x = -13 + i * 8.5 + R() * 2, z = -34 - R() * 8;
    c.position.set(x, hillH(x, z), z); c.rotation.y = Math.PI * 0.95; c.scale.setScalar(1.6);
    c.traverse((o: any) => { if (o.isMesh) o.castShadow = true; }); c.visible = false; scene.add(c); cannonSpots.push([c.position.clone(), c.rotation.y]);
  }
  const fready = loadModels(["cannon"]).then((m) => { for (const [p, ry] of cannonSpots) { const k = m.cannon.clone(true); k.position.copy(p); k.rotation.y = ry; k.scale.setScalar(1.3); scene.add(k); } });
  // smoke puffs (camera-facing planes) and bursts
  const puffs: { m: THREE.Mesh; t0: number; x: number; y: number; z: number; s: number }[] = [];
  for (let i = 0; i < 16; i++) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: smokeTex(30 + i), transparent: true, depthWrite: false }));
    m.userData.ndHide = true; scene.add(m);
    const x = -22 + R() * 44, z = -34 - R() * 50;
    puffs.push({ m, t0: -R() * 3, x, y: hillH(x, z) + 1 + R() * 3, z, s: 3 + R() * 5 });
  }
  const bursts = [0.15, 0.55, 0.95, 1.3].map((t0, i) => { const s = glowSprite("rgba(255,190,90,0.95)", 1); s.userData.t0 = t0; s.position.set(-8 + i * 5.5, 3 + i % 2, -22 - i * 6); scene.add(s); return s; });

  // far haze layers (hills) so the horizon is never the plane edge
  const hazeCols = ["#9fcccd", "#a6c6d6", "#acc0dc", "#b0bfe0"];
  hazeCols.forEach((c, i) => {
    const tx = canvasTex(2048, 512, (g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = c; g.beginPath(); g.moveTo(0, h); for (let x = 0; x <= w; x += 32) g.lineTo(x, h * (0.45 + 0.18 * Math.sin(x * 0.004 + i * 2.1) + 0.08 * Math.sin(x * 0.013 + i))); g.lineTo(w, h); g.closePath(); g.fill(); });
    const m = new THREE.Mesh(new THREE.PlaneGeometry(900 + i * 300, 120 + i * 40), new THREE.MeshBasicMaterial({ map: tx, transparent: true, fog: false, depthWrite: false }));
    m.position.set(0, 18 + i * 10, -260 - i * 160); m.renderOrder = -5 + i * -1; m.userData.ndHide = true; scene.add(m);
  });
  // earth berm and trench in front of the guns
  const berm = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 60, 16, 1, false, 0, Math.PI), L("#8a6a48")); berm.rotation.set(0, 0, Math.PI / 2); berm.scale.set(1.2, 1, 2.2); berm.rotation.y = Math.PI / 2; berm.position.set(0, -0.2, -20); berm.receiveShadow = true; scene.add(berm);
  // sandbags + cannonballs + grass tufts in the foreground
  const bagM = L("#c9b48a"); const bagG = new THREE.CapsuleGeometry(0.28, 0.6, 4, 10); bagG.rotateZ(Math.PI / 2); bagG.scale(1, 0.6, 0.9);
  for (let row = 0; row < 3; row++) for (let i = 0; i < 9; i++) { const b = new THREE.Mesh(bagG, bagM); const x = -4.4 + i * 1.05 + (row % 2) * 0.5, z = 3.4 - row * 0.02; b.position.set(x, hillH(x, z) + 0.17 + row * 0.33, z); b.rotation.y = (Math.sin(i * 7 + row) * 0.15); b.castShadow = true; b.receiveShadow = true; scene.add(b); }
  for (let i = 0; i < 6; i++) { const cb = new THREE.Mesh(new THREE.SphereGeometry(0.22, 14, 10), L("#2f2c36")); const x = 2.2 + (i % 3) * 0.45, z = 1.6 + Math.floor(i / 3) * 0.4; cb.position.set(x, hillH(x, z) + 0.22 + (i === 5 ? 0.36 : 0), z); cb.castShadow = true; scene.add(cb); }
  const tuftM = L("#6aa040"); for (let i = 0; i < 60; i++) { const tf = new THREE.Mesh(new THREE.ConeGeometry(0.08, 0.35, 5), tuftM); const x = (R() - 0.5) * 12, z = 2 + R() * 4; tf.position.set(x, hillH(x, z) + 0.15, z); tf.rotation.z = (R() - 0.5) * 0.5; scene.add(tf); }
  // regimental flags
  const flagT = (c1: string, c2: string) => canvasTex(256, 160, (g) => { g.fillStyle = c1; g.fillRect(0, 0, 256, 160); g.fillStyle = c2; g.fillRect(0, 53, 256, 54); g.strokeStyle = "#3b2a16"; g.lineWidth = 8; g.strokeRect(4, 4, 248, 152); });
  for (const [x, z, a, b] of [[-5, -9, "#f4f0e6", "#2c2a33"], [5.5, -11, "#2c3e6e", "#d9a441"]] as [number, number, string, string][]) { const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, 5, 8), L("#5a3a22")); pole.position.set(x, hillH(x, z) + 2.5, z); scene.add(pole); const fl = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 1.0), new THREE.MeshLambertMaterial({ map: flagT(a, b), side: THREE.DoubleSide })); fl.position.set(x + 0.8, hillH(x, z) + 4.4, z); scene.add(fl); }
  const ash = dust(500, new THREE.Box3(new THREE.Vector3(-8, 0.3, -12), new THREE.Vector3(8, 7, 5)), 33); (ash.material as THREE.PointsMaterial).color.set("#d8d0c8"); (ash.material as THREE.PointsMaterial).size = 0.07; scene.add(ash);
  const update = (t: number) => {
    (ash.userData.animate as (t: number) => void)(t * 4);
    for (const p of puffs) {
      const a = t - p.t0;
      p.m.position.set(p.x + a * 1.2, p.y + a * 0.8, p.z);
      p.m.scale.setScalar(p.s * (1 + a * 0.12));
      p.m.quaternion.copy(camera.quaternion);
    }
    for (const b of bursts) { const a = t - (b.userData.t0 as number); const k = a < 0 ? 0 : a < 0.1 ? a / 0.1 : Math.max(0, 1 - (a - 0.1) / 0.35); b.scale.setScalar(14 * k); }
    hero.face(camera); for (const p of troops) p.face(camera);
  };
  return { scene, camera, hero, troops, update, ready: fready };
};

// "Прямо из Гамбурга": a little steam train with the post wagon running across painted fields.
export type RailWorld = { scene: THREE.Scene; camera: THREE.PerspectiveCamera; train: THREE.Group; update: (t: number) => void; ready: Promise<void> };
export const buildRail = (W: number, H: number): RailWorld => {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#a9d0ee");
  scene.fog = new THREE.Fog(new THREE.Color("#c9d9e6"), 60, 420);
  const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 5000);
  scene.add(makeSky());
  scene.add(new THREE.HemisphereLight("#eee6f6", "#9a8a7a", 1.9));
  const sun = new THREE.DirectionalLight("#ffe6c0", 2.8); sun.position.set(-30, 40, 30); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -40, right: 40, top: 40, bottom: -40, near: 1, far: 160 }); scene.add(sun, sun.target);
  const g = new THREE.PlaneGeometry(1600, 1600, 200, 200); g.rotateX(-Math.PI / 2);
  const pa = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < pa.count; i++) { const x = pa.getX(i), z = pa.getZ(i); pa.setY(i, Math.abs(z) < 6 ? 0 : (Math.abs(z) - 6) * 0.05 * (1 + 0.6 * Math.sin(x * 0.02 + z * 0.01)) + 1.5 * Math.sin(x * 0.03) * Math.min(1, (Math.abs(z) - 6) / 30)); }
  g.computeVertexNormals();
  const ground = new THREE.Mesh(g, proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){
    vec2 cell = floor(vec2((wp.x + wp.z*0.3)/30.0, wp.z/22.0)); float hh = h21(cell);
    vec3 c = hh<0.25 ? hexc(220.,196.,100.) : hh<0.5 ? hexc(128.,182.,88.) : hh<0.7 ? hexc(156.,200.,104.) : hexc(196.,174.,112.);
    c *= 0.95 + 0.08*fbm(wp.xz*0.08);
    float st = smoothstep(0.35,0.5,abs(fract((wp.x+wp.z)*0.4)-0.5)); c = mix(c, c*0.92, st*step(0.75,h21(cell+3.0)));
    if (wp.z > 7.0 && wp.z < 40.0) { float fur = step(0.5, fract(wp.x*0.55 + wp.z*0.05)); c = mix(hexc(199.,176.,112.), hexc(228.,205.,104.), fur) * (0.94 + 0.08*vnoise(wp.xz*0.6)); }
    if (abs(wp.z) < 3.0) c = hexc(176.,160.,140.);
    return c; }`));
  ground.receiveShadow = true; scene.add(ground);
  // rails + sleepers
  const sleepers = new THREE.InstancedMesh(new THREE.BoxGeometry(0.3, 0.12, 2.4), L("#6a4426"), 400);
  const m4 = new THREE.Matrix4(); for (let i = 0; i < 400; i++) { m4.makeTranslation(-300 + i * 1.5, 0.06, 0); sleepers.setMatrixAt(i, m4); } sleepers.receiveShadow = true; scene.add(sleepers);
  for (const z of [-0.72, 0.72]) { const r = new THREE.Mesh(new THREE.BoxGeometry(600, 0.12, 0.1), L("#5a5a62")); r.position.set(0, 0.18, z); scene.add(r); }
  { const fenceM = L("#8a6a42"); for (let i = 0; i < 70; i++) { const fp = new THREE.Mesh(new THREE.BoxGeometry(0.15, 1.1, 0.15), fenceM); fp.position.set(-160 + i * 4, 0.55, 6.5); fp.castShadow = true; scene.add(fp); } for (const y of [0.4, 0.85]) { const rail = new THREE.Mesh(new THREE.BoxGeometry(280, 0.1, 0.08), fenceM); rail.position.set(-20, y, 6.5); scene.add(rail); }
    const tuftG = new THREE.ConeGeometry(0.09, 0.3, 4); const tm = new THREE.InstancedMesh(tuftG, L("#5f9a3c"), 1400); const mm = new THREE.Matrix4(); const qq = new THREE.Quaternion(); let n = 0; const RR = (k: number) => Math.abs(Math.sin(k * 91.7) * 43758.5) % 1;
    for (let c = 0; c < 110 && n < 1400; c++) { const cx = -60 + RR(c) * 120, cz = 3.3 + RR(c + 9) * (RR(c + 3) < 0.6 ? 3.0 : 14); const k = 6 + Math.floor(RR(c + 5) * 10); for (let j = 0; j < k && n < 1400; j++) { const x = cx + (RR(c * 31 + j) - 0.5) * 0.7, z = cz + (RR(c * 17 + j) - 0.5) * 0.5; const sc = 0.6 + RR(c * 7 + j) * 1.3; qq.setFromEuler(new THREE.Euler((RR(j + c) - 0.5) * 0.6, 0, (RR(j * 3 + c) - 0.5) * 0.6)); mm.compose(new THREE.Vector3(x, 0.12 * sc + Math.max(0, (z - 6) * 0.05), z), qq, new THREE.Vector3(sc, sc, sc)); tm.setMatrixAt(n++, mm); } } tm.count = n; scene.add(tm);
    const flM = [L("#f4f0e6"), L("#e8c64a"), L("#d8604a")]; for (let i = 0; i < 60; i++) { const fl = new THREE.Mesh(new THREE.SphereGeometry(0.06, 6, 5), flM[i % 3]); const x = -50 + RR(i + 200) * 100, z = 3.3 + RR(i + 300) * 3; fl.position.set(x, 0.22, z); scene.add(fl); }
    const stM = L("#9a8e86"); for (let i = 0; i < 24; i++) { const st = new THREE.Mesh(new THREE.SphereGeometry(0.14 + RR(i + 400) * 0.1, 8, 6), stM); st.scale.y = 0.55; st.position.set(-50 + RR(i + 500) * 100, 0.06, 3.4 + RR(i + 600) * 4); st.castShadow = true; scene.add(st); }
    const ballast = new THREE.Mesh(new THREE.BoxGeometry(600, 0.24, 3.4), proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){ vec2 q = floor(wp.xz*6.0); return mix(hexc(150.,140.,130.), hexc(110.,104.,100.), h21(q)); }`)); ballast.position.y = 0.03; ballast.receiveShadow = true; scene.add(ballast); }
  // telegraph poles + trees along the line
  for (let i = 0; i < 30; i++) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.12, 6, 6), L("#6a4426")); p.position.set(-150 + i * 12, 3, -4); p.castShadow = true; scene.add(p); const cb = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.1, 1.4), L("#6a4426")); cb.position.set(-150 + i * 12, 5.6, -4); scene.add(cb); }
  { const tm = treeMaterial(false); [0, 1, 2].forEach((vi) => { const im = new THREE.InstancedMesh(treeGeo("round", 700 + vi), tm, 14); const mm = new THREE.Matrix4(); for (let i = 0; i < 14; i++) { const k = i * 3 + vi; const x = -160 + k * 8 + (k % 4) * 2, z = k % 2 ? -(12 + (k % 5) * 6) : 38 + (k % 5) * 6; const sc = 1.3 + (k % 3) * 0.3; mm.compose(new THREE.Vector3(x, 0, z), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), k), new THREE.Vector3(sc, sc, sc)); im.setMatrixAt(i, mm); } im.castShadow = true; scene.add(im); }); }
  // the train
  const train = new THREE.Group();
  const loco = new THREE.Group();
  const boiler = new THREE.Mesh(new THREE.CylinderGeometry(0.9, 0.9, 4.2, 18), L("#2f3a4a")); boiler.rotation.z = Math.PI / 2; boiler.position.set(0.6, 1.9, 0); loco.add(boiler);
  const band = new THREE.Mesh(new THREE.CylinderGeometry(0.93, 0.93, 0.18, 18), L("#c9a24a")); band.rotation.z = Math.PI / 2; band.position.set(1.4, 1.9, 0); loco.add(band);
  const chim = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.22, 1.2, 12), L("#2a2a32")); chim.position.set(2.2, 3.1, 0); loco.add(chim);
  const cab = box(1.8, 2.4, 2.0, L("#8a2f2a"), -2.0, 2.2, 0); loco.add(cab); loco.add(box(2.1, 0.2, 2.3, L("#2a2a32"), -2.0, 3.5, 0));
  loco.add(box(6.4, 0.4, 2.0, L("#2a2a32"), -0.4, 0.95, 0));
  const lamp = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.3, 12), L("#f0d070")); lamp.rotation.z = Math.PI / 2; lamp.position.set(2.85, 2.2, 0); loco.add(lamp);
  const wheels: THREE.Mesh[] = [];
  for (const [x, r] of [[1.8, 0.5], [0.4, 0.75], [-1.2, 0.75], [-2.6, 0.5]] as [number, number][]) for (const z of [-1.0, 1.0]) { const w = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 0.16, 18), L("#c94a3a")); w.rotation.x = Math.PI / 2; w.position.set(x, r + 0.2, z); loco.add(w); wheels.push(w); }
  train.add(loco);
  const postT = canvasTex(512, 256, (c, w, h) => { c.fillStyle = "#e0b84a"; c.fillRect(0, 0, w, h); c.strokeStyle = "#3b2a16"; c.lineWidth = 12; c.strokeRect(6, 6, w - 12, h - 12); c.fillStyle = "#3b2a16"; c.font = "bold 64px Georgia"; c.textAlign = "center"; c.fillText("ПОЧТА", w / 2, 92); c.font = "bold 40px Georgia"; c.fillText("ГАМБУРГ → МЮНХЕН", w / 2, 176); });
  const wag = (x: number, post: boolean) => { const wg = new THREE.Group(); const side = post ? new THREE.MeshLambertMaterial({ map: postT }) : L("#6a8a5a"); const body = new THREE.Mesh(new THREE.BoxGeometry(5.6, 2.4, 2.2), [L(post ? "#e0b84a" : "#6a8a5a"), L(post ? "#e0b84a" : "#6a8a5a"), L("#3a3440"), L("#3a3440"), side, side]); body.position.y = 2.0; wg.add(body); wg.add(box(5.9, 0.25, 2.4, L("#3a3440"), 0, 3.3, 0), box(5.8, 0.3, 2.0, L("#2a2a32"), 0, 0.75, 0)); for (const wx of [-1.8, 1.8]) for (const z of [-1.0, 1.0]) { const w = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.5, 0.16, 16), L("#c94a3a")); w.rotation.x = Math.PI / 2; w.position.set(wx, 0.7, z); wg.add(w); wheels.push(w); } wg.position.x = x; return wg; };
  void wag; loco.visible = false;
  const ready = loadModels(["locomotive", "post_wagon"]).then((m) => { train.add(m.locomotive); const w1 = m.post_wagon; w1.position.x = -6.4; train.add(w1); for (const zz of [1.07, -1.07]) { const sg = new THREE.Mesh(new THREE.PlaneGeometry(3.6, 1.1), new THREE.MeshLambertMaterial({ map: postT })); sg.position.set(0, 2.05, zz); if (zz < 0) sg.rotation.y = Math.PI; w1.add(sg); } for (const [x, c] of [[-12.6, "#7a9a6a"], [-18.8, "#9a6a5a"]] as [number, string][]) { const w = m.post_wagon.clone(true); w.position.x = x; w.traverse((o: any) => { if (o.isMesh) { o.material = o.material.clone(); o.material.color.set(c); } }); train.add(w); } train.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } }); });
  train.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  scene.add(train);
  // steam puffs from the chimney
  const puffs: THREE.Mesh[] = [];
  for (let i = 0; i < 14; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: smokeTex(80 + i), transparent: true, depthWrite: false })); m.userData.ndHide = true; m.userData.k = i / 14; scene.add(m); puffs.push(m); }
  const update = (t: number) => {
    train.position.x = -10 + t * 9;
    for (const w of wheels) w.rotation.y = -t * 9 / 0.7;
    for (const p of puffs) { const k = (p.userData.k + t * 0.9) % 1; p.position.set(train.position.x + 2.2 - k * 9, 3.8 + k * 3.5, 0.5 * Math.sin(k * 7)); p.scale.setScalar(0.8 + k * 3.2); (p.material as THREE.MeshBasicMaterial).opacity = 1 - k * 0.8; p.quaternion.copy(camera.quaternion); }
  };
  return { scene, camera, train, update, ready };
};
