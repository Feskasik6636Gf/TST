// Microscopic / inside-the-body sets: eyepiece drop of water, stomach, blood vessel, sand filter.
import * as THREE from "three";
import { L, box, vibrio, glowSprite } from "./kit";
import { rng, canvasTex } from "../engine/tex";
import { proceduralLambert } from "../engine/mat";
import { NDMaterial } from "../engine/post";
import { G, INK, drawHead, blobFill, smoothClosed, V, limb } from "../engine/toon2d";

export type MicroWorld = {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  vibrios: THREE.Group[];
  cards: { mesh: THREE.Mesh; draw: (t: number, p: any) => void }[];
  update: (t: number, p?: any) => void;
  overlay?: THREE.Scene;
  overlayCamera?: THREE.Camera;
};

const tunnel = (r: number, len: number, glsl: string, uT: { value: number }) => {
  const g = new THREE.CylinderGeometry(r, r, len, 48, 60, true);
  g.rotateX(Math.PI / 2);
  const pos = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const k = 1 + 0.12 * Math.sin(z * 0.5) * Math.cos(Math.atan2(y, x) * 3 + z * 0.2) + 0.06 * Math.sin(z * 1.3 + x);
    pos.setXYZ(i, x * k, y * k, z);
  }
  g.computeVertexNormals();
  const m = proceduralLambert(glsl, { uT }, { side: THREE.BackSide }, 0.35);
  return new THREE.Mesh(g, m);
};

// 2D "cell" character card (white blood cell veteran with medal / acid guard)
const cardSprite = (w: number, h: number, size: number, draw: (g: G, t: number, p: any) => void) => {
  const c = document.createElement("canvas"); c.width = w; c.height = h;
  const g = c.getContext("2d")!;
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(size * (w / h), size), new THREE.MeshBasicMaterial({ map: tex, transparent: true, alphaTest: 0.02, fog: false }));
  mesh.userData.nd = NDMaterial({ alphaMap: tex, noEdge: true });
  return { mesh, draw: (t: number, p: any) => { g.clearRect(0, 0, w, h); draw(g, t, p); tex.needsUpdate = true; } };
};

export const veteranCell = (seed: number, hero = true) => cardSprite(600, 600, hero ? 1.6 : 1.1 + (seed % 3) * 0.15, (g, t, p) => {
  const cx = 300, cy = 300;
  // lumpy white cell body with pseudopods
  const pts: V[] = [];
  for (let i = 0; i < 14; i++) { const a = (i / 14) * Math.PI * 2; const r = 230 + 26 * Math.sin(a * 3 + t * 2 + seed) + 14 * Math.sin(a * 5 - t * 3); pts.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.92]); }
  blobFill(g, smoothClosed(pts, 6), hero ? "#f3f0f6" : ["#eef4f0", "#f6efe6", "#ece8f6"][seed % 3], { outline: 14, shade: "rgba(150,130,190,0.3)", seed });
  // nucleus lobes
  g.fillStyle = "rgba(170,140,210,0.6)"; for (const [x, y, r] of [[-70, 60, 50], [10, 90, 46], [80, 50, 40]]) { g.beginPath(); g.arc(cx + x, cy + y, r, 0, 7); g.fill(); }
  drawHead(g, cx, cy - 60, 110, seed, { eyes: p?.eyes || "half", brows: p?.brows || "angry", mouth: p?.mouth || "smirk", turn: p?.turn || 0 }, { fill: "rgba(0,0,0,0)", shade: "rgba(0,0,0,0)", tilt: 0 });
  if (!hero) { if (seed % 2) { g.fillStyle = "#f4efe2"; g.strokeStyle = INK; g.lineWidth = 6; g.fillRect(cx - 120, cy - 150, 90, 26); g.strokeRect(cx - 120, cy - 150, 90, 26); } else { g.fillStyle = "#5a6a3a"; g.beginPath(); g.ellipse(cx, cy - 175, 120, 50, 0, Math.PI, 0); g.fill(); g.strokeStyle = INK; g.lineWidth = 8; g.stroke(); } return; }
  // medal "1854"
  g.fillStyle = "#c33a3a"; g.beginPath(); g.moveTo(cx + 120, cy + 40); g.lineTo(cx + 160, cy + 40); g.lineTo(cx + 150, cy + 110); g.lineTo(cx + 130, cy + 110); g.closePath(); g.fill(); g.strokeStyle = INK; g.lineWidth = 6; g.stroke();
  g.fillStyle = "#e9b93c"; g.beginPath(); g.arc(cx + 140, cy + 140, 44, 0, 7); g.fill(); g.stroke();
  g.fillStyle = INK; g.font = "bold 30px Georgia"; g.textAlign = "center"; g.fillText("1854", cx + 140, cy + 151);
});

