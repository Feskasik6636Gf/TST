import * as THREE from "three";
import { G, V, INK, drawHead, blobFill, limb, foot, smoothClosed, brushOutline, path, Face } from "../../engine/toon2d";
import { NDMaterial } from "../../engine/post";

export const PX_PER_M = 520;

export type Pose = { t: number; face: Face; sway: number; arm?: number };

// ---------- props ----------
const spear = (g: G, x0: number, y0: number, x1: number, y1: number, s = 1) => {
  limb(g, [[x0, y0], [x1, y1]], 13 * s, { color: "#3a2a22", rim: null, cap: "butt" });
  limb(g, [[x0, y0], [x1, y1]], 8 * s, { color: "#c9954e", rim: null, cap: "butt" });
  const dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L;
  // butt cap
  g.fillStyle = "#e0b54a"; g.strokeStyle = INK; g.lineWidth = 4 * s;
  g.beginPath(); g.arc(x0, y0, 9 * s, 0, 7); g.fill(); g.stroke();
  // leaf blade
  const bl = 120 * s, bw = 26 * s;
  const tip: V = [x1 + ux * bl, y1 + uy * bl];
  const mid: V = [x1 + ux * bl * 0.45, y1 + uy * bl * 0.45];
  g.fillStyle = "#dfe5ec";
  g.beginPath(); g.moveTo(x1, y1);
  g.quadraticCurveTo(mid[0] - uy * bw, mid[1] + ux * bw, tip[0], tip[1]);
  g.quadraticCurveTo(mid[0] + uy * bw, mid[1] - ux * bw, x1, y1);
  g.fill(); g.lineWidth = 5 * s; g.stroke();
  g.strokeStyle = "rgba(120,130,150,0.8)"; g.lineWidth = 3 * s;
  g.beginPath(); g.moveTo(x1, y1); g.lineTo(tip[0] - ux * 10, tip[1] - uy * 10); g.stroke();
  g.fillStyle = "rgba(255,255,255,0.9)"; g.beginPath(); g.ellipse(mid[0] - uy * 8, mid[1] + ux * 8, 10 * s, 4 * s, Math.atan2(uy, ux), 0, 7); g.fill();
  // collar + tassel
  g.fillStyle = "#d8a23a"; g.strokeStyle = INK; g.lineWidth = 4 * s;
  g.beginPath(); g.rect(x1 - ux * 22 - 10 * s, y1 - uy * 22 - 9 * s, 20 * s, 18 * s); g.fill(); g.stroke();
  g.fillStyle = "#d6383a";
  g.beginPath(); g.moveTo(x1 - ux * 22 - 8, y1 - uy * 22 + 8); g.lineTo(x1 - ux * 22 + 10, y1 - uy * 22 + 8); g.lineTo(x1 - ux * 22 + 14, y1 - uy * 22 + 70); g.lineTo(x1 - ux * 22 - 12, y1 - uy * 22 + 70); g.closePath(); g.fill(); g.stroke();
};

const shield = (g: G, cx: number, cy: number, r: number) => {
  g.save();
  g.strokeStyle = INK;
  g.fillStyle = "#d9a93a"; g.lineWidth = r * 0.05;
  g.beginPath(); g.ellipse(cx, cy, r, r * 1.04, 0, 0, 7); g.fill(); g.stroke();
  g.fillStyle = "#e9c25a"; g.beginPath(); g.ellipse(cx - r * 0.04, cy - r * 0.04, r * 0.93, r * 0.97, 0, 0, 7); g.fill();
  g.fillStyle = "#1f9aa2"; g.lineWidth = r * 0.03;
  g.beginPath(); g.ellipse(cx, cy, r * 0.86, r * 0.9, 0, 0, 7); g.fill(); g.stroke();
  for (let i = 0; i < 18; i++) { const a = (i / 18) * Math.PI * 2; g.fillStyle = "#f1d27a"; g.beginPath(); g.arc(cx + Math.cos(a) * r * 0.94, cy + Math.sin(a) * r * 0.98, r * 0.025, 0, 7); g.fill(); }
  g.fillStyle = "#d3dae3";
  g.beginPath(); g.ellipse(cx, cy, r * 0.66, r * 0.69, 0, 0, 7); g.fill(); g.stroke();
  g.strokeStyle = "rgba(255,255,255,0.75)"; g.lineWidth = r * 0.012;
  for (let i = 0; i < 28; i++) { const a = (i / 28) * Math.PI * 2; g.beginPath(); g.moveTo(cx + Math.cos(a) * r * 0.2, cy + Math.sin(a) * r * 0.2); g.lineTo(cx + Math.cos(a) * r * 0.62, cy + Math.sin(a) * r * 0.65); g.stroke(); }
  g.fillStyle = "rgba(255,255,255,0.5)"; g.beginPath(); g.ellipse(cx - r * 0.28, cy - r * 0.3, r * 0.22, r * 0.1, -0.7, 0, 7); g.fill();
  g.strokeStyle = INK; g.lineWidth = r * 0.03;
  const bg = g.createRadialGradient(cx - r * 0.06, cy - r * 0.08, r * 0.02, cx, cy, r * 0.2);
  bg.addColorStop(0, "#ffffff"); bg.addColorStop(1, "#9aa6b5");
  g.fillStyle = bg; g.beginPath(); g.arc(cx, cy, r * 0.19, 0, 7); g.fill(); g.stroke();
  g.restore();
};

