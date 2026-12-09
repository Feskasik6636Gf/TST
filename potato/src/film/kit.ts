// Reusable set pieces for the Ricks-Clips style film (painted procedural materials + ink outlines via post).
import * as THREE from "three";
import { proceduralLambert } from "../engine/mat";
import { canvasTex, rng } from "../engine/tex";
import { NDMaterial } from "../engine/post";

export const L = (c: string, o: THREE.MeshLambertMaterialParameters = {}) => new THREE.MeshLambertMaterial({ color: c, ...o });
export const sh = <T extends THREE.Object3D>(o: T, cast = true) => { o.traverse((c: any) => { if (c.isMesh) { c.castShadow = cast; c.receiveShadow = true; } }); return o; };
export const box = (w: number, h: number, d: number, m: THREE.Material, x = 0, y = 0, z = 0) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); return b; };

// ---------- materials ----------
export const plankFloor = (a = "#a8703e", b = "#b98048", w = 0.32) => proceduralLambert(`
vec3 surf(vec3 wp, vec3 wn, vec2 uv){
  float row = floor(wp.x/${w.toFixed(3)});
  float off = h11(row*7.1)*3.0;
  float seg = floor((wp.z+off)/2.4);
  float fx = fract(wp.x/${w.toFixed(3)}), fz = fract((wp.z+off)/2.4);
  float hh = h21(vec2(row,seg));
  vec3 c = mix(hexc(${hexArgs(a)}), hexc(${hexArgs(b)}), hh);
  float grain = vnoise(vec2(wp.x*40.0, wp.z*2.0+hh*9.0));
  c *= 0.93 + 0.1*grain;
  float seam = 1.0 - smoothstep(0.0, 0.035, min(fx,1.0-fx)*${w.toFixed(3)}*10.0);
  float joint = 1.0 - smoothstep(0.0, 0.012, min(fz,1.0-fz)*2.4);
  c = mix(c, hexc(70.,40.,25.), max(seam*0.8, joint*0.6));
  return c;
}`);

export const wallPaper = (base: string, motif: string, wainscot: string, wainH = 1.1) => proceduralLambert(`
vec3 surf(vec3 wp, vec3 wn, vec2 uv){
  vec2 p = abs(wn.z)>0.5 ? wp.xy : wp.zy;
  if(p.y < ${wainH.toFixed(2)}){
    float pnl = fract(p.x/1.2); float py = fract(p.y/${wainH.toFixed(2)});
    vec3 c = hexc(${hexArgs(wainscot)});
    float fr = step(0.08,pnl)*step(pnl,0.92)*step(0.12,py)*step(py,0.85);
    c = mix(c*0.86, c, fr);
    float ln = 1.0 - smoothstep(0.0,0.012,abs(pnl-0.08))*1.0;
    c = mix(c, c*0.6, (1.0-smoothstep(0.0,0.01,min(abs(pnl-0.08),abs(pnl-0.92))))*step(0.12,py)*step(py,0.85));
    if(p.y > ${(wainH - 0.08).toFixed(2)}) c = c*1.12;
    return c;
  }
  vec3 c = hexc(${hexArgs(base)});
  vec2 q = vec2(fract(p.x/0.45)-0.5, fract(p.y/0.45 + floor(p.x/0.45)*0.5)-0.5);
  float d = length(q*vec2(1.0,0.7));
  float sprig = smoothstep(0.12,0.09,d) - smoothstep(0.07,0.05,d)*0.6;
  c = mix(c, hexc(${hexArgs(motif)}), sprig*0.55);
  float stripe = smoothstep(0.47,0.5,abs(fract(p.x/0.9)-0.5));
  c = mix(c, c*0.94, stripe);
  c *= 0.96 + 0.06*fbm(p*0.6);
  return c;
}`);

export const brick = (a = "#a5523a", b = "#b9644a", mortar = "#d8c8b4") => proceduralLambert(`
vec3 surf(vec3 wp, vec3 wn, vec2 uv){
  vec2 p = abs(wn.z)>0.5 ? wp.xy : (abs(wn.x)>0.5 ? wp.zy : wp.xz);
  float row = floor(p.y/0.16);
  float off = mod(row,2.0)*0.17;
  float col = floor((p.x+off)/0.34);
  float fy = fract(p.y/0.16), fx = fract((p.x+off)/0.34);
  float d = min(min(fy,1.0-fy)*0.16, min(fx,1.0-fx)*0.34);
  float hh = h21(vec2(row,col));
  vec3 c = mix(hexc(${hexArgs(a)}), hexc(${hexArgs(b)}), hh);
  c = mix(c, c*0.8, step(0.85,hh));
  c = mix(c, hexc(${hexArgs(mortar)}), 1.0-smoothstep(0.0,0.012,d));
  c *= 0.95 + 0.08*fbm(p*2.0);
  return c;
}`);

