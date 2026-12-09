// Munich hygiene-institute laboratory, 1892 (warm morning light through tall windows).
import * as THREE from "three";
import { L, box, sh, plankFloor, wallPaper, shelf, table, flask, chalkboard, windowWithShafts, dust, hangingLamp, glowSprite, books } from "./kit";
import { proceduralLambert } from "../engine/mat";
import { loadModels } from "./models";
import { PersonSprite, PETTENKOFER, STUDENT_A, STUDENT_B, KOCH, KOCHMAN_A, KOCHMAN_B, Look } from "./person";
import { canvasTex } from "../engine/tex";

export type LabWorld = {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  pett: PersonSprite;
  studA: PersonSprite;
  studB: PersonSprite;
  crowd: PersonSprite[];
  board: THREE.Group;
  dustP: THREE.Points;
  sun: THREE.DirectionalLight;
  hemi: THREE.HemisphereLight;
  setNight: (k: number) => void;
  calendar: THREE.Mesh;
  setCalendar: (d: number) => void;
  update: (t: number) => void;
  ready: Promise<void>;
};

export const buildLab = (W: number, H: number, opts: { boardText?: "formula" | "water" | "none"; berlin?: boolean; crowd?: [number, number][] } = {}): LabWorld => {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#2a2230");
  const camera = new THREE.PerspectiveCamera(42, W / H, 0.05, 200);
  const hemi = new THREE.HemisphereLight(opts.berlin ? "#fff0dc" : "#f4ecf6", "#b89a86", 2.1);
  scene.add(hemi);
  const sun = new THREE.DirectionalLight("#ffe2b0", 3.4);
  sun.position.set(-6, 7, 5); sun.target.position.set(0, 0, 0);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -7, right: 7, top: 7, bottom: -7, near: 0.5, far: 30 });
  sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.03;
  scene.add(sun, sun.target);
  const fill = new THREE.DirectionalLight("#d8c8ff", 0.6); fill.position.set(4, 3, 8); scene.add(fill);

  // room 9 x 4.2 x 8
  const checker = proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){ vec2 q = floor(wp.xz/0.45); float k = mod(q.x+q.y, 2.0); vec3 c = mix(hexc(240.,228.,206.), hexc(58.,44.,48.), k); vec2 f = fract(wp.xz/0.45); float gr = step(0.03, f.x)*step(0.03, f.y); c = mix(hexc(150.,146.,140.), c, gr); return c*(0.95+0.06*vnoise(wp.xz*3.0)); }`);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(9, 8), opts.berlin ? checker : plankFloor("#c4874c", "#d4975a"));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  const tileM = proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){ vec2 p = abs(wn.z)>0.5 ? wp.xy : wp.zy; float lowBand = step(p.y, 1.25); vec2 f = fract(p/0.16); float gr = step(0.06, f.x)*step(0.06, f.y); float hh = h21(floor(p/0.16)); vec3 c = mix(hexc(246.,236.,214.), hexc(238.,226.,200.), hh); c = mix(c, mix(hexc(30.,150.,132.), hexc(24.,128.,116.), hh), lowBand); if (abs(p.y-1.27)<0.04) c = hexc(160.,60.,50.); c = mix(hexc(196.,196.,190.), c, gr); return c; }`);
  const wallM = opts.berlin ? tileM : wallPaper("#f0dcb6", "#9fb07a", "#2f5a54");
  const HX0 = -0.15, HX1 = 1.05, HY0 = 1.45, HY1 = 3.25;
  const wallPiece = (x0: number, x1: number, y0: number, y1: number) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, y1 - y0), wallM); m.position.set((x0 + x1) / 2, (y0 + y1) / 2, -4); m.receiveShadow = true; scene.add(m); };
  wallPiece(-4.5, HX0, 0, 4.2); wallPiece(HX1, 4.5, 0, 4.2); wallPiece(HX0, HX1, 0, HY0); wallPiece(HX0, HX1, HY1, 4.2);
  const reveal = L("#d8cbb4"); scene.add(box(0.04, HY1 - HY0, 0.3, reveal, HX0, (HY0 + HY1) / 2, -4.15), box(0.04, HY1 - HY0, 0.3, reveal, HX1, (HY0 + HY1) / 2, -4.15), box(HX1 - HX0, 0.04, 0.3, reveal, (HX0 + HX1) / 2, HY0, -4.15), box(HX1 - HX0, 0.04, 0.3, reveal, (HX0 + HX1) / 2, HY1, -4.15));
  const outsideMats: THREE.MeshBasicMaterial[] = [];
  const layer = (wd: number, ht: number, x: number, y: number, z: number, draw: (g: CanvasRenderingContext2D, w: number, h: number) => void, sky = false) => {
    const t = canvasTex(1024, Math.round(1024 * ht / wd), draw);
    const m = new THREE.MeshBasicMaterial({ map: t, transparent: !sky, fog: false }); outsideMats.push(m);
    const p = new THREE.Mesh(new THREE.PlaneGeometry(wd, ht), m); p.position.set(x, y, z); if (sky) p.userData.ndHide = true; scene.add(p); return p;
  };
  const INKC = "#3e3941";
  const moon = glowSprite("rgba(255,250,220,0.95)", 0.9); moon.position.set(0.8, 3.4, -11); moon.material.opacity = 0; scene.add(moon);
  layer(16, 10, 0.45, 3.0, -16, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, opts.berlin ? "#9cc0dc" : "#7fb8ea"); gr.addColorStop(0.7, opts.berlin ? "#d8e4ea" : "#d4ecfa"); g.fillStyle = gr; g.fillRect(0, 0, w, h); g.fillStyle = "#ffffff"; for (const [x, y, r] of [[300, 240, 60], [370, 220, 75], [440, 250, 55], [700, 330, 50], [760, 310, 62]]) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); } }, true);
  // far: Alps (Munich) / flat smoky horizon (Berlin)
  layer(16, 4.6, 0.45, 3.1, -12, (g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = opts.berlin ? "#b9c2cc" : "#aebfd8"; g.beginPath(); g.moveTo(0, h); const R = (k: number) => Math.abs(Math.sin(k * 12.9898) * 43758.5) % 1; for (let i = 0; i <= 12; i++) g.lineTo(i * w / 12, h * (opts.berlin ? 0.72 + R(i) * 0.06 : 0.35 + R(i) * 0.3)); g.lineTo(w, h); g.closePath(); g.fill(); if (!opts.berlin) { g.fillStyle = "#eef4fa"; for (let i = 1; i < 12; i += 2) { const x = i * w / 12, y = h * (0.35 + R(i) * 0.3); g.beginPath(); g.moveTo(x - 40, y + 50); g.lineTo(x, y); g.lineTo(x + 40, y + 50); g.closePath(); g.fill(); } } });
  // mid: the landmark
  layer(5.2, 2.6, 0.55, 1.0, -8.5, (g, w, h) => {
    g.clearRect(0, 0, w, h); g.lineWidth = 7; g.strokeStyle = INKC;
    const R = (k: number) => Math.abs(Math.sin(k * 78.233) * 43758.5) % 1;
    for (let i = 0; i < 14; i++) { const x0 = i * w / 14, bw = w / 14 + 8, top = h * (0.62 + R(i) * 0.12); g.fillStyle = opts.berlin ? ["#c9c2b4", "#b8b0a2", "#d4ccbc"][i % 3] : ["#e9d8bc", "#dcc6a6", "#efe0c8"][i % 3]; g.fillRect(x0, top, bw, h - top); g.fillStyle = opts.berlin ? "#6a6e78" : "#b8604a"; g.beginPath(); g.moveTo(x0 - 6, top); g.lineTo(x0 + bw / 2, top - 40); g.lineTo(x0 + bw + 6, top); g.closePath(); g.fill(); g.stroke(); }
    if (opts.berlin) { // cathedral dome + chimneys with smoke
      g.fillStyle = "#cfc6b4"; g.fillRect(w * 0.42, h * 0.42, w * 0.2, h * 0.3); g.strokeRect(w * 0.42, h * 0.42, w * 0.2, h * 0.3);
      g.fillStyle = "#5f9e8e"; g.beginPath(); g.ellipse(w * 0.52, h * 0.42, w * 0.085, h * 0.16, 0, Math.PI, 0); g.fill(); g.stroke(); g.fillRect(w * 0.515, h * 0.2, w * 0.01, h * 0.07);
      for (const x of [0.15, 0.78, 0.9]) { g.fillStyle = "#8a4a38"; g.fillRect(w * x, h * 0.4, 18, h * 0.3); g.fillStyle = "rgba(200,200,210,0.85)"; for (let k = 0; k < 4; k++) { g.beginPath(); g.arc(w * x + 9 + k * 16, h * 0.36 - k * 22, 18 + k * 6, 0, 7); g.fill(); } }
    } else { // Frauenkirche: twin brick towers with green onion domes
      for (const x of [0.4, 0.55]) { g.fillStyle = "#b8604a"; g.fillRect(w * x, h * 0.3, w * 0.08, h * 0.45); g.strokeRect(w * x, h * 0.3, w * 0.08, h * 0.45); g.fillStyle = "#4f9a7a"; g.beginPath(); g.ellipse(w * (x + 0.04), h * 0.3, w * 0.05, h * 0.09, 0, Math.PI, 0); g.fill(); g.stroke(); g.fillRect(w * (x + 0.035), h * 0.13, w * 0.01, h * 0.08); for (let k = 0; k < 4; k++) { g.fillStyle = "#3a3048"; g.fillRect(w * (x + 0.025), h * (0.38 + k * 0.08), w * 0.03, h * 0.04); } }
      g.fillStyle = "#b8604a"; g.fillRect(w * 0.38, h * 0.6, w * 0.27, h * 0.2);
    }
  });
  // near roofs right outside
  layer(4.2, 1.6, 0.45, 1.25, -5.2, (g, w, h) => { g.clearRect(0, 0, w, h); g.lineWidth = 8; g.strokeStyle = INKC; for (let i = 0; i < 4; i++) { const x0 = i * w / 4 - 20, bw = w / 4 + 40, top = h * (0.35 + (i % 2) * 0.12); g.fillStyle = opts.berlin ? "#5e6472" : "#a8503c"; g.beginPath(); g.moveTo(x0, h); g.lineTo(x0, top + 60); g.lineTo(x0 + bw / 2, top); g.lineTo(x0 + bw, top + 60); g.lineTo(x0 + bw, h); g.closePath(); g.fill(); g.stroke(); g.fillStyle = "#7a4a38"; g.fillRect(x0 + bw * 0.7, top - 10, 22, 60); g.strokeRect(x0 + bw * 0.7, top - 10, 22, 60); } });
  const left = new THREE.Mesh(new THREE.PlaneGeometry(8, 4.2), wallM); left.rotation.y = Math.PI / 2; left.position.set(-4.5, 2.1, 0); left.receiveShadow = true; scene.add(left);
  const right = new THREE.Mesh(new THREE.PlaneGeometry(8, 4.2), wallM); right.rotation.y = -Math.PI / 2; right.position.set(4.5, 2.1, 0); right.receiveShadow = true; scene.add(right);
  const ceil = new THREE.Mesh(new THREE.PlaneGeometry(9, 8), L("#efe2cc")); ceil.rotation.x = Math.PI / 2; ceil.position.y = 4.2; scene.add(ceil);
  for (let i = -3; i <= 3; i++) scene.add(sh(box(0.18, 0.2, 8, L(opts.berlin ? "#8a96a6" : "#6e4628"), i * 1.3, 4.1, 0)));
  // skirting
  scene.add(sh(box(9, 0.15, 0.04, L("#4a2c1c"), 0, 0.075, -3.98)));

  const sideWins: THREE.Group[] = [];
  // windows on the left wall (light comes in from the left/back)
  for (const z of [-2.2, 0.6]) {
    const w = windowWithShafts(1.3, 2.2, "#f4f0dc", 6, new THREE.Vector3(0.9, -0.6, 0.15));
    w.rotation.y = Math.PI / 2; w.position.set(-4.47, 2.25, z);
    scene.add(w); sideWins.push(w);
  }
  // shelves on the back wall
  if (!opts.berlin) { const s1 = shelf(3.0, 5, 11); s1.position.set(-1.8, 0, -3.8); scene.add(s1); }
  if (!opts.berlin) {
    const s2 = new THREE.Group(); const wd = L("#5a3820"); const W2 = 2.4;
    for (let i = 0; i < 5; i++) { const y = 0.4 + i * 0.45; s2.add(box(W2, 0.04, 0.32, wd, 0, y, 0)); for (let x = -W2 / 2 + 0.06; x < W2 / 2 - 0.3; x += 0.36) { const b = books(5 + ((i * 7 + Math.round(x * 10)) % 4), 500 + i * 31 + Math.round(x * 100)); b.position.set(x, y + 0.02, 0); s2.add(b); } }
    s2.add(box(0.06, 2.7, 0.34, wd, -W2 / 2, 1.35, 0), box(0.06, 2.7, 0.34, wd, W2 / 2, 1.35, 0), box(W2 + 0.12, 0.08, 0.36, wd, 0, 2.7, 0));
    const globe = new THREE.Group(); const gt = canvasTex(256, 128, (g, w, h) => { g.fillStyle = "#6fb0d8"; g.fillRect(0, 0, w, h); g.fillStyle = "#d8c88a"; for (const [x, y, rx, ry] of [[60, 50, 30, 22], [120, 70, 22, 34], [190, 45, 40, 20], [200, 95, 18, 14]]) { g.beginPath(); g.ellipse(x, y, rx, ry, 0.3, 0, 7); g.fill(); } });
    const gs = new THREE.Mesh(new THREE.SphereGeometry(0.2, 20, 14), new THREE.MeshLambertMaterial({ map: gt })); gs.position.y = 0.32; gs.rotation.z = 0.4; globe.add(gs, box(0.05, 0.12, 0.05, L("#8a6a3a"), 0, 0.06, 0)); globe.position.set(0.6, 2.74, 0); s2.add(globe);
    s2.position.set(2.6, 0, -3.8); scene.add(sh(s2));
  } else {
    for (const [cx, cw] of [[-1.8, 3.0], [2.6, 2.4]] as [number, number][]) {
      const cab = new THREE.Group(); const wm = L("#eef0ec");
      cab.add(box(cw, 2.6, 0.05, wm, 0, 1.3, -0.16), box(0.06, 2.6, 0.36, wm, -cw / 2, 1.3, 0), box(0.06, 2.6, 0.36, wm, cw / 2, 1.3, 0), box(cw + 0.1, 0.08, 0.38, wm, 0, 2.62, 0), box(cw, 0.5, 0.36, wm, 0, 0.25, 0));
      for (let i = 0; i < 4; i++) { const y = 0.75 + i * 0.47; cab.add(box(cw, 0.03, 0.32, wm, 0, y, 0));
        for (let x = -cw / 2 + 0.12; x < cw / 2 - 0.1; x += 0.36) { if ((i + Math.round(x * 3)) % 3 === 0) { const st = new THREE.Group(); for (let k = 0; k < 4; k++) { const d = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.025, 16), new THREE.MeshLambertMaterial({ color: "#d8e8ec", transparent: true, opacity: 0.85 })); d.position.y = 0.015 + k * 0.03; st.add(d); } st.position.set(x + 0.1, y + 0.015, 0); cab.add(st); }
          else { const rack = new THREE.Group(); rack.add(box(0.3, 0.03, 0.1, L("#8a6a3a"), 0, 0.08, 0)); for (let k = 0; k < 5; k++) { const tb = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.17, 8), L(["#c8d890", "#e8d070", "#d8a0a0", "#a8d0c8", "#e0e0d0"][(k + i) % 5])); tb.position.set(-0.12 + k * 0.06, 0.09, 0); rack.add(tb); } rack.position.set(x + 0.12, y + 0.015, 0); cab.add(rack); } } }
      const glass = new THREE.Mesh(new THREE.PlaneGeometry(cw - 0.1, 2.0), new THREE.MeshLambertMaterial({ color: "#cfe6ee", transparent: true, opacity: 0.18, depthWrite: false })); glass.position.set(0, 1.6, 0.18); glass.userData.ndHide = true; cab.add(glass);
      cab.add(box(0.04, 2.0, 0.04, wm, 0, 1.6, 0.18));
      cab.position.set(cx, 0, -3.78); scene.add(sh(cab));
    }
  }
  // chalkboard on the right wall
  const board = chalkboard(2.6, 1.4, (g, W2, H2) => {
    g.strokeStyle = "rgba(245,245,235,0.92)"; g.fillStyle = "rgba(245,245,235,0.92)"; g.lineWidth = 7; g.lineCap = "round";
    g.font = "bold 120px Georgia, serif";
    if (opts.boardText === "formula" || opts.boardText === "water") {
      g.font = "bold 92px Georgia, serif"; g.fillText("МИКРОБ + ПОЧВА", W2 * 0.06, H2 * 0.4); g.fillText("= ХОЛЕРА", W2 * 0.3, H2 * 0.72);
      if (opts.boardText === "water") { g.strokeStyle = "rgba(230,80,70,0.95)"; g.lineWidth = 16; g.beginPath(); g.moveTo(W2 * 0.04, H2 * 0.3); g.lineTo(W2 * 0.96, H2 * 0.8); g.moveTo(W2 * 0.04, H2 * 0.8); g.lineTo(W2 * 0.96, H2 * 0.3); g.stroke(); g.fillStyle = "#ffe066"; g.font = "bold 150px Georgia, serif"; g.save(); g.translate(W2 * 0.5, H2 * 0.62); g.rotate(-0.12); g.textAlign = "center"; g.fillText("ВОДА!", 0, 0); g.restore(); }
    } else {
      g.font = "60px Georgia, serif"; g.fillText("Hygiene", W2 * 0.1, H2 * 0.3);
      g.beginPath(); g.moveTo(W2 * 0.1, H2 * 0.4); g.lineTo(W2 * 0.6, H2 * 0.4); g.stroke();
      for (let i = 0; i < 4; i++) { g.beginPath(); g.moveTo(W2 * 0.12, H2 * (0.52 + i * 0.1)); g.lineTo(W2 * (0.4 + i * 0.07), H2 * (0.52 + i * 0.1)); g.stroke(); }
    }
  });
  board.rotation.y = -Math.PI / 2; board.position.set(4.46, 2.1, -0.6); scene.add(board);
  // main lab table with glassware
  void table;
  const R = [["#2f9ca2", "round", -0.8, -0.3], ["#d9a441", "cone", -0.45, 0.1], ["#e6e0c8", "bottle", 0.9, -0.35], ["#a84a4a", "tube", 0.5, 0.2], ["#7ab158", "cone", 1.05, 0.15]] as const;
  void R;

  // microscope + rack of tubes
  const scope = new THREE.Group();
  scope.add(box(0.26, 0.04, 0.2, L("#2b2a33"), 0, 0.02, 0), box(0.05, 0.36, 0.05, L("#2b2a33"), -0.06, 0.2, 0));
  const tube = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.3, 12), L("#b98a3a")); tube.position.set(0.0, 0.3, 0); tube.rotation.z = 0.3; scope.add(tube);
  scope.position.set(-0.25, 0.85, -0.85); void sh;
  // side table (right) for the soda
  const t2 = table(1.1, 0.7, 0.8, "#7a4a2a"); t2.position.set(2.6, 0, 0.8); scene.add(t2);
  const jar = flask("#f2f2f2", "bottle", 1.4); jar.position.set(2.4, 0.83, 0.8); scene.add(jar);
  // wall clock & calendar
  const clockTex = canvasTex(256, 256, (g) => { g.fillStyle = "#f3ead6"; g.beginPath(); g.arc(128, 128, 120, 0, 7); g.fill(); g.strokeStyle = "#3e3941"; g.lineWidth = 12; g.stroke(); g.lineWidth = 6; for (let i = 0; i < 12; i++) { const a = (i / 12) * Math.PI * 2; g.beginPath(); g.moveTo(128 + Math.cos(a) * 95, 128 + Math.sin(a) * 95); g.lineTo(128 + Math.cos(a) * 108, 128 + Math.sin(a) * 108); g.stroke(); } });
  const clock = new THREE.Mesh(new THREE.CircleGeometry(0.28, 32), new THREE.MeshLambertMaterial({ map: clockTex })); clock.position.set(0.6, 3.2, -3.97); scene.add(clock);
  const hand = box(0.02, 0.2, 0.01, L("#3e3941"), 0, 0.08, 0); const handG = new THREE.Group(); handG.add(hand); handG.position.set(0.6, 3.2, -3.95); scene.add(handG);
  let calDay = 7;
  const calTex = canvasTex(256, 320, () => {});
  const drawCal = (d: number) => { const c = calTex.image as HTMLCanvasElement; const g = c.getContext("2d")!; g.fillStyle = "#f4efe4"; g.fillRect(0, 0, 256, 320); g.fillStyle = "#b8352f"; g.fillRect(0, 0, 256, 70); g.fillStyle = "#fff"; g.font = "bold 44px Georgia"; g.textAlign = "center"; g.fillText("ОКТЯБРЬ", 128, 50); g.fillStyle = "#2a2230"; g.font = "bold 170px Georgia"; g.fillText(String(d), 128, 250); g.font = "30px Georgia"; g.fillText("1892", 128, 300); g.strokeStyle = "#3e3941"; g.lineWidth = 8; g.strokeRect(4, 4, 248, 312); calTex.needsUpdate = true; };
  drawCal(calDay);
  const calendar = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 0.62), new THREE.MeshLambertMaterial({ map: calTex })); calendar.position.set(1.5, 2.9, -3.97); if (!opts.berlin) scene.add(calendar);
  const lamp = hangingLamp(1.1); lamp.position.set(0.2, 4.2, -0.6); if (!opts.berlin) scene.add(lamp);
  const lampGlow = glowSprite("rgba(255,220,150,0.6)", 1.2); lampGlow.position.set(0.2, 3.0, -0.6); if (!opts.berlin) scene.add(lampGlow);
  // --- set dressing: rug, back window with a city view, portraits, plant, coat stand, crates, stool, posters ---
  const rugTex = canvasTex(512, 320, (g, w, h) => { g.fillStyle = opts.berlin ? "#2e4a7a" : "#9a2f34"; g.fillRect(0, 0, w, h); g.strokeStyle = "#e8c66a"; g.lineWidth = 14; g.strokeRect(20, 20, w - 40, h - 40); g.lineWidth = 5; g.strokeRect(44, 44, w - 88, h - 88); for (let i = 0; i < 5; i++) { g.fillStyle = i % 2 ? "#e8c66a" : (opts.berlin ? "#9fc0e0" : "#e9a07a"); g.beginPath(); g.ellipse(w / 2, h / 2, 140 - i * 26, 80 - i * 15, 0, 0, 7); g.fill(); } for (let x = 30; x < w - 20; x += 22) { g.fillStyle = "#e8c66a"; g.fillRect(x, 0, 6, 12); g.fillRect(x, h - 12, 6, 12); } });
  const rug = new THREE.Mesh(new THREE.PlaneGeometry(3.6, 2.3), new THREE.MeshLambertMaterial({ map: rugTex })); rug.rotation.x = -Math.PI / 2; rug.position.set(0.3, 0.012, 0.6); rug.receiveShadow = true; if (!opts.berlin) scene.add(rug);
  const viewTex = canvasTex(512, 768, (g, w, h) => {
    const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, "#8fc4ee"); gr.addColorStop(1, "#d8eefa"); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    g.fillStyle = "#ffffff"; for (const [x, y, r] of [[120, 160, 50], [170, 150, 60], [230, 170, 45], [380, 240, 40], [420, 230, 50]]) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
    // Munich / Berlin roofs and a church tower
    g.fillStyle = "#b85a44"; g.strokeStyle = "#3e3941"; g.lineWidth = 6;
    const roofs = [[0, 520, 150, 420], [130, 560, 260, 460], [240, 500, 400, 400], [380, 540, 512, 450]];
    for (const [x0, y0, x1, yt] of roofs) { g.fillStyle = "#e8dcc4"; g.fillRect(x0, y0, x1 - x0, h - y0); g.strokeRect(x0, y0, x1 - x0, h - y0); g.fillStyle = "#b85a44"; g.beginPath(); g.moveTo(x0 - 10, y0); g.lineTo((x0 + x1) / 2, yt); g.lineTo(x1 + 10, y0); g.closePath(); g.fill(); g.stroke(); for (let k = 0; k < 3; k++) { g.fillStyle = "#3a4a6a"; g.fillRect(x0 + 20 + k * 40, y0 + 50, 22, 32); } }
    g.fillStyle = "#d9cfb8"; g.fillRect(300, 230, 70, 300); g.strokeRect(300, 230, 70, 300);
    g.fillStyle = "#3f7a6a"; g.beginPath(); g.moveTo(290, 235); g.quadraticCurveTo(335, 120, 380, 235); g.closePath(); g.fill(); g.stroke();
    g.beginPath(); g.arc(335, 140, 26, 0, 7); g.fill(); g.stroke();
  });
  const backWin = new THREE.Group();
  void viewTex;
  const frM = L("#efe6d6"); for (const x of [-0.6, 0, 0.6]) backWin.add(box(0.07, 1.86, 0.08, frM, x, 0, 0.03)); for (const y of [-0.9, 0, 0.9]) backWin.add(box(1.27, 0.07, 0.08, frM, 0, y, 0.03));
  backWin.add(box(1.5, 0.08, 0.25, frM, 0, -0.96, 0.1));
  backWin.position.set(0.45, 2.35, -3.97); scene.add(backWin);
  const potPlant = new THREE.Group(); potPlant.add(new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.1, 0.22, 12), L("#b8603e")));
  for (let k = 0; k < 7; k++) { const lf = new THREE.Mesh(new THREE.SphereGeometry(0.1, 8, 6), L(k % 2 ? "#5aa040" : "#4a8a34")); lf.scale.set(0.6, 1.6, 0.3); lf.position.set(Math.cos(k) * 0.08, 0.28, Math.sin(k) * 0.08); lf.rotation.z = Math.cos(k * 2) * 0.5; potPlant.add(lf); }
  potPlant.position.set(0.45, 1.39 + 0.11, -3.82); if (!opts.berlin) scene.add(sh(potPlant));
  const portrait = (x: number, y: number, z: number, ry: number, col: string, seed: number) => { const t = canvasTex(256, 320, (g) => { g.fillStyle = "#c9a24a"; g.fillRect(0, 0, 256, 320); g.fillStyle = col; g.fillRect(22, 22, 212, 276); g.fillStyle = "#f7f1e6"; g.beginPath(); g.ellipse(128, 140, 60, 56, 0, 0, 7); g.fill(); g.strokeStyle = "#3e3941"; g.lineWidth = 7; g.stroke(); g.fillStyle = "#3e3941"; g.fillRect(100, 140, 14, 8); g.fillRect(142, 140, 14, 8); g.fillRect(seed % 2 ? 96 : 110, 172, seed % 2 ? 64 : 36, 8); g.fillStyle = "#2a2a3a"; g.beginPath(); g.ellipse(128, 290, 90, 80, 0, Math.PI, 0); g.fill(); }); const m = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 0.62), new THREE.MeshLambertMaterial({ map: t })); m.position.set(x, y, z); m.rotation.y = ry; scene.add(m); };
  if (!opts.berlin) { portrait(-3.0, 3.05, -3.97, 0, "#5a7a4a", 1); portrait(2.0, 3.25, -3.97, 0, "#8a5a3a", 2); }
  else {
    const sign = canvasTex(1024, 200, (g, w, h) => { g.fillStyle = "#24324a"; g.fillRect(0, 0, w, h); g.strokeStyle = "#d9b45a"; g.lineWidth = 12; g.strokeRect(8, 8, w - 16, h - 16); g.fillStyle = "#f0dca0"; g.font = "bold 58px Georgia"; g.textAlign = "center"; g.fillText("ИНСТИТУТ ИНФЕКЦИЙ", w / 2, 82); g.fillText("БЕРЛИН", w / 2, 156); });
    const sm = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 0.5), new THREE.MeshLambertMaterial({ map: sign })); sm.position.set(-1.8, 3.55, -3.96); scene.add(sm);
    // gas wall lamps
    for (const [x, y, z, ry] of [[-3.6, 2.7, -3.96, 0], [3.3, 2.7, -3.96, 0], [-4.46, 2.8, -1.0, Math.PI / 2]] as [number, number, number, number][]) {
      const gl = new THREE.Group(); gl.add(box(0.06, 0.06, 0.25, L("#8a6a3a"), 0, 0, 0.12)); const shade = new THREE.Mesh(new THREE.SphereGeometry(0.1, 12, 10), new THREE.MeshBasicMaterial({ color: "#fff0c8" })); shade.position.set(0, 0.08, 0.25); gl.add(shade);
      const gg = glowSprite("rgba(255,210,140,0.7)", 0.9); gg.position.set(0, 0.08, 0.3); gl.add(gg); const pl = new THREE.PointLight("#ffcf90", 1.6, 4, 2); pl.position.set(0, 0.08, 0.4); gl.add(pl);
      gl.position.set(x, y, z); gl.rotation.y = ry; scene.add(gl); }
    // incubator (Brutschrank)
    const inc = new THREE.Group(); inc.add(box(0.9, 1.3, 0.7, L("#b8784a"), 0, 0.65, 0), box(0.95, 0.06, 0.75, L("#8a5a32"), 0, 1.32, 0));
    const port = new THREE.Mesh(new THREE.CircleGeometry(0.17, 20), new THREE.MeshBasicMaterial({ color: "#ffb860" })); port.position.set(0, 0.85, 0.36); inc.add(port);
    for (const dx of [-0.25, 0.25]) { const dial = new THREE.Mesh(new THREE.CircleGeometry(0.07, 16), L("#f0ead8")); dial.position.set(dx, 0.4, 0.36); inc.add(dial); }
    const th = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.4, 8), L("#d84a3a")); th.position.set(0, 1.55, 0); inc.add(th);
    inc.position.set(3.75, 0, -2.9); inc.rotation.y = -0.4; scene.add(sh(inc));
    // petri dishes on the main table
    for (let k = 0; k < 6; k++) { const d = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.02, 18), new THREE.MeshLambertMaterial({ color: "#e8f0e8" })); d.position.set(-0.7 + k * 0.18, 0.865, -0.25 + (k % 2) * 0.12); scene.add(d); const sp = new THREE.Mesh(new THREE.CircleGeometry(0.05, 14), L(k % 2 ? "#e8d070" : "#d8b0a0")); sp.rotation.x = -Math.PI / 2; sp.position.set(d.position.x, 0.877, d.position.z); scene.add(sp); }
  }
  const poster = canvasTex(400, 560, (g, w, h) => { g.fillStyle = "#f4ecd8"; g.fillRect(0, 0, w, h); g.strokeStyle = "#3e3941"; g.lineWidth = 10; g.strokeRect(5, 5, w - 10, h - 10); g.fillStyle = "#3e3941"; g.font = "bold 46px Georgia"; g.textAlign = "center"; g.fillText(opts.berlin ? "МИКРОБ-" : "ПОЧВА", w / 2, 70); g.fillText(opts.berlin ? "ЗАПЯТАЯ" : "+ ВОДА", w / 2, 120);
    if (opts.berlin) { g.strokeStyle = "#2f9ca2"; g.lineWidth = 26; g.lineCap = "round"; g.beginPath(); g.arc(200, 330, 90, 0.6, 2.5); g.stroke(); g.lineWidth = 6; g.beginPath(); g.moveTo(275, 390); g.quadraticCurveTo(330, 420, 300, 480); g.stroke(); }
    else { for (let i = 0; i < 5; i++) { g.fillStyle = ["#7a5030", "#a8703e", "#c9a46a", "#8fb8d8", "#5a8ab8"][i]; g.fillRect(60, 180 + i * 64, 280, 60); } } });
  const pm = new THREE.Mesh(new THREE.PlaneGeometry(0.85, 1.2), new THREE.MeshLambertMaterial({ map: poster })); pm.rotation.y = Math.PI / 2; pm.position.set(-4.46, 2.4, -0.8); scene.add(pm);
  const stand = new THREE.Group(); stand.add(box(0.05, 1.8, 0.05, L("#5a3a22"), 0, 0.9, 0)); for (const a of [0, 2.1, 4.2]) { const lg = box(0.04, 0.04, 0.4, L("#5a3a22"), Math.sin(a) * 0.15, 0.05, Math.cos(a) * 0.15); lg.rotation.y = a; stand.add(lg); }
  const hat = new THREE.Group(); hat.add(new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, 0.2, 14), L("#26222b")), new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.02, 16), L("#26222b"))); hat.position.y = 1.86; stand.add(hat);
  const coat = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.25, 1.0, 10), L(opts.berlin ? "#4a3a2a" : "#3a4a6a")); coat.position.y = 1.25; stand.add(coat);
  stand.position.set(-3.6, 0, -3.2); if (!opts.berlin) scene.add(sh(stand));
  if (!opts.berlin) for (const [x, z, k] of [[3.7, -3.2, 0], [3.95, -2.6, 1], [3.75, -2.9, 2]] as [number, number, number][]) { const c = box(0.55, 0.45, 0.45, L(k === 1 ? "#a8763e" : "#b88848"), x, 0.225 + (k === 2 ? 0.45 : 0), z); c.rotation.y = k * 0.3; scene.add(sh(c)); }
  const stool = new THREE.Group(); stool.add(new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.05, 14), L("#8a5a32"))); stool.children[0].position.y = 0.6; for (const a of [0, 2.1, 4.2]) { const lg = box(0.04, 0.6, 0.04, L("#6a4224"), Math.sin(a) * 0.14, 0.3, Math.cos(a) * 0.14); stool.add(lg); } stool.position.set(-1.3, 0, -1.2); scene.add(sh(stool));
  const dustP = dust(260, new THREE.Box3(new THREE.Vector3(-4, 0.5, -3), new THREE.Vector3(1.5, 3.6, 2)), 5);
  scene.add(dustP);

  // cast
  const pett = new PersonSprite(opts.berlin ? KOCH : PETTENKOFER, 1.85);
  pett.mesh.position.set(0.3, 0, 0.35); scene.add(pett.mesh);
  const studA = new PersonSprite(opts.berlin ? KOCHMAN_A : STUDENT_A, 1.8); studA.mesh.position.set(-1.6, 0, 0.6); scene.add(studA.mesh);
  const studB = new PersonSprite(opts.berlin ? KOCHMAN_B : STUDENT_B, 1.75); studB.mesh.position.set(1.9, 0, 0.9); scene.add(studB.mesh);
  // extra students (crowd): varied looks
  const CROWD_LOOKS: Look[] = [
    { seed: 91, coat: "#2f5a7a", vest: "#eae4d8", tie: "#c0392b", hair: "side", hairColor: "#2a2024", trousers: "#2a2d36", glasses: true },
    { seed: 92, coat: "#8a4a3a", vest: "#eae4d8", tie: "#2f9ca2", hair: "curly", hairColor: "#7a4a2a", trousers: "#33302e" },
    { seed: 93, coat: "#4a4a5a", vest: "#eae4d8", tie: "#d9a441", hair: "cap", hairColor: "#3a2a22", trousers: "#2a2a2e", mustache: true },
    { seed: 94, coat: "#6a7a3e", vest: "#eae4d8", tie: "#8a3a5a", hair: "side", hairColor: "#c9a24a", trousers: "#3a3a2e" },
    { seed: 95, coat: "#5a3a5a", vest: "#eae4d8", tie: "#d9a441", hair: "curly", hairColor: "#1e1a1e", trousers: "#2e2a33", glasses: true },
    { seed: 96, coat: "#9a6a3a", vest: "#eae4d8", tie: "#2f5a7a", hair: "side", hairColor: "#5b4a3e", trousers: "#3a2f2a" },
    { seed: 97, coat: "#3e5a4a", vest: "#eae4d8", tie: "#c0392b", hair: "bald", trousers: "#2b2d3e", mustache: true },
  ];
  const crowd: PersonSprite[] = [];
  (opts.crowd || []).forEach(([x, z], i) => { const p = new PersonSprite(CROWD_LOOKS[i % CROWD_LOOKS.length], 1.68 + ((i * 37) % 10) * 0.016); p.mesh.position.set(x, 0, z); scene.add(p.mesh); crowd.push(p); });
  // contact shadows under the cards
  const blobTex = canvasTex(64, 64, (g) => { const gr = g.createRadialGradient(32, 32, 2, 32, 32, 32); gr.addColorStop(0, "rgba(52,36,44,0.6)"); gr.addColorStop(1, "rgba(80,50,120,0)"); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); });
  for (const p of [pett, studA, studB, ...crowd]) { const b = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 0.35), new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false })); b.rotation.x = -Math.PI / 2; b.position.set(p.mesh.position.x, 0.01, p.mesh.position.z); b.userData.ndHide = true; scene.add(b); p.mesh.userData.blob = b; }

  const setNight = (k: number) => {
    sun.intensity = 3.4 * (1 - k); hemi.intensity = 2.1 * (1 - k * 0.55); fill.intensity = 0.6 + k * 0.9;
    hemi.color.set(new THREE.Color("#f4ecf6").lerp(new THREE.Color("#1554d9"), k)); hemi.groundColor.set(new THREE.Color("#b89a86").lerp(new THREE.Color("#142885"), k));
    fill.color.set(new THREE.Color("#d8c8ff").lerp(new THREE.Color("#3a5ae0"), k));
    (lamp.children[3] as THREE.PointLight).intensity = 3 + k * 9; lampGlow.material.opacity = 0.6 + k * 0.4;
    const night = new THREE.Color("#1a2a78"); for (const m of outsideMats) m.color.set(new THREE.Color(1, 1, 1).lerp(night, k * 0.92));
    moon.material.opacity = k; for (const w of sideWins) w.children.forEach((c: any, i) => { if (i === 0) c.material.color.set(new THREE.Color("#f4f0dc").lerp(new THREE.Color("#22327a"), k)); else if (c.material?.blending === THREE.AdditiveBlending) c.material.opacity = 0.5 * (1 - k); });
  };
  const setCalendar = (d: number) => { if (d !== calDay) { calDay = d; drawCal(d); } };
  const update = (t: number) => { (dustP.userData.animate as (t: number) => void)(t); handG.rotation.z = -t * 0.6; for (const p of [pett, studA, studB, ...crowd]) { p.face(camera); (p.mesh.userData.blob as THREE.Mesh).position.set(p.mesh.position.x, 0.01, p.mesh.position.z); } };
  const ready = loadModels(["lab_table", "flasks", "microscope"]).then((m) => {
    m.lab_table.position.set(0.2, 0, -0.6); scene.add(m.lab_table);
    if (!opts.berlin) { m.flasks.position.set(0.85, 0.86, -0.72); m.flasks.rotation.y = -0.3; m.flasks.scale.setScalar(1.25); scene.add(m.flasks); }
    const mic = m.microscope; mic.scale.setScalar(1.25);
    if (opts.berlin) { mic.position.set(0.95, 0.86, -0.8); mic.rotation.y = -0.6; scene.add(mic); const m2 = mic.clone(true); m2.position.set(-0.75, 0.86, -0.85); m2.rotation.y = 0.5; scene.add(m2); }
    else { mic.position.set(-0.55, 0.86, -0.85); mic.rotation.y = 0.4; scene.add(mic); }
  });
  return { scene, camera, pett, studA, studB, crowd, board, dustP, sun, hemi, setNight, calendar, setCalendar, update, ready };
};