const crown = (g: G, cx: number, top: number, w: number, gold: boolean, Rw = 172) => {
  const base = gold ? "#ecbc3c" : "#cfd6df", dark = gold ? "#b98a22" : "#9aa3b0";
  const spikes = gold ? 5 : 4;
  const band = Rw * 0.24, sw = Rw * 0.16, sp = Rw * 0.62;
  const by = top + sp;
  g.save(); g.lineJoin = "miter"; g.strokeStyle = INK; g.lineWidth = Rw * 0.045;
  for (let i = 0; i < spikes; i++) {
    const x = cx - w / 2 + sw * 0.7 + (i * (w - sw * 1.4)) / (spikes - 1);
    const hgt = sp * (i === Math.floor(spikes / 2) ? 1.0 : 0.85);
    g.fillStyle = base; g.beginPath(); g.moveTo(x - sw / 2, by + 2); g.lineTo(x, by - hgt); g.lineTo(x + sw / 2, by + 2); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = dark; g.lineWidth = Rw * 0.025; g.beginPath(); g.moveTo(x + sw * 0.15, by - hgt * 0.15); g.lineTo(x + sw * 0.05, by - hgt * 0.7); g.stroke();
    g.strokeStyle = INK; g.lineWidth = Rw * 0.045;
  }
  g.fillStyle = base; g.beginPath(); g.rect(cx - w / 2, by, w, band); g.fill(); g.stroke();
  g.fillStyle = dark; g.fillRect(cx - w / 2 + 4, by + band * 0.62, w - 8, band * 0.3);
  const gems = gold ? ["#d8413b", "#2a8fd0", "#d8413b"] : ["#2a8fd0", "#2a8fd0"];
  gems.forEach((c, i) => { const x = cx + (i - (gems.length - 1) / 2) * w * 0.28; g.fillStyle = c; g.beginPath(); g.ellipse(x, by + band * 0.42, Rw * 0.07, Rw * 0.06, 0, 0, 7); g.fill(); g.stroke(); });
  g.restore();
};

// ---------- bodies ----------
const bean = (cx: number, top: number, w: number, h: number, flare = 1.15): V[] =>
  smoothClosed([[cx - w * 0.36, top + h * 0.06], [cx, top - h * 0.02], [cx + w * 0.38, top + h * 0.07], [cx + w * 0.5 * flare, top + h * 0.6], [cx + w * 0.42, top + h * 0.97], [cx, top + h * 1.02], [cx - w * 0.44, top + h * 0.96], [cx - w * 0.5 * flare, top + h * 0.58]], 14);

// tilted egg, widest at ~60 % height, rounded bottom
const egg = (cx: number, top: number, w: number, h: number): V[] =>
  smoothClosed([[cx - w * 0.3, top + h * 0.04], [cx + w * 0.05, top - h * 0.02], [cx + w * 0.38, top + h * 0.1], [cx + w * 0.52, top + h * 0.58], [cx + w * 0.36, top + h * 0.93], [cx, top + h * 1.0], [cx - w * 0.38, top + h * 0.92], [cx - w * 0.5, top + h * 0.55]], 14);

