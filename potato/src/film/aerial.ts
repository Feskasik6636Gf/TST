// Hamburg / Altona from above, 1892: the border street, Hamburg side marked with cholera crosses,
// one housing block on the Hamburg side that drinks Altona's filtered water stays clean.
import * as THREE from "three";
import { L, box, glowSprite } from "./kit";
import { rng, canvasTex } from "../engine/tex";
import { proceduralLambert } from "../engine/mat";
import { NDMaterial } from "../engine/post";

export type AerialWorld = { scene: THREE.Scene; camera: THREE.PerspectiveCamera; crosses: THREE.Mesh[]; quarter: THREE.Group; pipes: THREE.Group; update: (t: number, p?: any) => void };

export const buildAerial = (W: number, H: number): AerialWorld => {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#a9cce4");
  scene.fog = new THREE.Fog(new THREE.Color("#c4dcea"), 120, 520);
  const camera = new THREE.PerspectiveCamera(45, W / H, 0.5, 3000);
  scene.add(new THREE.HemisphereLight("#e6e0f4", "#a89a8a", 1.7));
  const sun = new THREE.DirectionalLight("#fff0d8", 2.6); sun.position.set(80, 160, 60); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow.camera, { left: -160, right: 160, top: 160, bottom: -160, near: 1, far: 600 }); scene.add(sun, sun.target);

  // ground: cobbled streets, with the border street along x = 0
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){ vec3 c=hexc(176.,164.,150.); float n=vnoise(wp.xz*2.0); c*=0.92+0.1*n; float b=1.0-smoothstep(1.6,2.2,abs(wp.x)); c=mix(c, hexc(150.,138.,126.), b); return c; }`));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
  // border line painted on the street (dashed)
  const lineTex = canvasTex(32, 256, (g) => { g.clearRect(0, 0, 32, 256); g.fillStyle = "#f4efe2"; g.fillRect(8, 0, 16, 150); });
  lineTex.wrapT = THREE.RepeatWrapping; lineTex.repeat.set(1, 40);
  const ln = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 900), new THREE.MeshBasicMaterial({ map: lineTex, transparent: true }));
  ln.rotation.x = -Math.PI / 2; ln.position.y = 0.05; ln.userData.ndHide = true; scene.add(ln);
  // side labels
  const label = (text: string, col: string) => canvasTex(512, 128, (g) => { g.clearRect(0, 0, 512, 128); g.font = "bold 92px Georgia"; g.textAlign = "center"; g.lineWidth = 14; g.strokeStyle = "#2a2230"; g.fillStyle = col; g.strokeText(text, 256, 96); g.fillText(text, 256, 96); });
  const lH = new THREE.Mesh(new THREE.PlaneGeometry(36, 9), new THREE.MeshBasicMaterial({ map: label("HAMBURG", "#d9a441"), transparent: true, depthWrite: false })); lH.rotation.x = -Math.PI / 2; lH.position.set(-34, 22, 40); lH.userData.ndHide = true; scene.add(lH);
  const lA = new THREE.Mesh(new THREE.PlaneGeometry(36, 9), new THREE.MeshBasicMaterial({ map: label("ALTONA", "#2f9ca2"), transparent: true, depthWrite: false })); lA.rotation.x = -Math.PI / 2; lA.position.set(34, 22, 40); lA.userData.ndHide = true; scene.add(lA);

  const R = rng(31);
  const roofCols = ["#9a4a3c", "#7a3a34", "#8a5a44", "#5a4a5a", "#a65e44"];
  const wallCols = ["#d8c8b0", "#c9b8a0", "#e0d0b8", "#b8a890"];
  const crosses: THREE.Mesh[] = [];
  const crossTex = canvasTex(64, 64, (g) => { g.clearRect(0, 0, 64, 64); g.strokeStyle = "#2a2230"; g.lineWidth = 16; g.lineCap = "round"; g.beginPath(); g.moveTo(12, 12); g.lineTo(52, 52); g.moveTo(52, 12); g.lineTo(12, 52); g.stroke(); g.strokeStyle = "#f4f0e6"; g.lineWidth = 8; g.beginPath(); g.moveTo(12, 12); g.lineTo(52, 52); g.moveTo(52, 12); g.lineTo(12, 52); g.stroke(); });
  const quarter = new THREE.Group();
  const house = (x: number, z: number, w: number, d: number, h: number, clean: boolean, side: number) => {
    const grp = new THREE.Group();
    grp.add(box(w, h, d, L(wallCols[Math.floor(R() * 4)]), 0, h / 2, 0));
    const rs = new THREE.Shape(); rs.moveTo(-d / 2 - 0.3, 0); rs.lineTo(0, d * 0.45); rs.lineTo(d / 2 + 0.3, 0); rs.lineTo(-d / 2 - 0.3, 0);
    const rg = new THREE.ExtrudeGeometry(rs, { depth: w - 0.05, bevelEnabled: false }); rg.translate(0, 0, -(w - 0.05) / 2); rg.rotateY(Math.PI / 2);
    const roof = new THREE.Mesh(rg, L(clean ? "#c86a4a" : roofCols[Math.floor(R() * 5)])); roof.position.y = h; grp.add(roof);
    // little windows on the street side
    for (let i = 0; i < Math.floor(w / 2); i++) grp.add(box(0.8, 1.0, 0.05, L("#3a3048"), -w / 2 + 1 + i * 2, h * 0.6, d / 2 + 0.03));
    if (!clean && side < 0 && R() < 0.85) {
      const c = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 2.4), new THREE.MeshBasicMaterial({ map: crossTex, transparent: true, depthWrite: false }));
      c.rotation.x = -Math.PI / 2; c.position.set((R() - 0.5) * w * 0.3, h + d * 0.48 + 0.1, 0); c.scale.setScalar(1.3); c.userData.ndHide = true; c.visible = false;
      grp.add(c); crosses.push(c); c.userData.r = R();
    }
    grp.position.set(x, 0, z);
    grp.traverse((o: any) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    if (clean) quarter.add(grp); else scene.add(grp);
  };
  // blocks on both sides of the border street
  for (const side of [-1, 1]) {
    for (let bx = 0; bx < 6; bx++) for (let bz = -6; bz < 6; bz++) {
      const x0 = side * (6 + bx * 26), z0 = bz * 26;
      const clean = side < 0 && bx === 0 && bz === 0;
      // perimeter row houses
      for (let i = 0; i < 4; i++) {
        house(x0 + side * (2.5 + i * 5.0), z0 - 8.5, 4.9, 8, 9 + R() * 4, clean, side);
        house(x0 + side * (2.5 + i * 5.0), z0 + 8.5, 4.9, 8, 9 + R() * 4, clean, side);
      }
      // trees in courtyards
      for (let k = 0; k < 2; k++) { const tr = new THREE.Mesh(new THREE.IcosahedronGeometry(2.2, 1), L(k ? "#6aa040" : "#5a9038")); tr.position.set(x0 + side * (6 + R() * 8), 3, z0 + (R() - 0.5) * 6); tr.castShadow = true; (clean ? quarter : scene).add(tr); }
    }
  }
  // highlight the clean quarter with a soft glow
  const qg = glowSprite("rgba(255,250,210,0.45)", 40); qg.position.set(-16, 14, 0); quarter.add(qg);
  scene.add(quarter);
  // underground pipes (shown in a cut-away): Altona waterworks feeding the clean quarter
  const pipes = new THREE.Group();
  const pm = new THREE.MeshLambertMaterial({ color: "#3f8fd0", emissive: new THREE.Color("#1a4a80") });
  const pipe = (pts: number[][]) => { const c = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(p[0], p[1], p[2]))); const m = new THREE.Mesh(new THREE.TubeGeometry(c, 40, 0.8, 10), pm); pipes.add(m); };
  pipe([[120, 0.6, 40], [40, 0.6, 40], [4, 0.6, 30], [-10, 0.6, 10], [-16, 0.6, 0]]);
  pipes.visible = false;
  scene.add(pipes);
  const update = (t: number, p?: any) => {
    const k = p?.crosses ?? 0;
    for (const c of crosses) c.visible = c.userData.r < k;
    pipes.visible = !!p?.pipes;
  };
  return { scene, camera, crosses, quarter, pipes, update };
};
