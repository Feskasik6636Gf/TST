// Hamburg 1892, night: canal between tall brick warehouses, gas lamps, moon, windows going dark.
import * as THREE from "three";
import { L, box, sh, brick, roofTiles, glowSprite } from "./kit";
import { rng, canvasTex } from "../engine/tex";
import { proceduralLambert } from "../engine/mat";
import { NDMaterial } from "../engine/post";
import { PersonSprite, HAMBURGER, Look } from "./person";

export type HamburgWorld = {
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  windows: THREE.Mesh[];
  people: PersonSprite[];
  setDark: (k: number) => void;
  update: (t: number) => void;
};

const nightSky = () => {
  const m = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: `varying vec3 vP; void main(){ vP=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);} `,
    fragmentShader: `varying vec3 vP;
      float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
      void main(){ vec3 d=normalize(vP); float k=d.y;
        vec3 top=vec3(0.03,0.07,0.32), mid=vec3(0.08,0.16,0.55), hor=vec3(0.22,0.28,0.62);
        vec3 c=mix(hor,mid,smoothstep(0.0,0.2,k)); c=mix(c,top,smoothstep(0.2,0.8,k));
        vec2 g=floor(vec2(atan(d.z,d.x)*180.0, k*180.0)); float s=step(0.996,h(g))*smoothstep(0.05,0.3,k);
        c+=vec3(s);
        gl_FragColor=vec4(pow(c,vec3(2.2)),1.0);} `,
  });
  const s = new THREE.Mesh(new THREE.SphereGeometry(800, 32, 16), m);
  s.userData.ndHide = true;
  return s;
};

