import * as THREE from "three";
import { World } from "../../engine/Stage";
import { NDMaterial } from "../../engine/post";
import { rng, canvasTex } from "../../engine/tex";
import { makeTerrain, makeWater, terrainH, riverX, riverHalf, makeFarHills, farHillH } from "./terrain";
import { makeBridge, DECK_Y, DECK_Z0, DECK_Z1 } from "./bridge";
import { scatterTrees, makeArmy, makeFlag, flagTex, makeCastle, makeMountain, makeSky, makeCloud, makeBankStones, shadowPatch } from "./parts";
import { makeSign, makeHelmet, makeLampPost, makeArchLamp, makeAnvil, makeBarrel, makeForgeTable, tallyDecal, makeIvy } from "./props";

export type CamKey = [number, [number, number, number], [number, number, number], number];

const smooth = (x: number) => x * x * (3 - 2 * x);

// Catmull-Rom over keys with time remap
const monoCubic = (ts: number[], ys: number[], t: number) => {
  const n = ts.length;
  if (t <= ts[0]) return ys[0];
  if (t >= ts[n - 1]) return ys[n - 1];
  const d: number[] = [], m: number[] = [];
  for (let i = 0; i < n - 1; i++) d.push((ys[i + 1] - ys[i]) / (ts[i + 1] - ts[i]));
  m.push(d[0]);
  for (let i = 1; i < n - 1; i++) m.push(d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2);
  m.push(d[n - 2]);
  for (let i = 0; i < n - 1; i++) {
    if (d[i] === 0) { m[i] = 0; m[i + 1] = 0; continue; }
    const a2 = m[i] / d[i], b2 = m[i + 1] / d[i], h = a2 * a2 + b2 * b2;
    if (h > 9) { const tau = 3 / Math.sqrt(h); m[i] = tau * a2 * d[i]; m[i + 1] = tau * b2 * d[i]; }
  }
  let i = 0;
  while (i < n - 2 && t > ts[i + 1]) i++;
  const hh = ts[i + 1] - ts[i], u = (t - ts[i]) / hh;
  const h00 = 2 * u ** 3 - 3 * u ** 2 + 1, h10 = u ** 3 - 2 * u ** 2 + u, h01 = -2 * u ** 3 + 3 * u ** 2, h11 = u ** 3 - u ** 2;
  return h00 * ys[i] + h10 * hh * m[i] + h01 * ys[i + 1] + h11 * hh * m[i + 1];
};

export const camAt = (keys: CamKey[], t: number) => {
  const ts = keys.map((k) => k[0]);
  const comp = (idx: 1 | 2, c: number) => monoCubic(ts, keys.map((k) => k[idx][c]), t);
  return {
    p: new THREE.Vector3(comp(1, 0), comp(1, 1), comp(1, 2)),
    q: new THREE.Vector3(comp(2, 0), comp(2, 1), comp(2, 2)),
    fov: monoCubic(ts, keys.map((k) => k[3]), t),
  };
};

export type BridgeWorld = World & {
  setCam: (p: THREE.Vector3, q: THREE.Vector3, fov: number) => void;
  setFarYawOff: (v: number) => void;
  setShadowSpan: (v: number) => void;
  overlay: THREE.Scene;
  overlayCamera: THREE.Camera;
  setFarOverride: (fn: ((t: number) => { yaw: number; pitch: number }) | null) => void;
  sign: THREE.Group;
  uTime: { value: number };
  deck: { y: number; z0: number; z1: number };
  sun: THREE.DirectionalLight;
};