const robeAndCape = (g: G, cx0: number, top: number, w: number, floor: number, front: string, cape: string, sway: number, faceDir: number) => {
  let cx = cx0 - faceDir * w * 0.25;
  // cape to the floor, hem flared 1.3x shoulders, darker, pale rim on the left edge
  const hem: V[] = [];
  const N = 7;
  for (let i = 0; i <= N; i++) { const x = cx + w * 0.68 - (i / N) * w * 1.36 + sway * 6; hem.push([x, floor + (i % 2 ? -16 : 6)]); }
  const capePts: V[] = smoothClosed([[cx - w * 0.4, top + 12], [cx + w * 0.4, top + 12], [cx + w * 0.62, top + (floor - top) * 0.6], ...hem, [cx - w * 0.64, top + (floor - top) * 0.6]], 10);
  blobFill(g, capePts, cape, { outline: 22, shade: "rgba(40,10,20,0.22)", seed: 21 });
  g.save(); path(g, capePts); g.clip(); g.strokeStyle = "rgba(255,225,215,0.4)"; g.lineWidth = 12; g.translate(10, 0); path(g, capePts); g.stroke(); g.restore();
  cx = cx0;
  // short oval tunic ending at ~55 % of the figure
  const tb = 743;
  const tun = smoothClosed([[cx - w * 0.26 + faceDir * 10, top + 6], [cx + w * 0.26 + faceDir * 10, top + 6], [cx + w * 0.42, top + (tb - top) * 0.6], [cx + w * 0.28, tb], [cx - w * 0.28, tb], [cx - w * 0.42, top + (tb - top) * 0.6]], 12);
  blobFill(g, tun, front, { outline: 22, shade: "rgba(70,15,15,0.22)", seed: 22 });
};

// ---------- characters ----------
export type CharSpec = { name: string; cw: number; ch: number; footY: number; anchorX?: number; draw: (g: G, p: Pose) => void };

const hand = (g: G, x: number, y: number, r = 17) => { g.fillStyle = INK; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); };

export const OLD_MAN: CharSpec = {
  name: "oldman", cw: 760, ch: 1280, footY: 1235, anchorX: 360,
  draw: (g, p) => {
    const cx = 360 + p.sway * 3;
    limb(g, [[cx - 28, 740], [cx - 50, 990], [cx - 34, 1225]], 24, { color: "#2a2320", rim: null });
    limb(g, [[cx + 28, 740], [cx + 48, 990], [cx + 40, 1225]], 24, { color: "#2a2320", rim: null });
    foot(g, cx - 34, 1228, 22, -1); foot(g, cx + 40, 1228, 22, 1);
    g.save(); g.translate(cx, 760); g.rotate(0.09); g.translate(-cx, -760);
    const body = egg(cx + 8, 430, 235, 340);
    blobFill(g, body, "#93683f", { outline: 22, shade: "rgba(50,25,10,0.3)", rim: "rgba(255,236,205,0.45)", seed: 31 });
    g.restore();
    limb(g, [[cx - 80, 500], [cx - 10, 580], [cx + 50, 545]], 22, { color: "#2a2320", rim: null });
    hand(g, cx + 52, 545);
    // cane in front of the body, hand on its top at the lower front
    limb(g, [[cx + 96, 700], [cx + 132, 1225]], 18, { color: "#3a2a22", rim: null });
    limb(g, [[cx + 96, 700], [cx + 132, 1222]], 11, { color: "#cfa266", rim: null });
    limb(g, [[cx + 100, 500], [cx + 132, 610], [cx + 98, 700]], 22, { color: "#2a2320", rim: null });
    hand(g, cx + 98, 702);
    drawHead(g, cx + 4, 268, 175, 41, { eyes: "half", brows: "smug", mouth: "o", turn: 0.45, look: [0.5, 0.2], ...p.face }, { beard: "wedge" });
  },
};

