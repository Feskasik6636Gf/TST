import * as THREE from "three";
import { canvasTex, rng, inkLine } from "../../engine/tex";
import { NDMaterial } from "../../engine/post";
import { DECK_Y, DECK_Z0 } from "./bridge";

const L = (c: string, o: THREE.MeshLambertMaterialParameters = {}) => new THREE.MeshLambertMaterial({ color: c, ...o });
const sh = <T extends THREE.Object3D>(o: T) => { o.traverse((c: any) => { if (c.isMesh) { c.castShadow = true; c.receiveShadow = true; } }); return o; };

const woodTex = (w: number, h: number, planks: number, base: string, seed: number) =>
  canvasTex(w, h, (g) => {
    const R = rng(seed);
    g.fillStyle = base; g.fillRect(0, 0, w, h);
    const ph = h / planks;
    for (let i = 0; i < planks; i++) {
      const y = i * ph;
      g.fillStyle = `rgba(${R() < 0.5 ? "255,220,170" : "60,30,10"},${0.06 + R() * 0.08})`;
      g.fillRect(0, y, w, ph);
      // grain
      g.strokeStyle = "rgba(70,38,16,0.35)"; g.lineWidth = 1.5;
      for (let k = 0; k < 5; k++) {
        const yy = y + ph * (0.2 + R() * 0.6);
        g.beginPath(); g.moveTo(0, yy);
        for (let x = 0; x <= w; x += 40) g.lineTo(x, yy + Math.sin(x * 0.02 + k) * 2 + (R() - 0.5) * 2);
        g.stroke();
      }
      // knot
      if (R() < 0.4) { g.strokeStyle = "rgba(70,38,16,0.5)"; g.beginPath(); g.ellipse(R() * w, y + ph / 2, 10, 4, 0, 0, 7); g.stroke(); }
      inkLine(g, [[0, y], [w, y]], 4, "#3a2416", seed + i, 1.2);
    }
    g.strokeStyle = "#3a2416"; g.lineWidth = 6; g.strokeRect(3, 3, w - 6, h - 6);
  });