export const roofTiles = (a = "#7e3a34", b = "#93463c") => proceduralLambert(`
vec3 surf(vec3 wp, vec3 wn, vec2 uv){
  vec2 p = vec2(wp.x + wp.z*0.3, wp.y*1.6 + wp.z*1.2);
  float row = floor(p.y/0.28);
  float off = mod(row,2.0)*0.15;
  float fx = fract((p.x+off)/0.3), fy = fract(p.y/0.28);
  float hh = h21(vec2(row, floor((p.x+off)/0.3)));
  vec3 c = mix(hexc(${hexArgs(a)}), hexc(${hexArgs(b)}), hh);
  c *= 0.82 + 0.25*fy;
  c = mix(c, c*0.6, 1.0-smoothstep(0.0,0.06,min(fx,1.0-fx)));
  return c;
}`);

export function hexArgs(h: string) { const c = new THREE.Color(h); return `${Math.round(c.r * 255)}.,${Math.round(c.g * 255)}.,${Math.round(c.b * 255)}.`; }

// ---------- props ----------
export const flask = (liquid: string, kind: "round" | "cone" | "tube" | "bottle", s = 1) => {
  const grp = new THREE.Group();
  const glass = new THREE.MeshLambertMaterial({ color: "#dcecf2", transparent: true, opacity: 0.55, depthWrite: false });
  const liq = L(liquid, { emissive: new THREE.Color(liquid).multiplyScalar(0.25) });
  if (kind === "round") {
    grp.add(new THREE.Mesh(new THREE.SphereGeometry(0.11 * s, 16, 12), glass));
    const l = new THREE.Mesh(new THREE.SphereGeometry(0.1 * s, 16, 12, 0, Math.PI * 2, Math.PI * 0.45, Math.PI * 0.55), liq); grp.add(l);
    const n = new THREE.Mesh(new THREE.CylinderGeometry(0.03 * s, 0.03 * s, 0.16 * s, 10), glass); n.position.y = 0.16 * s; grp.add(n);
    grp.children.forEach((c) => (c.position.y += 0.11 * s));
  } else if (kind === "cone") {
    const c = new THREE.Mesh(new THREE.CylinderGeometry(0.03 * s, 0.11 * s, 0.22 * s, 14), glass); c.position.y = 0.11 * s; grp.add(c);
    const l = new THREE.Mesh(new THREE.CylinderGeometry(0.06 * s, 0.1 * s, 0.1 * s, 14), liq); l.position.y = 0.05 * s; grp.add(l);
    const n = new THREE.Mesh(new THREE.CylinderGeometry(0.03 * s, 0.03 * s, 0.08 * s, 10), glass); n.position.y = 0.26 * s; grp.add(n);
  } else if (kind === "tube") {
    const c = new THREE.Mesh(new THREE.CylinderGeometry(0.025 * s, 0.025 * s, 0.2 * s, 10), glass); c.position.y = 0.1 * s; grp.add(c);
    const l = new THREE.Mesh(new THREE.CylinderGeometry(0.022 * s, 0.022 * s, 0.11 * s, 10), liq); l.position.y = 0.06 * s; grp.add(l);
  } else {
    const c = new THREE.Mesh(new THREE.CylinderGeometry(0.07 * s, 0.07 * s, 0.24 * s, 14), L(liquid)); c.position.y = 0.12 * s; grp.add(c);
    const n = new THREE.Mesh(new THREE.CylinderGeometry(0.025 * s, 0.04 * s, 0.08 * s, 10), L(liquid)); n.position.y = 0.28 * s; grp.add(n);
    const lab = new THREE.Mesh(new THREE.CylinderGeometry(0.072 * s, 0.072 * s, 0.09 * s, 14), L("#efe6cf")); lab.position.y = 0.12 * s; grp.add(lab);
  }
  return sh(grp);
};

export const books = (n: number, seed: number) => {
  const R = rng(seed);
  const grp = new THREE.Group();
  let x = 0;
  const cols = ["#7a2b32", "#2e4a6a", "#5b6e3e", "#8a6a2a", "#4a3050", "#a8553a"];
  for (let i = 0; i < n; i++) {
    const w = 0.05 + R() * 0.05, h = 0.22 + R() * 0.1, d = 0.18;
    const b = box(w, h, d, L(cols[Math.floor(R() * cols.length)]), x + w / 2, h / 2, 0);
    if (R() < 0.12) { b.rotation.z = 0.25; b.position.y += 0.01; }
    grp.add(b);
    const band = box(w + 0.002, 0.015, d + 0.002, L("#e0c070"), x + w / 2, h * 0.8, 0); grp.add(band);
    x += w + 0.004;
  }
  return sh(grp);
};