export const RED_KING: CharSpec = {
  name: "redking", cw: 1900, ch: 1280, footY: 1235, anchorX: 1220,
  draw: (g, p) => {
    const cx = 1220 + p.sway * 3;
    g.save(); g.translate(cx, 1235); g.rotate(0.14); g.translate(-cx, -1235);
    robeAndCape(g, cx, 430, 250, 1150, "#d64235", "#a8484a", p.sway, 1);
    limb(g, [[cx - 36, 735], [cx - 70, 980], [cx - 96, 1225]], 19, { color: "#2a2320", rim: null });
    limb(g, [[cx + 36, 735], [cx + 50, 960], [cx + 96, 1225]], 19, { color: "#2a2320", rim: null });
    foot(g, cx - 96, 1228, 19, -1); foot(g, cx + 96, 1228, 19, 1);
    // spear held at chest height, butt lower (old man's belly), rising ~3 deg toward the hands
    spear(g, cx - 830, 870, cx + 360, 640, 2.3);
    limb(g, [[cx - 90, 500], [cx - 40, 610], [cx + 60, 655]], 22, { color: "#2a2320", rim: null });
    hand(g, cx + 62, 655, 22);
    limb(g, [[cx + 90, 500], [cx + 170, 580], [cx + 250, 643]], 22, { color: "#2a2320", rim: null });
    hand(g, cx + 252, 643, 22);
    const head = 262;
    drawHead(g, cx + 10, head, 165, 52, { eyes: "half", brows: "angry", mouth: "frown", turn: 0.4, look: [0.6, 0], ...p.face }, {
      extraBeforeOutline: (gg) => { gg.fillStyle = INK; gg.beginPath(); gg.moveTo(cx + 48, head + 92); gg.lineTo(cx + 78, head + 92); gg.lineTo(cx + 60, head + 146); gg.closePath(); gg.fill(); },
    });
    crown(g, cx + 22, head - 262, 230, true, 165);
    g.restore();
  },
};

export const BLACKSMITH: CharSpec = {
  name: "smith", cw: 760, ch: 1280, footY: 1235, anchorX: 380,
  draw: (g, p) => {
    const cx = 380 + p.sway * 3;
    limb(g, [[cx - 40, 880], [cx - 60, 1050], [cx - 46, 1225]], 24, { color: "#2a2320", rim: null });
    limb(g, [[cx + 40, 880], [cx + 62, 1050], [cx + 48, 1225]], 24, { color: "#2a2320", rim: null });
    foot(g, cx - 46, 1228, 22, -1); foot(g, cx + 48, 1228, 22, 1);
    const body = bean(cx, 430, 270, 470, 1.1);
    blobFill(g, body, "#6e4a2c", { outline: 22, shade: "rgba(40,20,5,0.28)", seed: 61 });
    // apron (0.75 head width), dashed stitching, square pockets
    const ap = smoothClosed([[cx - 100, 480], [cx + 100, 480], [cx + 122, 700], [cx + 116, 880], [cx - 116, 880], [cx - 122, 700]], 10);
    blobFill(g, ap, "#b07a42", { outline: 18, shade: "rgba(60,30,10,0.25)", rim: "rgba(255,230,190,0.5)", seed: 62 });
    g.save(); g.strokeStyle = INK; g.lineWidth = 7; g.strokeRect(cx - 34, 690, 70, 62); g.restore();
    limb(g, [[cx - 120, 500], [cx - 175, 610], [cx - 120, 712]], 22, { color: "#2a2320", rim: null });
    limb(g, [[cx + 120, 500], [cx + 175, 610], [cx + 125, 712]], 22, { color: "#2a2320", rim: null });
    hand(g, cx - 118, 716); hand(g, cx + 123, 716);
    drawHead(g, cx, 262, 172, 63, { eyes: "open", brows: "up", mouth: "open", sweat: true, turn: 0.1, ...p.face }, { mustache: true });
  },
};

export const BLUE_KING: CharSpec = {
  name: "blueking", cw: 900, ch: 1280, footY: 1235, anchorX: 470,
  draw: (g, p) => {
    const cx = 470 + p.sway * 3;
    robeAndCape(g, cx, 430, 250, 1150, "#1d8794", "#237680", p.sway, -1);
    limb(g, [[cx - 36, 735], [cx - 52, 960], [cx - 96, 1225]], 19, { color: "#2a2320", rim: null });
    limb(g, [[cx + 36, 735], [cx + 70, 980], [cx + 96, 1225]], 19, { color: "#2a2320", rim: null });
    foot(g, cx - 96, 1228, 19, -1); foot(g, cx + 96, 1228, 19, 1);
    limb(g, [[cx + 90, 500], [cx + 140, 600], [cx + 100, 670]], 22, { color: "#2a2320", rim: null });
    hand(g, cx + 100, 672);
    const head = 262;
    drawHead(g, cx, head, 165, 74, { eyes: "half", brows: "angry", mouth: "frown", turn: -0.4, look: [-0.6, 0], ...p.face }, { beard: "wedge" });
    crown(g, cx - 10, head - 258, 220, false, 165);
    limb(g, [[cx - 80, 500], [cx - 150, 470], [cx - 170, 400]], 22, { color: "#2a2320", rim: null });
    shieldE(g, cx - 150, 330, 190);
  },
};