export const makeSign = () => {
  const grp = new THREE.Group();
  const postM = new THREE.MeshLambertMaterial({ map: woodTex(64, 512, 1, "#8a5428", 3) });
  for (const x of [-1.22, 1.22]) {
    const p = new THREE.Mesh(new THREE.BoxGeometry(0.2, 3.6, 0.2), postM);
    p.position.set(x, 1.8, 0);
    grp.add(p);
  }
  const boardTex = woodTex(1024, 640, 5, "#8f5a2b", 11);
  const board = new THREE.Mesh(new THREE.BoxGeometry(2.7, 1.62, 0.12), [L("#7a4a22"), L("#7a4a22"), L("#7a4a22"), L("#7a4a22"), new THREE.MeshLambertMaterial({ map: boardTex }), L("#6a4020")]);
  board.position.set(0, 2.35, 0.12);
  grp.add(board);
  // header "YEARS AT WAR"
  const head = canvasTex(1024, 216, (g, w, h) => {
    g.fillStyle = "#ee4134"; g.fillRect(0, 0, w * 0.49, h);
    g.fillStyle = "#16a2aa"; g.fillRect(w * 0.49, 0, w * 0.51, h);
    g.fillStyle = "rgba(0,0,0,0.12)"; g.fillRect(0, h - 22, w, 22);
    g.font = "bold 132px Georgia, 'Times New Roman', serif";
    g.textBaseline = "middle"; g.textAlign = "center";
    g.lineWidth = 12; g.strokeStyle = "#4a2018"; g.fillStyle = "#f6ecd8";
    g.save(); g.translate(w / 2, h / 2 + 8); g.scale(Math.min(1, (w * 0.94) / g.measureText("YEARS AT WAR").width), 1); g.strokeText("YEARS AT WAR", 0, 0); g.fillText("YEARS AT WAR", 0, 0); g.restore();
    g.strokeStyle = "#2a2230"; g.lineWidth = 8; g.strokeRect(0, 0, w, h);
  });
  const header = new THREE.Mesh(new THREE.BoxGeometry(2.78, 0.6, 0.06), [L("#c33"), L("#c33"), L("#c33"), L("#c33"), new THREE.MeshLambertMaterial({ map: head, emissive: new THREE.Color(1, 1, 1), emissiveMap: head, emissiveIntensity: 0.3 }), L("#c33")]);
  header.position.set(0, 3.0, 0.2);
  grp.add(header);
  // counter: frame + three flip cards (textures swapped on number change)
  const frame = new THREE.Mesh(new THREE.BoxGeometry(1.38, 0.66, 0.08), L("#2b2420"));
  frame.position.set(0, 2.18, 0.21);
  grp.add(frame);
  const digitTex: Record<string, THREE.Texture> = {};
  const mk = (d: string, half: "full" | "top" | "bot" = "full") =>
    canvasTex(160, 220, (g, w, h) => {
      g.fillStyle = "#fbefdc"; g.fillRect(0, 0, w, h);
      g.fillStyle = "rgba(120,90,60,0.12)"; g.fillRect(0, h / 2, w, h / 2);
      g.font = "bold 190px Georgia, serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#2a2018";
      g.fillText(d, w / 2, h / 2 + 10);
      g.strokeStyle = "rgba(40,30,20,0.6)"; g.lineWidth = 4; g.beginPath(); g.moveTo(0, h / 2); g.lineTo(w, h / 2); g.stroke();
      g.strokeStyle = "#2a2230"; g.lineWidth = 8; g.strokeRect(0, 0, w, h);
      void half;
    });
  for (const d of "0123456789") digitTex[d] = mk(d);
  const cards: THREE.Mesh[] = [];
  for (let i = 0; i < 3; i++) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(0.36, 0.5), new THREE.MeshLambertMaterial({ map: digitTex["0"], emissive: new THREE.Color(1, 1, 1), emissiveMap: digitTex["0"], emissiveIntensity: 0.18 }));
    m.position.set((i - 1) * 0.42, 2.18, 0.255);
    grp.add(m);
    cards.push(m);
  }
  // flipping half-card (animated)
  const flap = new THREE.Mesh(new THREE.PlaneGeometry(0.36, 0.25), new THREE.MeshLambertMaterial({ map: digitTex["9"], side: THREE.DoubleSide }));
  flap.geometry.translate(0, 0.125, 0);
  flap.visible = false;
  grp.add(flap);
  // lamp on top
  const arm = new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.035, 6, 16, Math.PI), L("#2b2a33"));
  arm.position.set(0.2, 3.38, 0.12);
  void arm;
  const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.36, 6), L("#2b2a33"));
  stem.position.set(0.48, 3.25, 0.12);
  void stem;
  const lant = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.12, 0.2, 6), L("#2b2a33"));
  lant.position.set(-0.08, 3.28, 0.12);
  void lant;
  sh(grp);
  const splitTex = canvasTex(160, 220, (g, w, h) => { const top = (digitTex["0"].image as HTMLCanvasElement), bot = (digitTex["9"].image as HTMLCanvasElement); g.drawImage(top, 0, 0, w, h / 2, 0, 0, w, h / 2); g.drawImage(bot, 0, h / 2, w, h / 2, 0, h / 2, w, h / 2); g.save(); g.globalAlpha = 1; g.drawImage(top, 0, 0, w, h / 2, 0, h / 2 - h * 0.35, w, h * 0.35); g.restore(); g.fillStyle = "rgba(0,0,0,0.08)"; g.fillRect(0, h / 2 - h * 0.35, w, h * 0.35); g.fillStyle = "rgba(0,0,0,0.3)"; g.fillRect(0, h / 2 - 2, w, 4); });
  const setNumber = (n: string, split = false) => {
    for (let i = 0; i < 3; i++) { const mm = cards[i].material as THREE.MeshLambertMaterial; const tx = split && i === 2 ? splitTex : digitTex[n[i]]; mm.map = tx; mm.emissiveMap = tx; }
    flap.visible = false;

  };
  grp.userData.setNumber = setNumber;
  grp.userData.cards = cards;
  grp.userData.digitTex = digitTex;
  grp.userData.flap = flap;
  return grp;
};

