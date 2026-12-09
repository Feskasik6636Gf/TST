// Cut-away diorama "same soil, different water": a slab of Hamburg earth (same strata under everything),
// on top a Hamburg house fed from the muddy Elbe, the clean quarter's house and Altona, fed through the sand filter.
// Pipes run through the soil; in front, two taps fill two glasses (cloudy with commas / clear and sparkling).
import * as THREE from "three";
import { proceduralLambert } from "../engine/mat";
import { canvasTex } from "../engine/tex";
import { L, box, sh, glowSprite, vibrio, dust } from "./kit";
import { PersonSprite, HAMBURGER, STUDENT_B, KOCHMAN_A, Look } from "./person";
import { loadModels } from "./models";

export type SectionWorld = { scene: THREE.Scene; camera: THREE.PerspectiveCamera; update: (t: number, p?: { flowL?: number; flowR?: number; glow?: number; sick?: number; tick?: number }) => void; ready: Promise<void> };

const house = (w: number, h: number, wall: string, roof: string, cross: boolean) => {
  const g = new THREE.Group();
  const tex = canvasTex(256, Math.round(256 * h / w), (c, W, H) => {
    c.fillStyle = wall; c.fillRect(0, 0, W, H);
    for (let y = 20; y < H - 50; y += 56) for (let x = 22; x < W - 30; x += 58) { c.fillStyle = "#f4ecd8"; c.fillRect(x - 4, y - 4, 34, 42); c.fillStyle = "#3a4468"; c.fillRect(x, y, 26, 34); }
    c.fillStyle = "#5a3a26"; c.fillRect(W / 2 - 22, H - 64, 44, 64); c.strokeStyle = "#3b2a16"; c.lineWidth = 5; c.strokeRect(W / 2 - 22, H - 64, 44, 64); c.fillStyle = "#c9a24a"; c.beginPath(); c.arc(W / 2 + 12, H - 32, 4, 0, 7); c.fill();
    for (let y = 20; y < H - 50; y += 56) for (let x = 22; x < W - 30; x += 58) { c.fillStyle = "#e9e0cc"; c.fillRect(x - 6, y + 36, 38, 6); c.fillStyle = ["#3f7f6a", "#7a3a34", "#2f5a7a"][(x + y) % 3]; c.fillRect(x - 13, y - 4, 8, 42); c.fillRect(x + 31, y - 4, 8, 42); }
    c.fillStyle = "#a89a8a"; c.fillRect(0, H - 8, W, 8);
  });
  const body = new THREE.Mesh(new THREE.BoxGeometry(w, h, 2.2), [L(wall), L(wall), L(wall), L(wall), new THREE.MeshLambertMaterial({ map: tex }), L(wall)]); body.position.y = h / 2; g.add(body);
  const s = new THREE.Shape(); s.moveTo(-w / 2 - 0.25, 0); s.lineTo(0, w * 0.45); s.lineTo(w / 2 + 0.25, 0); s.closePath();
  const rg = new THREE.ExtrudeGeometry(s, { depth: 2.5, bevelEnabled: false }); rg.translate(0, h, -1.25); g.add(new THREE.Mesh(rg, L(roof)));
  if (cross) { const ct = canvasTex(128, 128, (c) => { c.clearRect(0, 0, 128, 128); c.lineCap = "round"; c.strokeStyle = "#2a2230"; c.lineWidth = 30; c.beginPath(); c.moveTo(26, 26); c.lineTo(102, 102); c.moveTo(102, 26); c.lineTo(26, 102); c.stroke(); c.strokeStyle = "#f6f2ea"; c.lineWidth = 15; c.beginPath(); c.moveTo(26, 26); c.lineTo(102, 102); c.moveTo(102, 26); c.lineTo(26, 102); c.stroke(); }); const cm = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 0.9), new THREE.MeshBasicMaterial({ map: ct, transparent: true })); cm.position.set(0, h - 0.8, 1.12); cm.userData.ndHide = true; g.add(cm); }
  return sh(g);
};