// acid guard droplet with a spear (stomach)
export const acidGuard = (seed: number) => cardSprite(400, 600, 1.4, (g, t, p) => {
  const melt = p?.melt || 0; // 0..1 dissolving in foam
  const cx = 200, cy = 340;
  g.save();
  g.globalAlpha = 1 - melt * 0.9;
  const pts: V[] = [[cx, cy - 210 + melt * 80], [cx + 120, cy + 30], [cx + 110, cy + 160 - melt * 20], [cx, cy + 200 - melt * 30], [cx - 110, cy + 160 - melt * 20], [cx - 120, cy + 30]];
  blobFill(g, smoothClosed(pts, 8), "#c7dd5a", { outline: 12, shade: "rgba(90,110,20,0.3)", seed });
  limb(g, [[cx + 140, cy + 200], [cx + 160, cy - 200]], 12, { color: "#6a4a30", rim: null });
  g.fillStyle = "#dfe5ec"; g.beginPath(); g.moveTo(cx + 160, cy - 260); g.lineTo(cx + 182, cy - 200); g.lineTo(cx + 140, cy - 200); g.closePath(); g.fill(); g.strokeStyle = INK; g.lineWidth = 6; g.stroke();
  drawHead(g, cx, cy + 40, 80, seed, { eyes: melt > 0.3 ? "ring" : "half", brows: melt > 0.3 ? "worried" : "angry", mouth: melt > 0.3 ? "o" : "frown" }, { fill: "rgba(0,0,0,0)", shade: "rgba(0,0,0,0)", tilt: 0 });
  g.restore();
  if (melt > 0) { g.fillStyle = "rgba(255,255,255,0.9)"; for (let i = 0; i < 18; i++) { g.beginPath(); g.arc(cx - 140 + (i * 53) % 280, cy + 140 - ((i * 37) % 120) * melt, 10 + (i % 4) * 6, 0, 7); g.fill(); } }
});