export const makeHelmet = (flower: string, seed: number) => {
  const R = rng(seed);
  const grp = new THREE.Group();
  const tex = canvasTex(256, 128, (g, w, h) => {
    g.fillStyle = "#b9c2cc"; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 9; i++) { g.fillStyle = `rgba(${150 + R() * 40},${90 + R() * 30},50,0.55)`; g.beginPath(); g.ellipse(R() * w, h * (0.3 + R() * 0.6), 8 + R() * 10, 5 + R() * 6, 0, 0, 7); g.fill(); }
    g.fillStyle = "rgba(255,255,255,0.35)"; g.fillRect(0, 10, w, 14);
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(0.28, 20, 12, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshLambertMaterial({ map: tex }));
  dome.scale.y = 1.5;
  grp.add(dome);
  const rim = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.05, 24), L("#d6dde5"));
  rim.position.y = 0.01;
  grp.add(rim);
  const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.5, 5), L("#4f8f3a"));
  stem.scale.y = 1.4; stem.position.set(0.02, 0.62, 0);
  stem.rotation.z = -0.12;
  grp.add(stem);
  const leaf = new THREE.Mesh(new THREE.SphereGeometry(0.06, 8, 6), L("#5aa040"));
  leaf.scale.set(1.6, 0.5, 0.8);
  leaf.position.set(0.07, 0.6, 0);
  grp.add(leaf);
  for (let i = 0; i < 2; i++) {
    const f = new THREE.Mesh(new THREE.SphereGeometry(0.075, 10, 8), L(flower));
    f.scale.set(1, 0.8, 0.6);
    f.position.set(-0.03 + i * 0.13, 0.98 + i * 0.03, 0);
    grp.add(f);
    const c = new THREE.Mesh(new THREE.SphereGeometry(0.03, 8, 6), L("#f2c04a"));
    c.position.set(-0.03 + i * 0.13, 0.98 + i * 0.03, 0.05);
    grp.add(c);
  }
  return sh(grp);
};

export const makeLampPost = () => {
  const grp = new THREE.Group();
  const m = L("#2b2a33");
  const p = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 2.7, 6), m);
  p.position.y = 1.35;
  grp.add(p);
  const lant = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.09, 0.3, 6), new THREE.MeshLambertMaterial({ color: "#f6d27a", emissive: "#7a5a10" }));
  lant.position.set(0, 2.85, 0);
  grp.add(lant);
  const cap = new THREE.Mesh(new THREE.ConeGeometry(0.18, 0.16, 6), m);
  cap.position.set(0, 3.08, 0);
  grp.add(cap);
  return sh(grp);
};

export const makeArchLamp = () => {
  const grp = new THREE.Group();
  const m = L("#2b2a33");
  const p = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.08, 3.9, 8), m);
  p.position.y = 1.95; grp.add(p);
  const arm = new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.05, 8, 20, Math.PI / 2), m);
  arm.position.set(0.5, 3.9 - 0.5, 0); arm.rotation.z = Math.PI / 2; grp.add(arm);
  const hook = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.25, 5), m);
  hook.position.set(0.76, 3.78, 0); grp.add(hook);
  const lant = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.1, 0.32, 6), new THREE.MeshLambertMaterial({ color: "#f6d27a", emissive: "#7a5a10" }));
  lant.position.set(0.76, 3.52, 0); grp.add(lant);
  const cap = new THREE.Mesh(new THREE.ConeGeometry(0.2, 0.18, 6), m);
  cap.position.set(0.76, 3.76, 0); grp.add(cap);
  return sh(grp);
};