export const buildHamburg = (W: number, H: number): HamburgWorld => {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#0a1140");
  scene.fog = new THREE.Fog(new THREE.Color("#1a2a6a"), 30, 220);
  const camera = new THREE.PerspectiveCamera(46, W / H, 0.1, 2000);
  scene.add(nightSky());
  scene.add(new THREE.HemisphereLight("#4a5ac8", "#1a1430", 1.6));
  const moonL = new THREE.DirectionalLight("#9fb4ff", 1.6);
  moonL.position.set(30, 60, -80); moonL.castShadow = true; moonL.shadow.mapSize.set(2048, 2048);
  Object.assign(moonL.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, near: 1, far: 300 });
  scene.add(moonL, moonL.target);
  const moon = new THREE.Mesh(new THREE.CircleGeometry(9, 32), new THREE.MeshBasicMaterial({ color: "#f4f0d8", fog: false }));
  moon.position.set(40, 95, -320); moon.userData.ndHide = true; scene.add(moon);
  const mg = glowSprite("rgba(200,210,255,0.5)", 70); mg.position.copy(moon.position); scene.add(mg);

  // canal water
  const uTw = { value: 0 };
  const water = new THREE.Mesh(new THREE.PlaneGeometry(16, 400), proceduralLambert(`
    vec3 surf(vec3 wp, vec3 wn, vec2 uv){ vec3 c = hexc(22.,34.,92.);
      float s = vnoise(vec2(wp.x*1.2, wp.z*0.4 - uT*0.6)); c = mix(c, hexc(60.,80.,170.), smoothstep(0.7,0.85,s)*0.6);
      float r = smoothstep(0.92,0.96, vnoise(vec2(wp.x*6.0, wp.z*1.5 - uT)));
      c = mix(c, hexc(255.,210.,130.), r*0.5*smoothstep(3.0,0.0,abs(mod(wp.z,14.0)-7.0)));
      return c; }`, { uT: uTw }, {}, 0.3));
  water.rotation.x = -Math.PI / 2; water.position.set(0, -1.2, -150); scene.add(water);
  // quays
  const stoneM = proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){ vec2 p = abs(wn.y)>0.5 ? wp.xz : vec2(wp.z, wp.y); float r=floor(p.y/0.5); float o=mod(r,2.0)*0.4; vec2 f=fract(vec2((p.x+o)/0.8, p.y/0.5)); float d=min(min(f.x,1.0-f.x)*0.8,min(f.y,1.0-f.y)*0.5); vec3 c=mix(hexc(120.,110.,130.),hexc(140.,128.,145.),h21(vec2(r,floor((p.x+o)/0.8)))); return mix(c, hexc(60.,55.,75.), 1.0-smoothstep(0.0,0.03,d)); }`);
  for (const sx of [-1, 1]) { const q = new THREE.Mesh(new THREE.BoxGeometry(8, 1.4, 400), stoneM); q.position.set(sx * 12, -0.5, -150); q.receiveShadow = true; scene.add(q); }

  // warehouses: rows of tall gabled brick buildings along both quays
  const R = rng(7);
  const windows: THREE.Mesh[] = [];
  const winOn: THREE.Material = new THREE.MeshBasicMaterial({ color: "#ffcf7a" });
  const winOff: THREE.Material = new THREE.MeshLambertMaterial({ color: "#1a1c3a" });
  const bricks = [brick("#8a4434", "#9e5040", "#7a6a70"), brick("#6e3a34", "#844638", "#6a5a66"), brick("#9a5a3c", "#a86848", "#7a6a70")];
  const roofs = [roofTiles("#3a3448", "#4a4258"), roofTiles("#5a3a3a", "#6a4444")];
  const doorTex = canvasTex(128, 256, (g) => { g.fillStyle = "#3a2418"; g.fillRect(0, 0, 128, 256); g.strokeStyle = "#1a1010"; g.lineWidth = 6; g.strokeRect(10, 10, 108, 236); g.strokeStyle = "rgba(245,245,235,0.95)"; g.lineWidth = 14; g.lineCap = "round"; g.beginPath(); g.moveTo(28, 60); g.lineTo(100, 150); g.moveTo(100, 60); g.lineTo(28, 150); g.stroke(); });
  for (const sx of [-1, 1]) {
    let z = 10;
    while (z > -260) {
      const w = 5 + R() * 3, h = 12 + R() * 8, d = 9;
      const grp = new THREE.Group();
      const m = bricks[Math.floor(R() * 3)];
      const body = new THREE.Mesh(new THREE.BoxGeometry(d, h, w), m); body.position.y = h / 2; grp.add(body);
      // gable roof
      const rs = new THREE.Shape(); rs.moveTo(-w / 2 - 0.2, 0); rs.lineTo(0, w * 0.55); rs.lineTo(w / 2 + 0.2, 0); rs.lineTo(-w / 2 - 0.2, 0);
      const rg = new THREE.ExtrudeGeometry(rs, { depth: d + 0.4, bevelEnabled: false }); rg.translate(0, 0, -(d + 0.4) / 2); rg.rotateY(Math.PI / 2);
      const roof = new THREE.Mesh(rg, roofs[Math.floor(R() * 2)]); roof.position.y = h; grp.add(roof);
      // windows on the canal-facing side
      const face = -sx * (d / 2 + 0.02);
      const cols = Math.max(2, Math.floor(w / 1.6)), rows = Math.floor((h - 2) / 2.2);
      for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
        const wm = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 1.2), winOn as THREE.Material);
        wm.position.set(face, 2.5 + r * 2.2, -w / 2 + (c + 0.5) * (w / cols));
        wm.rotation.y = -sx * Math.PI / 2;
        wm.userData.nd = NDMaterial({ noEdge: true });
        wm.userData.on = R() < 0.75;
        wm.userData.r = R();
        wm.material = wm.userData.on ? winOn : winOff;
        grp.add(wm);
        windows.push(wm);
        const sill = box(0.2, 0.12, 1.0, L("#d8c8b4"), face - sx * 0.05, 1.85 + r * 2.2, -w / 2 + (c + 0.5) * (w / cols)); grp.add(sill);
      }
      // door with a chalk cross
      const door = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 2.2), new THREE.MeshLambertMaterial({ map: doorTex }));
      door.position.set(face - sx * 0.01, 1.1, 0); door.rotation.y = -sx * Math.PI / 2; grp.add(door);
      // hoist beam
      if (R() < 0.6) grp.add(box(1.6, 0.25, 0.25, L("#3a2418"), face - sx * 0.7, h - 0.6, 0));
      grp.position.set(sx * (16 + d / 2 - 4.5), 0.2, z - w / 2);
      sh(grp);
      scene.add(grp);
      z -= w + 0.1;
    }
  }
  // gas lamps along the quays
  for (let z = 4; z > -200; z -= 14) for (const sx of [-1, 1]) {
    const lp = new THREE.Group();
    lp.add(box(0.12, 3.6, 0.12, L("#1e1c26"), 0, 1.8, 0));
    const head = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.18, 0.5, 6), new THREE.MeshBasicMaterial({ color: "#ffd890" })); head.position.y = 3.8; lp.add(head);
    lp.add(box(0.5, 0.08, 0.5, L("#1e1c26"), 0, 4.1, 0));
    const gl = glowSprite("rgba(255,200,120,0.55)", 4.5); gl.position.y = 3.8; lp.add(gl);
    if (Math.abs(z) < 50) { const pl = new THREE.PointLight("#ffb860", 12, 14, 2); pl.position.y = 3.6; lp.add(pl); }
    lp.position.set(sx * 8.6, 0.2, z);
    scene.add(lp);
  }
  // cranes silhouettes far away
  for (const [x, z] of [[-18, -240], [14, -260], [-4, -300]] as [number, number][]) {
    const c = new THREE.Group();
    c.add(box(1.2, 26, 1.2, L("#141832"), 0, 13, 0), box(18, 1.0, 1.0, L("#141832"), 6, 26, 0), box(0.1, 12, 0.1, L("#141832"), 13, 20, 0));
    c.position.set(x, 0, z); scene.add(c);
  }
  // people with handkerchiefs
  const people: PersonSprite[] = [];
  const looks: Look[] = [HAMBURGER, { ...HAMBURGER, seed: 91, coat: "#4a5a7a", hat: "none", hair: "side", hairColor: "#3a2a22" }, { ...HAMBURGER, seed: 92, coat: "#7a4a4a" }];
  const spots: [number, number][] = [[-9.6, 6], [-10.4, -3], [9.8, 2.5], [10.6, -8], [-9.8, -14], [9.4, -20]];
  spots.forEach(([x, z], i) => { const lk = { ...looks[i % 3], seed: 95 + i }; const p = new PersonSprite(lk, 1.8); p.mesh.position.set(x, 0.2, z); scene.add(p.mesh); people.push(p); });
  // a cart with barrels on the left quay near the camera
  const cart = new THREE.Group();
  cart.add(box(2.2, 0.2, 1.3, L("#5a3a22"), 0, 0.9, 0));
  for (const sz of [-0.75, 0.75]) { const wl = new THREE.Mesh(new THREE.TorusGeometry(0.6, 0.08, 6, 18), L("#2a1a12")); wl.position.set(0.3, 0.65, sz); cart.add(wl); }
  for (let k = 0; k < 3; k++) { const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.8, 12), L("#7a4a2a")); bar.position.set(-0.6 + k * 0.6, 1.4, 0); cart.add(bar); }
  cart.position.set(-11, 0.2, 9); cart.rotation.y = 0.3; sh(cart); scene.add(cart);

  const setDark = (k: number) => { for (const w of windows) { if (!w.userData.on) continue; w.material = w.userData.r < k ? winOff : winOn; } };
  const update = (t: number) => { uTw.value = t; for (const p of people) p.face(camera); };
  return { scene, camera, windows, people, setDark, update };
};