export const buildMicro = (W: number, H: number, mode: "eyepiece" | "stomach" | "blood" | "filter"): MicroWorld => {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(55, W / H, 0.05, 400);
  const uT = { value: 0 };
  const R = rng(mode.length * 13);
  const vibrios: THREE.Group[] = [];
  const cards: MicroWorld["cards"] = [];
  const pal = {
    eyepiece: { bg: "#7fd2d0", fog: "#9ee0dc", amb: ["#e0fff8", "#4aa0a0"] },
    stomach: { bg: "#4a1424", fog: "#6a2030", amb: ["#ffe0e0", "#8a3040"] },
    blood: { bg: "#3a0812", fog: "#5a1420", amb: ["#ffd0d0", "#5a1020"] },
    filter: { bg: "#a8d4ea", fog: "#cfe8f4", amb: ["#fff4e8", "#9a8a70"] },
  }[mode];
  scene.background = new THREE.Color(pal.bg);
  scene.fog = new THREE.Fog(new THREE.Color(pal.fog), mode === "eyepiece" ? 6 : 4, mode === "eyepiece" ? 40 : 34);
  let overlay: THREE.Scene | undefined, overlayCamera: THREE.Camera | undefined;
  scene.add(new THREE.HemisphereLight(pal.amb[0], pal.amb[1], 1.8));
  const key = new THREE.DirectionalLight("#ffffff", 1.4); key.position.set(3, 6, 4); scene.add(key);

  if (mode === "eyepiece") {
    // round eyepiece vignette is done in 2D overlay; here a turquoise volume with floating specks + vibrios
    for (let i = 0; i < 14; i++) {
      const v = vibrio(i < 4 ? 1.5 : 0.7 + R() * 0.6);
      if (i < 4) v.position.set(-1.6 + i * 1.1, -1.4 + (i % 2) * 2.2, -4 - i * 0.4); else v.position.set((R() - 0.5) * 8, (R() - 0.5) * 12, -6 - R() * 22);
      v.rotation.set(R() * 6, R() * 6, R() * 6);
      v.userData.ph = R() * 6; v.userData.sp = 0.4 + R() * 0.6;
      scene.add(v); vibrios.push(v);
    }
    for (let i = 0; i < 40; i++) { const s = new THREE.Mesh(new THREE.SphereGeometry(0.05 + R() * 0.12, 8, 6), L("#c8f0ea")); s.position.set((R() - 0.5) * 14, (R() - 0.5) * 20, -R() * 30); s.userData.nd = NDMaterial({ noEdge: true }); scene.add(s); }
    // mucus flakes: translucent irregular sheets at three depths
    const flakeTex = (seed: number) => canvasTex(256, 256, (g) => { const Rr = rng(seed); g.clearRect(0, 0, 256, 256); const pts: V[] = []; for (let k = 0; k < 9; k++) { const a = k / 9 * 6.283; const r = 70 + Rr() * 50; pts.push([128 + Math.cos(a) * r, 128 + Math.sin(a) * r]); } blobFill(g, smoothClosed(pts, 5), "rgba(214,246,236,0.32)", { outline: 3, shade: "rgba(60,140,130,0.25)", seed }); g.fillStyle = "rgba(120,190,180,0.5)"; for (let k = 0; k < 6; k++) { g.beginPath(); g.arc(80 + Rr() * 100, 80 + Rr() * 100, 6 + Rr() * 10, 0, 7); g.fill(); } });
    const flakes: THREE.Mesh[] = []; scene.userData.flakes = flakes;
    for (let i = 0; i < 16; i++) { const z = [-2.5, -9, -20][i % 3]; const fl = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: flakeTex(40 + i), transparent: true, depthWrite: false })); fl.scale.setScalar([1.6, 3.2, 6][i % 3] * (0.7 + R() * 0.6)); fl.position.set((R() - 0.5) * [3, 8, 16][i % 3], (R() - 0.5) * [5, 12, 24][i % 3], z); fl.rotation.z = R() * 6; fl.userData.ndHide = true; fl.userData.base = fl.position.clone(); fl.userData.r0 = fl.rotation.z; scene.add(fl); flakes.push(fl); }
    // the edge of the glass slide crossing the view
    const slide = new THREE.Mesh(new THREE.PlaneGeometry(30, 0.5), new THREE.MeshBasicMaterial({ color: "#e8fffa", transparent: true, opacity: 0.45, depthWrite: false })); slide.position.set(0, -3.2, -7); slide.rotation.z = 0.35; slide.userData.ndHide = true; scene.add(slide);
    const bgGlow = glowSprite("rgba(230,255,250,0.55)", 30); bgGlow.position.set(0, 0, -34); scene.add(bgGlow);
    // brass eyepiece rim in screen space
    overlay = new THREE.Scene(); overlayCamera = new THREE.OrthographicCamera(0, W, H, 0, -10, 10);
    const rim = canvasTex(1080, 1920, (g, w, h) => { g.fillStyle = "#140e18"; g.fillRect(0, 0, w, h); const cx = w / 2, cy = h * 0.47, r = w * 0.46;
      g.globalCompositeOperation = "destination-out"; const gr = g.createRadialGradient(cx, cy, r * 0.82, cx, cy, r); gr.addColorStop(0, "rgba(0,0,0,1)"); gr.addColorStop(1, "rgba(0,0,0,0.55)"); g.fillStyle = gr; g.beginPath(); g.arc(cx, cy, r, 0, 7); g.fill(); g.globalCompositeOperation = "source-over";
      g.lineWidth = 46; g.strokeStyle = "#b8893a"; g.beginPath(); g.arc(cx, cy, r + 22, 0, 7); g.stroke(); g.lineWidth = 10; g.strokeStyle = "#f0cf7a"; g.beginPath(); g.arc(cx, cy, r + 30, 3.6, 5.2); g.stroke(); g.lineWidth = 8; g.strokeStyle = "#3b2a16"; g.beginPath(); g.arc(cx, cy, r + 2, 0, 7); g.stroke(); g.beginPath(); g.arc(cx, cy, r + 46, 0, 7); g.stroke(); });
    const rm = new THREE.Mesh(new THREE.PlaneGeometry(W, H), new THREE.MeshBasicMaterial({ map: rim, transparent: true, depthTest: false })); rm.position.set(W / 2, H / 2, 0); overlay.add(rm);
  }
  if (mode === "stomach") {
    const t = tunnel(5, 60, `vec3 surf(vec3 wp, vec3 wn, vec2 uv){ float a = atan(wp.y,wp.x); float n=fbm(vec2(a*2.0, wp.z*0.3)); vec3 c=mix(hexc(214.,104.,120.),hexc(240.,150.,152.),n); float fold = sin(a*9.0 + sin(wp.z*0.4)*1.5); c = mix(c*0.72, c*1.08, smoothstep(-0.2, 0.7, fold)); float rim = smoothstep(0.85, 0.98, fold); c = mix(c, hexc(250.,196.,196.), rim*0.7); float dots = smoothstep(0.7,0.75,vnoise(vec2(a*14.0, wp.z*3.0))); c = mix(c, c*0.82, dots*0.5); return c; }`, uT);
    t.position.z = -20; scene.add(t);
    // acid pool
    const pool = new THREE.Mesh(new THREE.PlaneGeometry(10, 60), proceduralLambert(`uniform float uT0; vec3 surf(vec3 wp, vec3 wn, vec2 uv){ vec3 c=hexc(196.,214.,84.); c=mix(c, hexc(230.,240.,140.), smoothstep(0.6,0.8,vnoise(wp.xz*1.5+uT*0.5))*0.6); return c; }`.replace("uniform float uT0;", ""), { uT }, {}, 0.4));
    pool.rotation.x = -Math.PI / 2; pool.position.set(0, -3.2, -20); scene.add(pool);
    const ripTex = canvasTex(256, 64, (g) => { g.clearRect(0, 0, 256, 64); g.strokeStyle = "rgba(250,255,200,0.9)"; g.lineWidth = 6; g.lineCap = "round"; g.beginPath(); g.moveTo(20, 40); g.quadraticCurveTo(128, 10, 236, 40); g.stroke(); });
    for (let i = 0; i < 14; i++) { const rp = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 0.35), new THREE.MeshBasicMaterial({ map: ripTex, transparent: true, depthWrite: false })); rp.rotation.x = -Math.PI / 2; rp.position.set((R() - 0.5) * 8, -3.15, -2 - R() * 20); rp.userData.ndHide = true; rp.userData.rip = R() * 6; scene.add(rp); vibrios.push(rp as any); }
    const bubT = canvasTex(64, 64, (g) => { g.clearRect(0, 0, 64, 64); g.fillStyle = "rgba(255,255,255,0.85)"; g.strokeStyle = "#3b2a16"; g.lineWidth = 4; g.beginPath(); g.arc(32, 32, 26, 0, 7); g.fill(); g.stroke(); g.fillStyle = "#ffffff"; g.beginPath(); g.arc(24, 22, 7, 0, 7); g.fill(); });
    for (let i = 0; i < 60; i++) { const b = new THREE.Sprite(new THREE.SpriteMaterial({ map: bubT, depthWrite: false })); const big = i < 20; b.scale.setScalar(big ? 0.18 + R() * 0.2 : 0.08 + R() * 0.1); b.position.set(big ? (R() - 0.5) * 2.2 : (R() - 0.5) * 8, 0, -2 - R() * (big ? 6 : 18)); b.userData.ndHide = true; b.userData.bub = R(); b.userData.fall = big; scene.add(b); vibrios.push(b as any); }
    for (let i = 0; i < 5; i++) { const gd = acidGuard(100 + i); gd.mesh.position.set(-3 + i * 1.5, -2.4, -3 - (i % 2) * 1.5); scene.add(gd.mesh); cards.push(gd); }
  }
  if (mode === "blood") {
    const t = tunnel(4, 80, `vec3 surf(vec3 wp, vec3 wn, vec2 uv){ float a = atan(wp.y,wp.x); vec2 p = vec2(a*3.0, wp.z*0.6); vec2 i = floor(p); vec2 f = fract(p) - 0.5; float d = length(f + (vec2(h21(i), h21(i+7.0)) - 0.5)*0.5); vec3 c = mix(hexc(196.,64.,78.), hexc(232.,108.,112.), h21(i)); c = mix(c, hexc(150.,30.,50.), smoothstep(0.36, 0.5, d)); c *= 0.85 + 0.25*smoothstep(-1.0, 1.0, sin(a)); float vein = smoothstep(0.03, 0.0, abs(sin(a*2.0 + wp.z*0.25) - 0.6)); c = mix(c, hexc(120.,30.,90.), vein*0.7); return c; }`, uT);
    t.position.z = -30; scene.add(t);
    const disc = new THREE.TorusGeometry(0.35, 0.2, 12, 24);
    const rbcM = L("#d8343f", { emissive: new THREE.Color("#4a0a10") });
    const N = 120;
    const im = new THREE.InstancedMesh(disc, rbcM, N);
    const m4 = new THREE.Matrix4();
    const base: number[] = [];
    for (let i = 0; i < N; i++) { const a = R() * 6.28, r = R() * 3.2, z = -R() * 70; base.push(Math.cos(a) * r, Math.sin(a) * r, z, R() * 6, R() * 6); m4.compose(new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(R() * 6, R() * 6, 0)), new THREE.Vector3(1, 1, 1)); im.setMatrixAt(i, m4); }
    im.userData.base = base; im.userData.nd = NDMaterial(); scene.add(im);
    scene.userData.rbc = im;
    for (let i = 0; i < 3; i++) { const c = veteranCell(200 + i, i === 1); c.mesh.position.set(-1.6 + i * 1.6, -0.6 + (i % 2) * 0.5, -4 - i * 1.2 + (i === 1 ? 0.8 : 0)); scene.add(c.mesh); cards.push(c); }
    for (let i = 0; i < 6; i++) { const v = vibrio(0.45); v.position.set(-2 + i * 0.8, 0.4 + (i % 2) * 0.6, -5 - i); v.userData.ph = i; v.userData.sp = 0.6; scene.add(v); vibrios.push(v); }
  }
  if (mode === "filter") {
    // cut-away of a slow sand filter basin: brick walls, water on top, fine sand, coarse sand, gravel, outlet pipe -> tap -> glass
    scene.background = new THREE.Color("#a8d4ea");
    const grp = new THREE.Group();
    const brickM = proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){ vec2 p = abs(wn.z)>0.5 ? wp.xy : wp.zy; float row=floor(p.y/0.22); float o=mod(row,2.0)*0.24; vec2 f=fract(vec2((p.x+o)/0.48, p.y/0.22)); float d=min(min(f.x,1.0-f.x)*0.48,min(f.y,1.0-f.y)*0.22); vec3 c=mix(hexc(168.,84.,60.),hexc(190.,100.,72.),h21(vec2(row,floor((p.x+o)/0.48)))); return mix(c, hexc(220.,206.,186.), 1.0-smoothstep(0.0,0.018,d)); }`);
    grp.add(box(0.5, 6.2, 3.4, brickM, -3.25, 0, 0), box(0.5, 6.2, 3.4, brickM, 3.25, 0, 0), box(7.0, 0.5, 3.4, brickM, 0, -3.35, 0));
    const layer = (y: number, h: number, a2: string, b2: string, grain: number) => {
      const m = proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){ vec2 p=wp.xy*${grain.toFixed(1)}; vec2 i=floor(p); vec2 f=fract(p)-0.5; float d=length(f+vec2(h21(i)-0.5,h21(i+3.1)-0.5)*0.4); vec3 c=mix(hexc(${a2}),hexc(${b2}),h21(i)); c=mix(c, c*0.72, smoothstep(0.32,0.5,d)); return c; }`);
      const bx = new THREE.Mesh(new THREE.BoxGeometry(6.0, h, 3.0), m); bx.position.y = y; grp.add(bx);
    };
    layer(-2.6, 1.0, "120.,118.,126.", "96.,94.,104.", 2.5);
    layer(-1.6, 1.0, "196.,160.,104.", "176.,140.,88.", 6);
    layer(-0.3, 1.6, "236.,214.,160.", "222.,198.,144.", 14);
    // water: front face light blue, slightly transparent, with ripples on top
    const water = new THREE.Mesh(new THREE.BoxGeometry(6.0, 2.2, 3.0), new THREE.MeshLambertMaterial({ color: "#6fb0dc", transparent: true, opacity: 0.82 }));
    water.position.y = 1.6; water.userData.nd = NDMaterial({ noEdge: true }); grp.add(water);
    const surfTop = new THREE.Mesh(new THREE.PlaneGeometry(6.0, 3.0), new THREE.MeshLambertMaterial({ color: "#a8d8f4" })); surfTop.rotation.x = -Math.PI / 2; surfTop.position.y = 2.71; grp.add(surfTop);
    // outlet pipe and tap
    const pipeM = L("#4a5a6a");
    const pipe = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 4.0, 14), pipeM); pipe.rotation.z = Math.PI / 2; pipe.position.set(4.5, -2.9, 0.6); grp.add(pipe);
    const down = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 1.6, 14), pipeM); down.position.set(6.4, -3.6, 0.6); grp.add(down);
    const tap = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.08, 0.5, 12), L("#c9a24a")); tap.rotation.z = Math.PI / 2; tap.position.set(6.7, -4.35, 0.6); grp.add(tap);
    const glassM = new THREE.MeshLambertMaterial({ color: "#e8f6ff", transparent: true, opacity: 0.45, depthWrite: false });
    const glass = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.26, 0.8, 16, 1, true), glassM); glass.position.set(6.95, -5.6, 0.6); grp.add(glass);
    const clear = new THREE.Mesh(new THREE.CylinderGeometry(0.29, 0.25, 0.5, 16), new THREE.MeshLambertMaterial({ color: "#bfe6fa", transparent: true, opacity: 0.85 })); clear.position.set(6.95, -5.75, 0.6); grp.add(clear);
    const sp = glowSprite("rgba(255,255,255,0.9)", 0.9); sp.position.set(7.1, -5.3, 1.0); grp.add(sp);
    grp.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    grp.position.set(0, 0, -6); scene.add(grp);
    const earth = canvasTex(1024, 1536, (g, w, h) => {
      const sky = g.createLinearGradient(0, 0, 0, h * 0.3); sky.addColorStop(0, "#8ec2ea"); sky.addColorStop(1, "#cfe6f4"); g.fillStyle = sky; g.fillRect(0, 0, w, h * 0.3);
      g.lineWidth = 7; g.strokeStyle = "#3b2a16";
      for (let i = 0; i < 7; i++) { const x0 = i * w / 7 - 10, bw = w / 7 + 6, top = h * (0.12 + (i % 3) * 0.03); g.fillStyle = ["#e8d9bd", "#d9b48a", "#c9d2dc", "#e9d4a8"][i % 4]; g.fillRect(x0, top, bw, h * 0.3 - top); g.strokeRect(x0, top, bw, h * 0.3 - top); g.fillStyle = i % 2 ? "#a54a38" : "#3f7f86"; g.beginPath(); g.moveTo(x0 - 6, top); g.lineTo(x0 + bw / 2, top - 50); g.lineTo(x0 + bw + 6, top); g.closePath(); g.fill(); g.stroke(); g.fillStyle = "#3a3048"; for (let k = 0; k < 2; k++) for (let j = 0; j < 3; j++) g.fillRect(x0 + 18 + k * 60, top + 30 + j * 60, 26, 34); }
      g.fillStyle = "#b8aa98"; g.fillRect(0, h * 0.3, w, 26); g.fillStyle = "#9a8a78"; g.fillRect(0, h * 0.3 + 22, w, 4);
      const strata = [["#8a6a4a", 0.32], ["#7a5a3e", 0.45], ["#9a7a54", 0.58], ["#6a5040", 0.72], ["#5a4436", 0.86]] as [string, number][];
      for (const [c, y] of strata) { g.fillStyle = c; g.beginPath(); g.moveTo(0, h * y); for (let x = 0; x <= w; x += 64) g.lineTo(x, h * y + Math.sin(x * 0.01 + y * 9) * 14); g.lineTo(w, h); g.lineTo(0, h); g.closePath(); g.fill(); }
      for (let k = 0; k < 70; k++) { const x = (k * 97) % w, y = h * 0.36 + ((k * 53) % (h * 0.6)); g.fillStyle = k % 2 ? "#87787d" : "#a89a8e"; g.strokeStyle = "#3e2a36"; g.lineWidth = 4; g.beginPath(); g.ellipse(x, y, 10 + (k % 5) * 4, 7 + (k % 3) * 3, k * 0.7, 0, 7); g.fill(); g.stroke(); g.fillStyle = "rgba(255,250,240,0.5)"; g.beginPath(); g.ellipse(x - 4, y - 3, 5, 2.5, -0.4, 0, 7); g.fill(); }
      g.strokeStyle = "#6a4a2a"; g.lineWidth = 5; for (let k = 0; k < 9; k++) { const x0 = 40 + k * 115; g.beginPath(); g.moveTo(x0, h * 0.32); g.bezierCurveTo(x0 + 20, h * 0.36, x0 - 20, h * 0.4, x0 + 10, h * 0.45); g.stroke(); }
      g.fillStyle = "#4a5a6a"; g.fillRect(w * 0.55, h * 0.79, w * 0.45, 36); g.strokeRect(w * 0.55, h * 0.79, w * 0.45 + 10, 36);
    });
    const back = new THREE.Mesh(new THREE.PlaneGeometry(44, 66), new THREE.MeshBasicMaterial({ map: earth, fog: false })); back.position.set(2.5, -6.0, -7.8); back.userData.ndHide = true; scene.add(back);
    // vibrios caught on top of the fine sand, wriggling
    for (let i = 0; i < 10; i++) { const v = vibrio(0.3); v.position.set(-2.6 + i * 0.58, 0.62 + (i % 2) * 0.08, -4.4); v.userData.ph = i; v.userData.stuck = true; scene.add(v); vibrios.push(v); }
    // clear drops travelling down to the pipe & pouring stream
    for (let i = 0; i < 8; i++) { const d = new THREE.Mesh(new THREE.SphereGeometry(0.09, 10, 8), new THREE.MeshLambertMaterial({ color: "#b8e4fa" })); d.position.set(-2.4 + i * 0.7, -1, -4.45); d.userData.drop = i; scene.add(d); vibrios.push(d as any); }
    const stream = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 1.0, 8), new THREE.MeshLambertMaterial({ color: "#c8ecff", transparent: true, opacity: 0.85 })); stream.position.set(6.95, -4.85, -5.4); scene.add(stream);
  }
  if (mode !== "stomach") { const glow = glowSprite(mode === "blood" ? "rgba(255,140,140,0.3)" : "rgba(255,255,255,0.35)", 16); glow.position.set(0, 4, -20); scene.add(glow); }

  const update = (t: number, p?: any) => {
    uT.value = t;
    for (const v of vibrios) {
      if (v.userData.rip !== undefined) { const k = (t * 0.6 + v.userData.rip) % 1; v.scale.set(0.6 + k, 0.6 + k, 1); ((v as any).material as THREE.MeshBasicMaterial).opacity = 1 - k; continue; }
      if (v.userData.bub !== undefined) { const k = (t * (v.userData.fall ? 0.5 : 0.35) + v.userData.bub) % 1; v.position.y = v.userData.fall ? 4 - k * 7 : -3.1 + k * 3.5; continue; }
      if (v.userData.drop !== undefined) { const k = ((t * 0.7 + v.userData.drop * 0.13) % 1); v.position.y = 0.4 - k * 3.6; continue; }
      if (v.userData.stuck) { v.rotation.z = Math.sin(t * 6 + v.userData.ph) * 0.15; continue; }
      if (!v.userData.base) { v.userData.base = v.position.clone(); v.userData.rz = v.rotation.z; }
      const b = v.userData.base as THREE.Vector3, ph = v.userData.ph;
      v.position.set(b.x + Math.sin(t * 1.1 + ph) * 0.55 + t * 0.15 * Math.cos(ph), b.y + Math.cos(t * 0.8 + ph) * 0.4, b.z);
      v.rotation.z = v.userData.rz + Math.sin(t * 4 + ph) * 0.35;
      v.children[v.children.length - 1].rotation.y = Math.sin(t * 14 + ph) * 0.7;
    }
    const im = scene.userData.rbc as THREE.InstancedMesh | undefined;
    if (im) { const b = im.userData.base as number[]; const m4 = new THREE.Matrix4(); for (let i = 0; i < im.count; i++) { const z = ((b[i * 5 + 2] + t * 4) % 70) - 70 + 6; m4.compose(new THREE.Vector3(b[i * 5], b[i * 5 + 1], z), new THREE.Quaternion().setFromEuler(new THREE.Euler(b[i * 5 + 3] + t * 0.5, b[i * 5 + 4], 0)), new THREE.Vector3(1, 1, 1)); im.setMatrixAt(i, m4); } im.instanceMatrix.needsUpdate = true; }
    for (const c of cards) { c.mesh.quaternion.copy(camera.quaternion); c.draw(t, p); }
    const fls = scene.userData.flakes as THREE.Mesh[] | undefined; if (fls) fls.forEach((fl, i) => { const b = fl.userData.base as THREE.Vector3; fl.position.set(b.x + Math.sin(t * 0.5 + i) * 0.4 + t * 0.2, b.y + Math.cos(t * 0.4 + i * 2) * 0.3, b.z); fl.rotation.z = fl.userData.r0 + t * 0.15 * (i % 2 ? 1 : -1); });
  };
  return { scene, camera, vibrios, cards, update, overlay, overlayCamera };
};

export { canvasTex };