export const buildSection = (W: number, H: number): SectionWorld => {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#a9d0ee");
  scene.fog = new THREE.Fog(new THREE.Color("#c9dfee"), 30, 120);
  const camera = new THREE.PerspectiveCamera(40, W / H, 0.05, 500);
  scene.add(new THREE.HemisphereLight("#f0e8f6", "#a08a78", 1.9));
  const sun = new THREE.DirectionalLight("#fff0d6", 2.4); sun.position.set(-8, 14, 10); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -20, right: 20, top: 20, bottom: -20, near: 1, far: 60 }); scene.add(sun, sun.target);
  // sky backdrop with far roofs
  const sky = canvasTex(2048, 1024, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, "#7fb6e6"); gr.addColorStop(1, "#d8ecf8"); g.fillStyle = gr; g.fillRect(0, 0, w, h); g.fillStyle = "#ffffff"; for (const [x, y, r] of [[300, 260, 70], [380, 240, 90], [470, 270, 60], [1400, 330, 60], [1480, 300, 80]]) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); } g.fillStyle = "#b9c4d8"; for (let i = 0; i < 40; i++) { const x0 = i * w / 40, top = h * (0.7 + 0.08 * Math.abs(Math.sin(i * 3.7))); g.fillRect(x0, top, w / 40 + 2, h - top); g.beginPath(); g.moveTo(x0 - 4, top); g.lineTo(x0 + w / 80, top - 30); g.lineTo(x0 + w / 40 + 4, top); g.fill(); } });
  const skyM = new THREE.Mesh(new THREE.PlaneGeometry(120, 60), new THREE.MeshBasicMaterial({ map: sky, fog: false })); skyM.position.set(0, 14, -30); skyM.userData.ndHide = true; scene.add(skyM);

  // the earth slab: identical strata everywhere ("Земля та же")
  const earthM = proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){
    float y = wp.y + 0.25*sin(wp.x*0.7) + 0.15*sin(wp.x*1.9+1.0);
    vec3 c = hexc(138.,104.,72.);
    c = mix(c, hexc(122.,90.,62.), step(y, -1.4));
    c = mix(c, hexc(156.,122.,84.), step(y, -2.8));
    c = mix(c, hexc(104.,80.,62.), step(y, -4.4));
    c = mix(c, hexc(88.,68.,56.), step(y, -6.0));
    vec2 q = wp.xy*2.2; vec2 i = floor(q); vec2 f = fract(q)-0.5; float d = length(f + (vec2(h21(i),h21(i+5.0))-0.5)*0.6);
    c = mix(c, c*0.7, smoothstep(0.22, 0.12, d)*step(0.7, h21(i+9.0)));
    if (wn.y > 0.5) c = hexc(120.,170.,80.);
    return c; }`);
  const slab = new THREE.Mesh(new THREE.BoxGeometry(40, 16, 5), earthM); slab.position.set(0, -8, 0); slab.receiveShadow = true; scene.add(slab);
  { const stoneT = (seed: number) => canvasTex(128, 96, (g) => { g.clearRect(0, 0, 128, 96); const pts: [number, number][] = []; for (let k = 0; k < 9; k++) { const a = k / 9 * 6.283; const r = 1 + 0.18 * Math.sin(k * 2.7 + seed); pts.push([64 + Math.cos(a) * 52 * r, 48 + Math.sin(a) * 36 * r]); } g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); for (const p of pts) g.lineTo(p[0], p[1]); g.closePath(); g.fillStyle = seed % 2 ? "#87787d" : "#a89a8e"; g.fill(); g.lineWidth = 6; g.strokeStyle = "#3e2a36"; g.stroke(); g.fillStyle = "rgba(255,250,240,0.55)"; g.beginPath(); g.ellipse(48, 34, 16, 7, -0.4, 0, 7); g.fill(); });
    for (let i = 0; i < 26; i++) { const sz = 0.35 + (i % 4) * 0.14; const st = new THREE.Mesh(new THREE.PlaneGeometry(sz * 1.33, sz), new THREE.MeshBasicMaterial({ map: stoneT(i), transparent: true })); st.position.set(-16 + i * 1.27 + Math.sin(i * 3.1) * 0.4, -1.0 - (i * 37 % 60) / 10, 2.53); st.rotation.z = Math.sin(i) * 0.5; st.userData.ndHide = true; scene.add(st); }
    const rootM = L("#6a4a2a"); for (let i = 0; i < 9; i++) { const x0 = -13 + i * 3.1; const c = new THREE.CatmullRomCurve3([new THREE.Vector3(x0, -0.1, 2.52), new THREE.Vector3(x0 + 0.4, -0.7, 2.52), new THREE.Vector3(x0 - 0.2, -1.2, 2.52), new THREE.Vector3(x0 + 0.3, -1.7, 2.52)]); scene.add(new THREE.Mesh(new THREE.TubeGeometry(c, 16, 0.05, 5), rootM)); }
    const wormM = L("#e08a9a"); for (let i = 0; i < 5; i++) { const wm = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.06, 6, 12, Math.PI * 1.2), wormM); wm.position.set(-12 + i * 5.3, -2.3 - (i % 3) * 1.4, 2.54); wm.rotation.z = i; scene.add(wm); }
    const well = new THREE.Mesh(new THREE.BoxGeometry(0.9, 5.5, 0.1), L("#2a2028")); well.position.set(-9.4, -2.7, 2.5); scene.add(well); const wellRim = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.7, 0.6, 14), L("#9a948c")); wellRim.position.set(-9.4, 0.3, 1.7); scene.add(wellRim); }
  const street = new THREE.Mesh(new THREE.BoxGeometry(34, 0.12, 2.0), L("#b8aa98")); street.position.set(0, 0.06, 1.6); street.receiveShadow = true; scene.add(street);
  // houses on top: Hamburg (crosses) | the quarter (glowing) | border | Altona
  const hs: [number, number, string, string, boolean][] = [[-11, 5.5, "#e8d9bd", "#a54a38", true], [-7.2, 6.4, "#d9b48a", "#8c3c34", true], [-2.6, 5.8, "#efe2c8", "#c0603e", false], [1.4, 6.6, "#e6cfb6", "#b35a40", false], [6.4, 5.2, "#cfd8c4", "#3f7f86", false], [10.4, 6.0, "#c9d2dc", "#2f8f9a", false]];
  const crossT = canvasTex(128, 128, (cx2) => { cx2.clearRect(0, 0, 128, 128); cx2.lineCap = "round"; cx2.strokeStyle = "#2a2230"; cx2.lineWidth = 30; cx2.beginPath(); cx2.moveTo(26, 26); cx2.lineTo(102, 102); cx2.moveTo(102, 26); cx2.lineTo(26, 102); cx2.stroke(); cx2.strokeStyle = "#f6f2ea"; cx2.lineWidth = 15; cx2.beginPath(); cx2.moveTo(26, 26); cx2.lineTo(102, 102); cx2.moveTo(102, 26); cx2.lineTo(26, 102); cx2.stroke(); });
  const housesReady = loadModels(["house0", "house1", "house2", "house3"]).then((mods) => {
    hs.forEach(([x, h, wall, roof, cr], i) => { void h; void wall; void roof; const v = x < -4 ? [0, 2][i % 2] : x > 4 ? [1, 3][i % 2] : [2, 0][i % 2]; const hh = (mods as any)["house" + v].clone(true); hh.rotation.y = Math.PI; hh.scale.set(3.6 / 5, 0.56, 2.2 / 8); hh.position.set(x, 0, -0.4); hh.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } }); scene.add(hh);
      if (cr) { const cm = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 1.1), new THREE.MeshBasicMaterial({ map: crossT, transparent: true })); cm.position.set(x, (1.4 + [3, 4, 2, 5][v] * 3.1) * 0.56 - 0.8, 0.75); cm.userData.ndHide = true; scene.add(cm); } });
  });
  { const shop = canvasTex(512, 128, (g, w, h) => { g.fillStyle = "#2f5a4a"; g.fillRect(0, 0, w, h); g.strokeStyle = "#d9b45a"; g.lineWidth = 8; g.strokeRect(4, 4, w - 8, h - 8); g.fillStyle = "#f0dca0"; g.font = "bold 64px Georgia"; g.textAlign = "center"; g.fillText("ПЕКАРНЯ", w / 2, 88); }); const sm = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 0.6), new THREE.MeshLambertMaterial({ map: shop })); sm.position.set(-2.6, 2.4, 0.72); scene.add(sm); }
  const glow = glowSprite("rgba(255,240,170,0.8)", 11); glow.position.set(-0.6, 4, 0.4); scene.add(glow);
  // border post + signs
  const signT = (txt: string, col: string) => canvasTex(512, 160, (g, w, h) => { g.fillStyle = col; g.fillRect(0, 0, w, h); g.strokeStyle = "#3b2a16"; g.lineWidth = 12; g.strokeRect(6, 6, w - 12, h - 12); g.fillStyle = "#fff8ea"; g.font = "bold 72px Georgia"; g.textAlign = "center"; g.fillText(txt, w / 2, 108); });
  for (const [txt, col, x] of [["ГАМБУРГ", "#c0392b", -5.2], ["АЛЬТОНА", "#2f8f9a", 4.0]] as [string, string, number][]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.1, 3, 8), L("#3e3941")); p.position.set(x, 1.5, 2.2); scene.add(p); const sg = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 0.75), new THREE.MeshLambertMaterial({ map: signT(txt, col) })); sg.position.set(x, 3.0, 2.25); scene.add(sg); }
  // left: the muddy Elbe intake; right: Altona sand filter basin
  const mud = new THREE.Mesh(new THREE.BoxGeometry(4, 1.8, 4.6), new THREE.MeshLambertMaterial({ color: "#8a7a4a" })); mud.position.set(-15.2, -0.6, 0); scene.add(mud);
  const filt = new THREE.Group(); filt.add(box(4.2, 2.4, 4.6, L("#d8cbb4"), 0, -1.2, 0)); const water = box(3.8, 0.6, 4.2, new THREE.MeshLambertMaterial({ color: "#7fb4da" }), 0, -0.2, 0); filt.add(water); filt.add(box(3.8, 0.9, 4.2, L("#e2c890"), 0, -0.95, 0), box(3.8, 0.7, 4.2, L("#8a8a92"), 0, -1.75, 0)); filt.position.set(15.0, 0, 0); scene.add(sh(filt));
  // pipes through the soil (on the front face)
  const pipe = (pts: number[][], col: string) => { const c = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(p[0], p[1], p[2])), false, "catmullrom", 0.05); const m = new THREE.Mesh(new THREE.TubeGeometry(c, 120, 0.32, 10), L(col)); m.castShadow = true; scene.add(m); return m; };
  pipe([[-14, -1.2, 2.55], [-11, -1.6, 2.55], [-8, -1.6, 2.55], [-7.2, -1.6, 2.55], [-7.2, 0.0, 2.55]], "#7a6a52");
  pipe([[14, -1.8, 2.55], [8, -2.2, 2.55], [2, -2.2, 2.55], [-0.6, -2.2, 2.55], [-0.6, 0.0, 2.55]], "#4f86b8");
  // flowing "water dots" along the pipes
  const dotM = (c: string) => new THREE.MeshBasicMaterial({ color: c });
  const dotsL: THREE.Mesh[] = [], dotsR: THREE.Mesh[] = [];
  for (let i = 0; i < 14; i++) { const a = new THREE.Mesh(new THREE.SphereGeometry(0.14, 8, 6), dotM("#c8b070")); a.userData.k = i / 14; scene.add(a); dotsL.push(a); const b = new THREE.Mesh(new THREE.SphereGeometry(0.14, 8, 6), dotM("#d8f4ff")); b.userData.k = i / 14; scene.add(b); dotsR.push(b); }
  const pathL = new THREE.CatmullRomCurve3([[-14, -1.2, 2.95], [-11, -1.6, 2.95], [-7.2, -1.6, 2.95], [-7.2, 0.0, 2.95]].map((p) => new THREE.Vector3(p[0], p[1], p[2])));
  const pathR = new THREE.CatmullRomCurve3([[14, -1.8, 2.95], [8, -2.2, 2.95], [-0.6, -2.2, 2.95], [-0.6, 0.0, 2.95]].map((p) => new THREE.Vector3(p[0], p[1], p[2])));
  // taps and glasses in front of the two houses
  const glassSet = (x: number, cloudy: boolean) => {
    const g = new THREE.Group();

    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 1.3, 10), L("#6a6a72")); post.position.set(0, 0.65, 0); g.add(post);
    g.userData.cloudy = cloudy;
    if (cloudy) for (let k = 0; k < 5; k++) { const v = vibrio(0.09); v.position.set(0.5 + (k % 3) * 0.12, 0.2 + Math.floor(k / 3) * 0.2, 0.2); v.rotation.z = k; g.add(v); }
    else { const sp = glowSprite("rgba(255,255,255,0.95)", 0.5); sp.position.set(0.75, 0.55, 0.28); g.add(sp); }
    const stream = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.5, 8), new THREE.MeshLambertMaterial({ color: cloudy ? "#b8a868" : "#c8ecff", transparent: true, opacity: 0.9 })); stream.position.set(0.65, 0.98, 0); g.add(stream);
    g.position.set(x, 0.12, 2.3); scene.add(sh(g)); return g;
  };
  const gL = glassSet(-8.0, true), gR = glassSet(-1.4, false);
  for (const [x, h] of hs.map((q) => [q[0], q[1]] as [number, number])) void x, h;
  const ready0 = loadModels(["wall_tap", "tumbler"]).then((m) => {
    for (const g of [gL, gR]) {
      const tp = m.wall_tap.clone(true); tp.scale.setScalar(4.2); tp.rotation.y = -Math.PI / 2; tp.rotation.z = 0; tp.position.set(0.05, 1.25, 0); g.add(tp);
      const tb = m.tumbler.clone(true); tb.scale.setScalar(7.5); tb.position.set(0.65, 0.0, 0); g.add(tb);
      tb.traverse((o: any) => { if (o.isMesh && /liquid/.test(o.name)) { o.material = o.material.clone(); o.material.color.set(g.userData.cloudy ? "#c8b060" : "#bfe8ff"); o.material.opacity = 0.85; } });
    }
  });

  const motes = dust(380, new THREE.Box3(new THREE.Vector3(-16, -7, 2.6), new THREE.Vector3(16, 6, 9)), 21); (motes.material as THREE.PointsMaterial).color.set("#e8c898"); (motes.material as THREE.PointsMaterial).size = 0.09; scene.add(motes);
  const boardTex = (tick: boolean) => canvasTex(512, 300, (g, w, h) => { g.fillStyle = "#8a5a32"; g.fillRect(0, 0, w, h); g.fillStyle = tick ? "#eef4e4" : "#f4e6d8"; g.fillRect(22, 22, w - 44, h - 44); g.strokeStyle = "#3b2a16"; g.lineWidth = 10; g.strokeRect(5, 5, w - 10, h - 10); g.strokeRect(22, 22, w - 44, h - 44); g.textAlign = "center"; g.fillStyle = tick ? "#2e7d32" : "#b71c1c"; g.font = "bold 92px Georgia"; g.fillText(tick ? "0 БОЛЬНЫХ" : "ХОЛЕРА", w / 2, h / 2 + 10); g.font = "bold 44px Georgia"; g.fillStyle = "#3b2a16"; g.fillText(tick ? "вода из Альтоны" : "вода из Эльбы", w / 2, h / 2 + 80); });
  const mkBoard = (tick: boolean, x: number) => { const gp = new THREE.Group(); const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.1, 3.2, 8), L("#5a3a22")); pole.position.y = 1.6; gp.add(pole); const bd = new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.52, 0.08), [L("#6a4426"), L("#6a4426"), L("#6a4426"), L("#6a4426"), new THREE.MeshLambertMaterial({ map: boardTex(tick) }), L("#6a4426")]); bd.position.y = 3.6; gp.add(bd); gp.position.set(x, 0.12, 2.0); gp.traverse((o: any) => { if (o.isMesh) o.castShadow = true; }); scene.add(gp); return gp; };
  const xSign = mkBoard(false, -9.6), tSign = mkBoard(true, -0.1);
  const sick: PersonSprite[] = [];
  for (const [x, lk] of [[-11.6, STUDENT_B], [-9.8, HAMBURGER], [-8.0, KOCHMAN_A]] as [number, Look][]) { const pp = new PersonSprite(lk, 1.7); pp.mesh.position.set(x, 0.12, 1.75); scene.add(pp.mesh); sick.push(pp); }
  const walkers: PersonSprite[] = [];
  for (const [x, lk] of [[-2.7, HAMBURGER], [-0.2, STUDENT_B], [3.2, KOCHMAN_A]] as [number, Look][]) { const pp = new PersonSprite(lk, 1.7); pp.mesh.position.set(x, 0.12, 1.5); scene.add(pp.mesh); walkers.push(pp); }
  const update: SectionWorld["update"] = (t, p = {}) => {
    (motes.userData.animate as (t: number) => void)(t * 3);
    const sk = p.sick ?? 0, tk = p.tick ?? 0;
    xSign.scale.set(1, Math.max(0.001, sk), 1); tSign.scale.set(1, Math.max(0.001, tk), 1); xSign.visible = sk > 0.01; tSign.visible = tk > 0.01;
    sick.forEach((pp, i) => { pp.mesh.visible = sk > 0.01; pp.draw({ face: { eyes: i % 2 ? "squint" : "closed", brows: "worried", mouth: "frown", sweat: true }, lean: i === 1 ? 1.45 : 0.25 + 0.05 * Math.sin(t * 6 + i), armL: { sh: 0.6, el: 1.7 } }); pp.face(camera); });
    walkers.forEach((wk, i) => { const happy = tk > 0.5; wk.draw({ face: { eyes: happy ? "happy" : "half", brows: happy ? "up" : "flat", mouth: happy ? "smile" : "line", turn: i % 2 ? 0.5 : -0.5 }, walk: happy ? 0 : (t * 1.2 + i * 0.3) % 1, armR: happy ? { sh: 2.8, el: 0.2 } : undefined, bob: happy ? Math.round(Math.abs(Math.sin(t * 9 + i)) * -14) : undefined }); wk.face(camera); });
    const fl = p.flowL ?? 1, fr = p.flowR ?? 1;
    dotsL.forEach((d) => { const k = (d.userData.k + t * 0.25) % 1; d.position.copy(pathL.getPointAt(k)); d.visible = k < fl; });
    dotsR.forEach((d) => { const k = (d.userData.k + t * 0.25) % 1; d.position.copy(pathR.getPointAt(k)); d.visible = k < fr; });
    glow.material.opacity = p.glow ?? 1;
  };
  const ready = Promise.all([ready0, housesReady]).then(() => {});
  return { scene, camera, update, ready };
};