export const makeAnvil = () => {
  const grp = new THREE.Group();
  // stump
  const st = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.48, 0.8, 16), new THREE.MeshLambertMaterial({ map: woodTex(256, 128, 4, "#b07a3e", 41) }));
  st.position.y = 0.4;
  grp.add(st);
  const ring = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, 0.02, 16), L("#d9b27a"));
  ring.position.y = 0.81;
  grp.add(ring);
  // anvil profile extruded
  const s = new THREE.Shape();
  s.moveTo(-0.55, 0.62); s.lineTo(0.42, 0.62); s.quadraticCurveTo(0.6, 0.6, 0.78, 0.52); s.quadraticCurveTo(0.55, 0.47, 0.3, 0.46);
  s.lineTo(0.18, 0.4); s.lineTo(0.16, 0.18); s.lineTo(0.3, 0.06); s.lineTo(0.3, 0); s.lineTo(-0.36, 0); s.lineTo(-0.36, 0.06); s.lineTo(-0.22, 0.18); s.lineTo(-0.22, 0.4); s.lineTo(-0.55, 0.48); s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth: 0.3, bevelEnabled: true, bevelSize: 0.015, bevelThickness: 0.015, bevelSegments: 1 });
  g.translate(0, 0, -0.15);
  const a = new THREE.Mesh(g, L("#8e99ab"));
  a.position.y = 0.82;
  grp.add(a);
  const top = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.012, 0.28), L("#c9d1dc"));
  top.position.set(-0.07, 1.445, 0);
  grp.add(top);
  return sh(grp);
};

export const makeBarrel = () => {
  const grp = new THREE.Group();
  const prof: THREE.Vector2[] = [];
  for (let i = 0; i <= 12; i++) { const y = i / 12; prof.push(new THREE.Vector2(0.3 + Math.sin(y * Math.PI) * 0.06, y * 0.85)); }
  const bt = canvasTex(256, 128, (g, w, h) => {
    g.fillStyle = "#b8803f"; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 12; i++) { g.strokeStyle = "#5a3418"; g.lineWidth = 3; g.beginPath(); g.moveTo((i * w) / 12, 0); g.lineTo((i * w) / 12, h); g.stroke(); g.fillStyle = `rgba(255,230,180,${0.05 + (i % 3) * 0.04})`; g.fillRect((i * w) / 12, 0, w / 12, h); }
  }, { repeat: true });
  const b = new THREE.Mesh(new THREE.LatheGeometry(prof, 24), new THREE.MeshLambertMaterial({ map: bt }));
  grp.add(b);
  for (const y of [0.12, 0.42, 0.72]) {
    const r = new THREE.Mesh(new THREE.TorusGeometry(0.335 + Math.sin((y / 0.85) * Math.PI) * 0.055, 0.025, 6, 24), L("#7d8794"));
    r.rotation.x = Math.PI / 2;
    r.position.y = y;
    grp.add(r);
  }
  // two spears standing in the barrel
  for (let i = 0; i < 2; i++) {
    const sp = new THREE.Group();
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 2.0, 6), L("#c99a5a"));
    shaft.position.y = 1.0; shaft.userData.nd = NDMaterial({ noEdge: true });
    sp.add(shaft);
    const blade = new THREE.Mesh(new THREE.SphereGeometry(0.1, 10, 8), L("#d0d8de", { emissive: new THREE.Color("#3a4048") }));
    blade.scale.set(0.9, 3.0, 0.3); blade.position.y = 2.25;
    sp.add(blade);
    sp.position.set(-0.07 + i * 0.14, -0.2, 0);
    sp.rotation.z = (0.5 - i) * 0.21;
    grp.add(sp);
  }
  return sh(grp);
};

export const makeForgeTable = () => {
  const grp = new THREE.Group();
  const top = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.16, 0.9), new THREE.MeshLambertMaterial({ map: woodTex(512, 128, 3, "#9a6a36", 77) }));
  top.position.y = 1.0;
  grp.add(top);
  const body = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.9, 0.8), L("#7b5634"));
  body.position.y = 0.5;
  grp.add(body);
  // glowing coals / gold bars
  const coal = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.1, 0.5), new THREE.MeshLambertMaterial({ color: "#ffb347", emissive: "#ff7a1a", emissiveIntensity: 1.6 }));
  coal.position.set(0.2, 1.12, 0);
  grp.add(coal);
  const light = new THREE.PointLight("#ff9a3a", 6, 4, 2);
  light.position.set(0.2, 1.5, 0.3);
  grp.add(light);
  return sh(grp);
};