// steel-blue shield, teal rim, hexagonal boss, squashed to 0.8 width
const shieldE = (g: G, cx: number, cy: number, r: number) => {
  g.save(); g.translate(cx, cy); g.scale(0.8, 1); g.translate(-cx, -cy);
  g.strokeStyle = INK;
  g.fillStyle = "#2a9aa6"; g.lineWidth = r * 0.06;
  g.beginPath(); g.arc(cx, cy, r, 0, 7); g.fill(); g.stroke();
  g.fillStyle = "#e3b84a"; g.beginPath(); g.arc(cx, cy, r * 0.9, 0, 7); g.fill(); g.lineWidth = r * 0.03; g.stroke();
  g.fillStyle = "#7f9db0"; g.beginPath(); g.arc(cx, cy, r * 0.8, 0, 7); g.fill(); g.stroke();
  for (let i = 0; i < 16; i++) { const a = (i / 16) * Math.PI * 2; g.fillStyle = "#e9edf1"; g.beginPath(); g.arc(cx + Math.cos(a) * r * 0.85, cy + Math.sin(a) * r * 0.85, r * 0.025, 0, 7); g.fill(); }
  g.fillStyle = "rgba(255,255,255,0.4)"; g.beginPath(); g.ellipse(cx - r * 0.3, cy - r * 0.32, r * 0.25, r * 0.1, -0.7, 0, 7); g.fill();
  const hx: V[] = []; for (let i = 0; i < 6; i++) { const a = (i / 6) * Math.PI * 2 + 0.5; hx.push([cx + Math.cos(a) * r * 0.24, cy + Math.sin(a) * r * 0.24]); }
  g.fillStyle = "#cfd6de"; path(g, hx); g.fill(); g.lineWidth = r * 0.035; g.stroke();
  g.fillStyle = "#9aa6b5"; g.beginPath(); g.arc(cx, cy, r * 0.1, 0, 7); g.fill();
  g.restore();
};

// ---------- sprite ----------
export class CharSprite {
  spec: CharSpec;
  canvas: HTMLCanvasElement;
  g: G;
  tex: THREE.CanvasTexture;
  mesh: THREE.Mesh;
  heightM: number;
  constructor(spec: CharSpec, heightM = 2.4) {
    this.spec = spec;
    this.heightM = heightM;
    this.canvas = document.createElement("canvas");
    this.canvas.width = spec.cw;
    this.canvas.height = spec.ch;
    this.g = this.canvas.getContext("2d")!;
    this.tex = new THREE.CanvasTexture(this.canvas);
    this.tex.colorSpace = THREE.SRGBColorSpace;
    this.tex.anisotropy = 8;
    const s = heightM / spec.ch;
    const geo = new THREE.PlaneGeometry(spec.cw * s, spec.ch * s);
    // anchor: feet line at y=0
    geo.translate(-((spec.anchorX ?? spec.cw / 2) - spec.cw / 2) * s, -(spec.ch / 2 - spec.footY) * s, 0);
    const mat = new THREE.MeshBasicMaterial({ map: this.tex, transparent: true, alphaTest: 0.02, depthWrite: true, fog: true });
    this.mesh = new THREE.Mesh(geo, mat);
    this.mesh.userData.nd = NDMaterial({ alphaMap: this.tex, noEdge: true });
    this.mesh.renderOrder = 2;
  }
  draw(p: Pose) {
    const g = this.g;
    g.clearRect(0, 0, this.spec.cw, this.spec.ch);
    this.spec.draw(g, p);
    this.tex.needsUpdate = true;
  }
  // camera-facing billboard anchored at the feet
  face(camera: THREE.Camera) {
    this.mesh.quaternion.copy(camera.quaternion);
  }
}

export { brushOutline };