export const buildBridgeWorld = (W: number, H: number): BridgeWorld => {
  const scene = new THREE.Scene();
  const FOG = new THREE.Color("#a6cfd4");
  scene.fog = new THREE.Fog(FOG, 60, 650);
  scene.background = new THREE.Color("#8ec6f2");
  const camera = new THREE.PerspectiveCamera(50, W / H, 0.1, 9000);
  const uTime = { value: 0 };

  // lights
  const hemi = new THREE.HemisphereLight("#8f7fa8", "#b8a8bc", 1.6);
  scene.add(hemi);
  // front fill from the camera direction: keeps camera-facing (shaded) faces bright like the toon original
  const fill = new THREE.DirectionalLight("#fff2e6", 0.9);
  scene.add(fill, fill.target);
  const sun = new THREE.DirectionalLight("#fffaf0", 4.1);
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.04;
  sun.shadow.radius = 3;
  scene.add(sun, sun.target);

  const terrain = makeTerrain();
  scene.add(terrain);
  const water = makeWater();
  water.receiveShadow = false;
  (water.material as THREE.Material & { fog: boolean }).fog = false;
  scene.add(water);
  const bridge = makeBridge();
  scene.add(bridge);

  // ---- deck props ----
  const sign = makeSign();
  sign.position.set(-5.9, DECK_Y, 0.5);
  scene.add(sign);
  const helmets: [number, number, string][] = [[-7.15, 1.55, "#e3574f"], [-5.95, 1.95, "#f2c43c"], [-4.75, 1.6, "#f6f3ee"]];
  helmets.forEach(([x, z, c], i) => { const h = makeHelmet(c, 10 + i); h.scale.setScalar(0.7); h.position.set(x, DECK_Y, z); h.rotation.y = (i - 1) * 0.3; scene.add(h); });
  const tally = tallyDecal(3.0, 0.8);
  tally.position.set(-4.4, DECK_Y + 0.55, DECK_Z0 + 0.41);
  scene.add(tally);
  const redFlag = flagTex("#d8413b", "arrow");
  const tealFlag = flagTex("#1f9aa2", "disc");
  const flags: [number, number, THREE.Texture, number][] = [[-2.5, DECK_Z0 + 0.9, redFlag, 5.6], [3.1, DECK_Z0 + 0.9, tealFlag, 5.6], [-11.5, DECK_Z0 + 0.9, redFlag, 4.2], [11.8, DECK_Z0 + 0.9, tealFlag, 4.2], [-24, DECK_Z0 + 0.45, redFlag, 4.2], [25, DECK_Z0 + 0.45, tealFlag, 4.2]];
  flags.forEach(([x, z, tex, h], fi) => {
    const big = fi < 2 ? 1.35 : 1;
    const f = makeFlag(tex, 0.95 * big, 1.9 * big, h, uTime, { hanging: true });
    if (fi > 0) f.traverse((o: any) => { if (o.isMesh) o.castShadow = false; });
    f.position.set(x, DECK_Y, z);
    scene.add(f);
    // tripod feet only on the flag next to the characters
    if (fi === 0) for (let k = 0; k < 3; k++) {
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.8, 5), new THREE.MeshLambertMaterial({ color: "#6a4a30" }));
      const a = (k / 3) * Math.PI * 2 + 0.5;
      leg.position.set(x + Math.cos(a) * 0.22, DECK_Y + 0.38, z + Math.sin(a) * 0.22);
      leg.rotation.set(Math.sin(a) * 0.32, 0, -Math.cos(a) * 0.32);
      leg.castShadow = true;
      scene.add(leg);
    }
  });
  for (const x of [-12.2, -5.4, 5.9, 11.9, -18.5, 18.3, -30, 31, -42, 43]) {
    if (x === -5.4) continue;
    const l = makeLampPost();
    l.traverse((o: any) => { if (o.isMesh) o.castShadow = false; });
    l.position.set(x, DECK_Y + 1.2, DECK_Z0 + 0.12);
    scene.add(l);
  }
  const arch = makeArchLamp();
  arch.scale.setScalar(0.45);
  arch.position.set(-4.5, DECK_Y + 2.7, DECK_Z0 + 0.12);
  { const ap = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 1.6, 6), new THREE.MeshLambertMaterial({ color: "#2b2a33" })); ap.position.set(-4.5, DECK_Y + 2.0, DECK_Z0 + 0.12); scene.add(ap); }
  scene.add(arch);
  const anvil = makeAnvil();
  anvil.scale.setScalar(0.85);
  anvil.position.set(-0.6, DECK_Y, 1.4);
  anvil.rotation.y = -0.15;
  scene.add(anvil);
  const forge = makeForgeTable();
  forge.position.set(-0.1, DECK_Y, -2.5);
  scene.add(forge);
  const barrel = makeBarrel();
  barrel.position.set(0.55, DECK_Y, -0.9);
  scene.add(barrel);
  // ivy hanging over the near face
  for (const [x, len, s] of [[-4.2, 4.0, 3], [-4.0, 3.4, 13], [6.3, 3.6, 5], [-14, 2.6, 8], [19, 2.4, 9]] as [number, number, number][]) {
    const iv = makeIvy(len, s);
    iv.position.set(x, DECK_Y - 0.3, DECK_Z1 + 0.18);
    scene.add(iv);
  }

  // ---- pier jets: white curved ribbons from the cutwater tips (downstream side) ----
  {
    const jm = new THREE.MeshBasicMaterial({ color: "#f2f7fb", side: THREE.DoubleSide, depthWrite: false });
    for (const px of [-8.4, 8.4]) {
      const sg = Math.sign(px);
      const pts: number[] = [], idx: number[] = [];
      const N = 24;
      for (let i = 0; i <= N; i++) {
        const t = i / N, dz = 0.2 + t * 6.5;
        const cx = px + sg * (0.2 * (1 - Math.exp(-dz / 1.5)) * 1.5);
        const wdt = 0.22 * (t < 0.75 ? 1 : (1 - t) / 0.25) + 0.02;
        const y = 0.06 + 0.25 * (1 - t) * (1 - t);
        pts.push(cx - wdt, y, 6.2 + dz, cx + wdt, y, 6.2 + dz);
        if (i < N) { const k = i * 2; idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
      g.setIndex(idx);
      const m = new THREE.Mesh(g, jm);
      m.renderOrder = 3;
      const spl = new THREE.Mesh(new THREE.CircleGeometry(0.28, 12), jm); spl.rotation.x = -Math.PI / 2; spl.scale.set(1, 0.6, 1); spl.position.set(px, 0.07, 6.45); spl.renderOrder = 3; spl.userData.nd = NDMaterial({ noEdge: true }); scene.add(spl);
      m.userData.nd = NDMaterial({ noEdge: true });
      scene.add(m);
    }
  }

  // ---- river gags: duck family, sword in the riverbed, sunk helmets ----
  const duckM = new THREE.MeshLambertMaterial({ color: "#8a5a34" }), duckH = new THREE.MeshLambertMaterial({ color: "#2f7a44" }), duckl = new THREE.MeshLambertMaterial({ color: "#f2cf45" });
  const ducks = new THREE.Group();
  for (let i = 0; i < 5; i++) {
    const big = i === 0, s0 = big ? 1 : 0.55;
    const b = new THREE.Mesh(new THREE.SphereGeometry(0.42 * s0, 12, 8), big ? duckM : duckl);
    b.scale.set(1, 0.6, 1.5);
    b.position.set(0, 0.12, i * 1.1 + (big ? 0 : 0.4));
    const hd = new THREE.Mesh(new THREE.SphereGeometry(0.22 * s0, 10, 8), big ? duckH : duckl);
    hd.position.set(0, 0.42 * s0, i * 1.1 - 0.5 * s0 + (big ? 0 : 0.4));
    ducks.add(b, hd);
  }
  ducks.position.set(0.6, 0, 9.6);
  ducks.rotation.y = -Math.PI / 2 + 0.15;
  ducks.scale.setScalar(0.52);
  scene.add(ducks);
  const sword = new THREE.Group();
  const blade = new THREE.Mesh(new THREE.BoxGeometry(0.17, 2.1, 0.04), new THREE.MeshLambertMaterial({ color: "#d3dae2" }));
  blade.position.y = 0.25;
  const guard = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.08, 0.08), new THREE.MeshLambertMaterial({ color: "#3a3030" }));
  guard.position.y = 1.3;
  const grip = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.4, 6), new THREE.MeshLambertMaterial({ color: "#5a3a22" })); grip.position.y = 1.55; sword.add(grip);
  sword.add(blade, guard);
  sword.position.set(-3.2, -0.2, 10);
  sword.rotation.z = 0.12;
  scene.add(sword);
  for (const [x, z] of [[-5, 16], [4.5, 21], [-1.5, 28], [-9, 22], [9.5, 26], [-6, 36], [6, 33], [1.5, 40], [-8.5, 12.5]] as [number, number][]) {
    const grpH = new THREE.Group();
    const dome = new THREE.Mesh(new THREE.SphereGeometry(0.32, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshLambertMaterial({ color: "#aab4c0" }));
    dome.scale.y = 1.0;
    const hl = new THREE.Mesh(new THREE.SphereGeometry(0.1, 8, 6), new THREE.MeshBasicMaterial({ color: "#ffffff" }));
    hl.position.set(-0.08, 0.16, -0.08); hl.scale.set(0.8, 0.3, 0.8);
    const brim = new THREE.Mesh(new THREE.TorusGeometry(0.37, 0.13, 6, 18, Math.PI), new THREE.MeshLambertMaterial({ color: "#3e3a46" }));
    brim.rotation.x = -Math.PI / 2; brim.position.y = 0.01;
    grpH.add(dome, hl, brim);
    grpH.traverse((o: any) => { if (o.isMesh) o.userData.nd = NDMaterial({ noEdge: true }); });
    grpH.position.set(x, -0.1, z);
    scene.add(grpH);
  }

  // ---- cart with a wheel on the near left bank ----
  {
    const cart = new THREE.Group();
    const wood = new THREE.MeshLambertMaterial({ color: "#9a6a3a" });
    const bed = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.18, 1.3), wood); bed.position.y = 1.0; cart.add(bed);
    for (const sz of [-0.62, 0.62]) { const rail = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.5, 0.08), wood); rail.position.set(0, 1.3, sz); cart.add(rail); for (let k = 0; k < 5; k++) { const post = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.5, 0.1), new THREE.MeshLambertMaterial({ color: "#7a5230" })); post.position.set(-1.1 + k * 0.55, 1.3, sz); cart.add(post); } }
    const wM = new THREE.MeshLambertMaterial({ color: "#5a3a22" });
    for (const sz of [-0.85, 0.85]) {
      const wl = new THREE.Mesh(new THREE.TorusGeometry(0.85, 0.09, 6, 20), wM); wl.position.set(0.3, 0.85, sz); cart.add(wl);
      for (let k = 0; k < 6; k++) { const sp = new THREE.Mesh(new THREE.BoxGeometry(0.06, 1.66, 0.06), wM); sp.position.set(0.3, 0.85, sz); sp.rotation.z = (k / 6) * Math.PI; cart.add(sp); }
    }
    const shaft = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.1, 0.1), wood); shaft.position.set(-2.0, 0.6, 0.4); shaft.rotation.z = 0.25; cart.add(shaft);
    cart.position.set(-19.5, terrainH(-19.5, 21), 21); cart.rotation.y = -0.35; cart.scale.setScalar(3.4);
    cart.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    scene.add(cart);
    const lone = new THREE.Mesh(new THREE.TorusGeometry(0.55, 0.08, 6, 16), new THREE.MeshLambertMaterial({ color: "#5a3a22" }));
    void lone;
  }

  // ---- trees ----
  const R = rng(99);
  const round: [number, number, number][] = [], pine: [number, number, number][] = [], willow: [number, number, number][] = [];
  // willows near the bridge on the near side and just upstream
  for (const [x, z, sc] of [[-14, 19, 1.5], [-22, 32, 1.25], [-17, 46, 1.3], [14.2, 18, 1.5], [23, 33, 1.35]] as [number, number, number][]) willow.push([x, z, sc]);
  // forest belts along the river upstream
  for (let z = -230; z > -420; z -= 4) for (const sd of [-1, 1]) { const x = riverX(z) + sd * (riverHalf(z) + 4 + R() * 10); (R() < 0.3 ? pine : round).push([x, z + (R() - 0.5) * 3, 1.0 + R() * 0.8]); }
  // forest belts on the valley slopes upstream (seen at the top of frame at 10.33 s)
  for (let i = 0; i < 2200; i++) {
    const z = -110 - R() * 450, sd = R() < 0.5 ? -1 : 1;
    const x = riverX(z) + sd * (riverHalf(z) + 18 + Math.pow(R(), 0.8) * 120);
    if (Math.sin(z * 0.03 + sd) > -0.3) (R() < 0.35 ? pine : round).push([x, z, 0.8 + R() * 0.8]);
  }
  for (let cl = 0; cl < 34; cl++) {
    const zc = -50 - R() * 360, sd = R() < 0.5 ? -1 : 1, xc = riverX(zc) + sd * (riverHalf(zc) + (zc > -230 ? 70 : 10) + R() * 50);
    const nT = 8 + Math.floor(R() * 10);
    for (let k = 0; k < nT; k++) (R() < 0.45 ? pine : round).push([xc + (R() - 0.5) * 14, zc + (R() - 0.5) * 14, 1.0 + R() * 1.2]);
  }
  for (let z = -60; z > -420 && false; z -= 6) {
    for (const side of [-1, 1]) {
      const n = z < -110 ? 3 : 1;
      for (let k = 0; k < n; k++) {
        const x = riverX(z) + side * (riverHalf(z) + (z > -230 ? 36 : 6) + R() * 26 + k * 9);
        if (R() < 0.45) (R() < 0.35 ? pine : round).push([x, z + (R() - 0.5) * 6, 1.0 + R() * 1.4]);
      }
    }
  }
  // scattered field trees and hill forests
  for (let i = 0; i < 0; i++) {
    const z = -40 - R() * 380;
    const side = R() < 0.5 ? -1 : 1;
    const x = riverX(z) + side * (70 + R() * 420);
    (R() < 0.35 ? pine : round).push([x, z, 1.1 + R() * 1.9]);
  }
  // hill-top forests around the castles
  for (let i = 0; i < 0; i++) {
    const z = -300 - R() * 700;
    const side = R() < 0.5 ? -1 : 1;
    const x = riverX(z) + side * (60 + R() * 160);
    (R() < 0.4 ? pine : round).push([x, z, 1.6 + R() * 2.4]);
  }
  scene.add(scatterTrees("round", round, 3), scatterTrees("pine", pine, 4), scatterTrees("willow", willow, 5));

  // ---- armies ----
  const mkBlocks = (side: number) => {
    const bl: { x: number; z: number; cols: number; rows: number; dx: number; dz: number; ang: number; jit?: number }[] = [];
    // long narrow regiments parallel to the river: ~8 columns across (1.6 m apart), ~40 ranks along (0.62 m)
    // 3 rectangular regiments per bank, front edge parallel to the bank, ranks aligned
    for (const [z0, rows] of [[-14, 18], [-36, 34], [-68, 34], [-100, 34]] as [number, number][]) {
      const cols = 21;
      const z = z0 - rows * 0.37;
      const x = riverX(z) + side * (riverHalf(z) + 6.0 + cols * 0.33);
      bl.push({ x, z, cols, rows, dx: 0.66, dz: 0.73, ang: 0, jit: 0.03 });
    }
    // a column downstream on the near right bank (seen at the bottom of the top-down view)
    if (side > 0) bl.push({ x: riverHalf(20) + 12, z: 22, cols: 3, rows: 26, dx: 1.6, dz: 0.62, ang: 0, jit: 0.06 });
    return bl;
  };
  const redBlocks = mkBlocks(-1), blueBlocks = mkBlocks(1);
  const redArmy = makeArmy(redBlocks, "red", 21), blueArmy = makeArmy(blueBlocks, "blue", 22);
  scene.add(redArmy, blueArmy);
  const armyFlagR = flagTex("#d9635c", "arrow", true), armyFlagB = flagTex("#2f9ca2", "disc", true);
  for (const [blocks, tex, side] of [[redBlocks, armyFlagR, -1], [blueBlocks, armyFlagB, 1]] as const) {
    for (const b of blocks) {
      scene.add(shadowPatch(b.x - 1.0, b.z + 1.2, b.cols * b.dx + 1.2, b.rows * b.dz + 1.2, b.ang));
      for (const fz of [-0.25 + (R() - 0.5) * 0.2, 0.25 + (R() - 0.5) * 0.2]) {
        const fs = b.z > -30 ? 0.6 : 1.0;
        const f = makeFlag(tex, 2.1 * fs, 3.7 * fs, (6.2 + R() * 0.8) * fs, uTime, { bright: true, swallow: true });
        f.traverse((o: any) => { if (o.isMesh) o.castShadow = false; });
        f.rotation.z = (R() - 0.5) * 0.35;
        const fx = b.x + (R() - 0.5) * b.cols * b.dx * 0.6;
        const zz = b.z + fz * b.rows * b.dz + (R() - 0.5) * 4;
        f.position.set(fx, terrainH(fx, zz), zz);
        f.rotation.y = side < 0 ? 0.5 : Math.PI - 0.5;
        scene.add(f);
      }
    }
  }

  // ---- FAR LAYER (backdrop at "infinity": castles, castle hills, mountains, clouds, sky) ----
  // Rendered first with its own camera (fixed position, fixed long lens, softened pitch), so it keeps
  // a near-constant screen size while the main camera dollies back and zooms out (as in the original).
  const farScene = new THREE.Scene();
  farScene.fog = new THREE.Fog(new THREE.Color("#a8d2d6"), 160, 4200);
  farScene.add(new THREE.HemisphereLight("#e2d9ee", "#eadcc4", 2.0));
  const farSun = new THREE.DirectionalLight("#ffe7c2", 2.6);
  farSun.position.set(300, 260, -500);
  farScene.add(farSun);
  farScene.add(makeSky());
  farScene.add(makeFarHills());
  { const gap = new THREE.Mesh(new THREE.PlaneGeometry(4000, 700), new THREE.MeshBasicMaterial({ color: "#a6cfd4", fog: false })); gap.rotation.x = -Math.PI / 2; gap.position.set(0, -2, -250); gap.userData.nd = NDMaterial({ noEdge: true }); farScene.add(gap); }
  // hazy forests on the far valley sides and castle hills
  {
    const fr: [number, number, number][] = [], fp: [number, number, number][] = [];
    for (let i = 0; i < 1100; i++) {
      const z = -320 - R() * 860, side = R() < 0.5 ? -1 : 1;
      const x = side * (8 + Math.pow(R(), 0.7) * 260);
      (R() < 0.4 ? fp : fr).push([x, z, 1.3 + R() * 1.1]);
    }
    const mk = (kind: "round" | "pine", arr: [number, number, number][]) => {
      const g = scatterTrees(kind, arr.map(([x, z, s]) => [x, z, s]), 90 + arr.length);
      g.traverse((o: any) => { if (o.isInstancedMesh) { const m4 = new THREE.Matrix4(); for (let k = 0; k < o.count; k++) { o.getMatrixAt(k, m4); const p = new THREE.Vector3().setFromMatrixPosition(m4); const dy = farHillH(p.x, p.z) - terrainH(p.x, p.z); m4.elements[13] += dy; o.setMatrixAt(k, m4); } o.instanceMatrix.needsUpdate = true; o.castShadow = false; o.userData.nd = NDMaterial({ noEdge: true }); } });
      farScene.add(g);
    };
    mk("round", fr); mk("pine", fp);
  }
  const farCam = new THREE.PerspectiveCamera(40, W / H, 1, 9000);
  const c1 = makeCastle("#e2585a", 1, 1.25);
  c1.position.set(-112, farHillH(-112, -790) - 1, -790);
  c1.rotation.y = 0.25;
  const c2 = makeCastle("#2aa3ab", 2, 1.25);
  c2.position.set(108, farHillH(108, -800) - 1, -800);
  c2.rotation.y = -0.25;
  for (const c of [c1, c2]) c.traverse((o: any) => { if (o.isMesh) { o.material = o.material.clone(); o.material.fog = false; o.material.color.lerp(FOG, 0.06); o.material.emissive = o.material.color.clone().multiplyScalar(0.28); } });
  farScene.add(c1, c2);
  const mtns: [number, number, number, number][] = [[-75, -1580, 180, 124], [95, -1620, 195, 135], [-200, -1700, 100, 48], [220, -1720, 100, 48]];
  mtns.forEach(([x, z, r, h], i) => { const m = makeMountain(r, h, 40 + i); m.position.set(x, farHillH(x, z) - 10, z); farScene.add(m); });
  const clouds: [number, number, number, number][] = [[-330, 360, -2300, 230], [300, 420, -2450, 280], [600, 300, -2150, 200], [-700, 330, -2250, 260], [80, 560, -2750, 320]];
  const cloudMeshes: THREE.Mesh[] = [];
  clouds.forEach(([x, y, z, w], i) => { const c = makeCloud(70 + i, w); c.position.set(x, y, z); farScene.add(c); cloudMeshes.push(c); });

  const fogMats = [redArmy.userData.fogMat, blueArmy.userData.fogMat];

  let farYawOff = 0;
  let farOverride: ((t: number) => { yaw: number; pitch: number }) | null = null;
  let curT = 0;
  const setFarOverride = (fn: ((t: number) => { yaw: number; pitch: number }) | null) => { farOverride = fn; };
  let shadowSpan: number | undefined;
  const setShadowSpan = (v: number) => { shadowSpan = v; };
  const setFarYawOff = (v: number) => { farYawOff = v; };
  let glintHook = () => {};
  const setCam = (p: THREE.Vector3, q: THREE.Vector3, fov: number) => {
    camera.position.copy(p);
    camera.fov = fov;
    camera.updateProjectionMatrix();
    camera.lookAt(q);
    camera.updateMatrixWorld(true);
    glintHook();
    // shadow box follows the look target
    const focus = q.clone();
    const span = shadowSpan ?? Math.min(170, 18 + p.distanceTo(q) * 1.1);
    if (shadowSpan) focus.set(0, 8, -4);
    sun.position.copy(focus).add(new THREE.Vector3(0.55, 0.47, -0.83).normalize().multiplyScalar(300));
    sun.target.position.copy(focus);
    const sc = sun.shadow.camera;
    sc.left = -span; sc.right = span; sc.top = span; sc.bottom = -span; sc.near = 1; sc.far = 700;
    sc.updateProjectionMatrix();
    for (const c of cloudMeshes) c.lookAt(farCam.position);
    // fill light comes from behind the camera
    fill.position.copy(p).add(new THREE.Vector3(0, 6, 0));
    fill.target.position.copy(q);
    // far camera: fixed spot, same yaw, softened pitch, constant long lens
    const dir = q.clone().sub(p).normalize();
    const yaw = Math.atan2(dir.x, -dir.z) + farYawOff;
    // keep the far horizon on the main horizon: tan(farPitch) = tan(mainPitch) * fMain / fFar
    const fMain = 1 / Math.tan((fov * Math.PI) / 360), fFar = 1 / Math.tan((40 * Math.PI) / 360);
    const pitch = Math.atan(Math.tan(Math.asin(dir.y)) * Math.pow(fMain / fFar, 0.6));
    if (farOverride) { const o = farOverride(curT); farCam.position.set(-3, 12, 10); farCam.rotation.set(o.pitch, -o.yaw, 0, "YXZ"); farCam.fov = 40; farCam.aspect = camera.aspect; farCam.updateProjectionMatrix(); return; }
    farCam.position.set(-3, 12, 10);
    farCam.lookAt(farCam.position.clone().add(new THREE.Vector3(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch))));
    farCam.fov = 40; farCam.aspect = camera.aspect; farCam.updateProjectionMatrix();
  };

  // glint burst at the anvil, drawn in screen space (overlay pass, no ink/bloom), 1080x1920 pixel units
  const rayTex = canvasTex(512, 512, (g) => {
    g.clearRect(0, 0, 512, 512);
    g.fillStyle = "#ffffff";
    const rays: [number, number, number][] = [[0, 250, 5], [Math.PI / 2, 230, 5], [0.42, 150, 3.2], [-0.5, 175, 3.2], [1.15, 130, 3], [-1.2, 140, 3], [2.0, 160, 3.2], [2.55, 120, 3], [-2.1, 150, 3], [-2.7, 125, 3]];
    for (const [an, L2, w] of rays) { g.save(); g.translate(256, 256); g.rotate(an); g.beginPath(); g.moveTo(0, -w); g.lineTo(L2, 0); g.lineTo(0, w); g.closePath(); g.fill(); g.rotate(Math.PI); g.beginPath(); g.moveTo(0, -w); g.lineTo(L2 * 0.85, 0); g.lineTo(0, w); g.closePath(); g.fill(); g.restore(); }
    const gr = g.createRadialGradient(256, 256, 0, 256, 256, 106); gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(0.38, "rgba(255,255,255,1)"); gr.addColorStop(0.62, "rgba(255,255,255,0.7)"); gr.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = gr; g.fillRect(146, 146, 220, 220);
  });
  const glint = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: rayTex, transparent: true, depthWrite: false, depthTest: false }));
  const overlay = new THREE.Scene(); overlay.add(glint);
  const overlayCamera = new THREE.OrthographicCamera(0, W, H, 0, -10, 10);
  const glintWorld = new THREE.Vector3(-0.55, DECK_Y + 1.5, 0.9);
  const glintUpdate = (t: number) => {
    const f = Math.round(t * 30);
    const k = f <= 80 ? 0 : f <= 85 ? 0.45 : f === 86 ? 0.75 : f <= 91 ? 1 : f >= 101 ? 0 : 1 - Math.pow((f - 91) / 10, 1.3);
    glint.visible = k > 0.01;
    const sp = glintWorld.clone().project(camera);
    glint.position.set((sp.x + 1) / 2 * W, (sp.y + 1) / 2 * H, 0);
    glint.scale.setScalar(580 * k * (W / 1080));
    glint.rotation.z = (f - 80) * 0.015;
  };
  glintHook = () => glintUpdate(curT);
  const update = (t: number) => {
    curT = t;
    uTime.value = t;
    ducks.position.x = 0.6 + t * 0.35;
    (water.userData.uTime as { value: number }).value = t;
    for (const fm of fogMats) {
      fm.uniforms.fogColor.value.copy(FOG);
      fm.uniforms.fogNear.value = (scene.fog as THREE.Fog).near;
      fm.uniforms.fogFar.value = (scene.fog as THREE.Fog).far;
    }
  };

  return { scene, camera, overlay, overlayCamera, far: { scene: farScene, camera: farCam }, update: (t) => update(t), setCam, setFarYawOff, setShadowSpan, setFarOverride, sign, uTime, deck: { y: DECK_Y, z0: DECK_Z0, z1: DECK_Z1 }, sun };
};