export const shelf = (w: number, levels: number, seed: number) => {
  const R = rng(seed);
  const grp = new THREE.Group();
  const wood = L("#6e4628");
  for (let i = 0; i < levels; i++) {
    const y = 0.4 + i * 0.45;
    grp.add(box(w, 0.04, 0.3, wood, 0, y, 0));
    let x = -w / 2 + 0.05;
    while (x < w / 2 - 0.25) {
      if (R() < 0.55) { const b = books(4 + Math.floor(R() * 5), Math.floor(R() * 1000)); b.position.set(x, y + 0.02, 0); grp.add(b); x += 0.35; }
      else { const f = flask(["#2f9ca2", "#d9a441", "#a84a4a", "#7ab158", "#e6e0c8"][Math.floor(R() * 5)], (["round", "cone", "bottle"] as const)[Math.floor(R() * 3)], 0.9 + R() * 0.4); f.position.set(x + 0.1, y + 0.02, 0); grp.add(f); x += 0.22; }
    }
  }
  grp.add(box(0.05, levels * 0.45 + 0.4, 0.3, wood, -w / 2, (levels * 0.45 + 0.4) / 2, 0));
  grp.add(box(0.05, levels * 0.45 + 0.4, 0.3, wood, w / 2, (levels * 0.45 + 0.4) / 2, 0));
  return sh(grp);
};

export const table = (w: number, d: number, h = 0.82, c = "#8a5a32") => {
  const grp = new THREE.Group();
  const m = L(c);
  grp.add(box(w, 0.06, d, m, 0, h, 0));
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) grp.add(box(0.07, h, 0.07, L("#6a4224"), sx * (w / 2 - 0.08), h / 2, sz * (d / 2 - 0.08)));
  return sh(grp);
};

// chalkboard with chalk drawing callback
export const chalkboard = (w: number, h: number, draw: (g: CanvasRenderingContext2D, W: number, H: number) => void) => {
  const tex = canvasTex(1024, Math.round((1024 * h) / w), (g, W, H) => {
    g.fillStyle = "#2f4a3e"; g.fillRect(0, 0, W, H);
    const R = rng(3);
    for (let i = 0; i < 60; i++) { g.fillStyle = `rgba(255,255,255,${0.02 + R() * 0.03})`; g.beginPath(); g.ellipse(R() * W, R() * H, 40 + R() * 90, 10 + R() * 30, R() * 3, 0, 7); g.fill(); }
    draw(g, W, H);
  });
  const grp = new THREE.Group();
  const board = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshLambertMaterial({ map: tex }));
  grp.add(board);
  const fr = L("#6e4628");
  grp.add(box(w + 0.12, 0.06, 0.06, fr, 0, h / 2 + 0.03, 0), box(w + 0.12, 0.06, 0.12, fr, 0, -h / 2 - 0.03, 0.03), box(0.06, h, 0.06, fr, -w / 2 - 0.03, 0, 0), box(0.06, h, 0.06, fr, w / 2 + 0.03, 0, 0));
  grp.userData.tex = tex;
  return sh(grp, false);
};

// window with a sky + soft light shafts
export const windowWithShafts = (w: number, h: number, sky = "#d8eefa", shaftLen = 5, shaftDir = new THREE.Vector3(0.3, -0.55, 1)) => {
  const grp = new THREE.Group();
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: sky }));
  glow.userData.nd = NDMaterial({ noEdge: true });
  grp.add(glow);
  const fr = L("#efe6d6");
  for (const x of [-w / 2, 0, w / 2]) grp.add(box(0.06, h, 0.08, fr, x, 0, 0.02));
  for (const y of [-h / 2, -h / 6, h / 6, h / 2]) grp.add(box(w, 0.06, 0.08, fr, 0, y, 0.02));
  grp.add(box(w + 0.3, 0.08, 0.3, fr, 0, -h / 2 - 0.05, 0.12));
  // shafts: additive translucent prisms
  const tex = canvasTex(64, 256, (g, W, H) => { const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, "rgba(255,240,200,0.55)"); gr.addColorStop(1, "rgba(255,240,200,0)"); g.fillStyle = gr; g.fillRect(0, 0, W, H); });
  const dir = shaftDir.clone().normalize();
  for (let i = 0; i < 4; i++) {
    const pl = new THREE.Mesh(new THREE.PlaneGeometry(w * 0.22, shaftLen), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.5, side: THREE.DoubleSide }));
    pl.geometry.translate(0, -shaftLen / 2, 0);
    pl.position.set(-w * 0.33 + i * w * 0.22, h * 0.3 - i * 0.05, 0.05);
    pl.lookAt(pl.position.clone().add(new THREE.Vector3(0, 0, 1)));
    pl.quaternion.multiply(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), new THREE.Vector3(dir.x, dir.y, 0).normalize()));
    pl.rotateX(-Math.atan2(dir.z, -dir.y) * 0.7);
    pl.userData.ndHide = true;
    grp.add(pl);
  }
  return grp;
};