export const tallyDecal = (w: number, h: number) => {
  const tex = canvasTex(1024, 256, (g, W, H) => {
    g.clearRect(0, 0, W, H);
    const R = rng(5);
    g.strokeStyle = "rgba(250,246,232,0.96)"; g.lineCap = "round"; g.lineWidth = 9;
    const groups: [number, number, number][] = [[40, 30, -0.08], [150, 40, 0.05], [70, 140, 0.1], [700, 26, 0.06], [810, 44, -0.06], [740, 140, -0.1], [860, 150, 0.04]];
    for (const [x, y0, tilt] of groups) {
      g.save(); g.translate(x, y0); g.rotate(tilt);
      const hh = 80 + R() * 14;
      for (let i = 0; i < 4; i++) { g.beginPath(); g.moveTo(i * 16 + (R() - 0.5) * 3, 0); g.lineTo(i * 16 + 3 + (R() - 0.5) * 4, hh); g.stroke(); }
      g.beginPath(); g.moveTo(-10, hh * 0.75); g.lineTo(64, hh * 0.25); g.stroke();
      g.restore();
    }
  });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshLambertMaterial({ map: tex, transparent: true, depthWrite: false }));
  m.userData.ndHide = true;
  return m;
};

// hanging ivy: clumps of heart-shaped leaves on thin wandering stems
export const makeIvy = (len: number, seed: number) => {
  const R = rng(seed);
  const greens = ["#4f9a3c", "#65ae4a", "#7cc35c"];
  const mats = greens.map((c) => {
    const t = canvasTex(64, 64, (g) => {
      g.clearRect(0, 0, 64, 64);
      g.fillStyle = c; g.strokeStyle = "rgba(44,74,36,0.5)"; g.lineWidth = 1.5;
      g.beginPath(); g.moveTo(32, 58); g.bezierCurveTo(4, 40, 2, 12, 18, 8); g.bezierCurveTo(26, 6, 31, 12, 32, 18); g.bezierCurveTo(33, 12, 38, 6, 46, 8); g.bezierCurveTo(62, 12, 60, 40, 32, 58); g.fill(); g.stroke();
      g.strokeStyle = "rgba(40,80,30,0.55)"; g.lineWidth = 2; g.beginPath(); g.moveTo(32, 20); g.lineTo(32, 50); g.stroke();
    });
    return { m: new THREE.MeshLambertMaterial({ map: t, alphaTest: 0.5, side: THREE.DoubleSide }), nd: NDMaterial({ alphaMap: t }) };
  });
  const grp = new THREE.Group();
  const strands = 5 + Math.floor(R() * 3);
  for (let s2 = 0; s2 < strands; s2++) {
    const x0 = (R() - 0.5) * 1.6;
    const L2 = len * (0.3 + R() * 0.45);
    const n = Math.max(3, Math.floor(L2 / 0.22));
    const pts: THREE.Vector3[] = [];
    let x = x0;
    for (let i = 0; i < n; i++) {
      const y = -i * 0.22;
      x += (R() - 0.5) * 0.45 + Math.sin(i * 0.7 + s2) * 0.08;
      pts.push(new THREE.Vector3(x, y, 0.02));
      const k = 1 + Math.floor(R() * 2);
      for (let j = 0; j < k; j++) {
        const mm = mats[Math.floor(R() * 3)];
        const sc = (0.6 + R() * 0.7) * 0.26;
        const leaf = new THREE.Mesh(new THREE.PlaneGeometry(sc, sc), mm.m);
        leaf.position.set(x + (R() - 0.5) * 0.5, y + (R() - 0.5) * 0.2, 0.05 + R() * 0.12);
        leaf.rotation.z = (R() - 0.5) * 2.1;
        leaf.rotation.y = (R() - 0.5) * 0.8;
        leaf.userData.nd = NDMaterial({ alphaMap: (mm.m.map as THREE.Texture), noEdge: true });
        grp.add(leaf);
      }
    }
    const stem = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), n * 3, 0.006, 4), L("#4f8f3a"));
    stem.userData.nd = NDMaterial({ noEdge: true });
    grp.add(stem);
  }
  return grp;
};

export { DECK_Y, DECK_Z0 };