// floating dust motes lit in shafts
export const dust = (n: number, box3: THREE.Box3, seed: number) => {
  const R = rng(seed);
  const pos = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { pos[i * 3] = box3.min.x + R() * (box3.max.x - box3.min.x); pos[i * 3 + 1] = box3.min.y + R() * (box3.max.y - box3.min.y); pos[i * 3 + 2] = box3.min.z + R() * (box3.max.z - box3.min.z); }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  const tex = canvasTex(32, 32, (gg) => { const gr = gg.createRadialGradient(16, 16, 0, 16, 16, 16); gr.addColorStop(0, "rgba(255,250,230,1)"); gr.addColorStop(1, "rgba(255,250,230,0)"); gg.fillStyle = gr; gg.fillRect(0, 0, 32, 32); });
  const p = new THREE.Points(g, new THREE.PointsMaterial({ size: 0.035, map: tex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.8 }));
  p.userData.ndHide = true;
  p.userData.base = pos.slice();
  p.userData.animate = (t: number) => { const a = g.attributes.position as THREE.BufferAttribute; const b = p.userData.base; for (let i = 0; i < n; i++) { a.setXYZ(i, b[i * 3] + Math.sin(t * 0.3 + i) * 0.08, b[i * 3 + 1] + Math.sin(t * 0.2 + i * 1.7) * 0.06, b[i * 3 + 2] + Math.cos(t * 0.25 + i) * 0.08); } a.needsUpdate = true; };
  return p;
};

// hanging lamp with glow sprite
export const hangingLamp = (len = 1.2) => {
  const grp = new THREE.Group();
  grp.add(box(0.02, len, 0.02, L("#2b2a33"), 0, -len / 2, 0));
  const shade = new THREE.Mesh(new THREE.ConeGeometry(0.28, 0.22, 16, 1, true), L("#2f5a4a", { side: THREE.DoubleSide })); shade.position.y = -len; grp.add(shade);
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.07, 10, 8), new THREE.MeshBasicMaterial({ color: "#fff2c8" })); bulb.position.y = -len - 0.08; grp.add(bulb);
  const pl = new THREE.PointLight("#ffd9a0", 3, 6, 2); pl.position.y = -len - 0.15; grp.add(pl);
  return grp;
};

export const glowSprite = (color: string, size: number) => {
  const tex = canvasTex(64, 64, (g) => { const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, color); gr.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); });
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
  s.scale.setScalar(size);
  s.userData.ndHide = true;
  return s;
};

// comma-shaped vibrio (3D tube + flagellum), turquoise
export const vibrio = (s = 1, color = "#2f9ca2") => {
  const grp = new THREE.Group();
  const curve = new THREE.CatmullRomCurve3([new THREE.Vector3(-0.5, 0.1, 0), new THREE.Vector3(-0.15, 0.25, 0), new THREE.Vector3(0.25, 0.15, 0), new THREE.Vector3(0.5, -0.15, 0)]);
  const body = new THREE.Mesh(new THREE.TubeGeometry(curve, 24, 0.16, 12), L(color, { emissive: new THREE.Color(color).multiplyScalar(0.15) }));
  grp.add(body);
  for (const e of [0, 1]) { const cap = new THREE.Mesh(new THREE.SphereGeometry(0.16, 12, 10), body.material); cap.position.copy(curve.getPoint(e)); grp.add(cap); }
  const fl = new THREE.CatmullRomCurve3([new THREE.Vector3(0.5, -0.15, 0), new THREE.Vector3(0.8, -0.05, 0), new THREE.Vector3(1.0, -0.3, 0), new THREE.Vector3(1.3, -0.15, 0)]);
  grp.add(new THREE.Mesh(new THREE.TubeGeometry(fl, 20, 0.025, 6), L("#1f6f74")));
  grp.scale.setScalar(s);
  return grp;
};
