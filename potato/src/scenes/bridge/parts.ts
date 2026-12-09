import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { rng, canvasTex } from "../../engine/tex";
import { NDMaterial } from "../../engine/post";
import { proceduralLambert } from "../../engine/mat";
import { terrainH, riverX, riverHalf } from "./terrain";

const colorGeo = (g: THREE.BufferGeometry, c: string) => {
  const col = new THREE.Color(c);
  const n = g.attributes.position.count;
  const arr = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { arr[i * 3] = col.r; arr[i * 3 + 1] = col.g; arr[i * 3 + 2] = col.b; }
  g.setAttribute("color", new THREE.BufferAttribute(arr, 3));
  if (!g.attributes.uv) g.setAttribute("uv", new THREE.BufferAttribute(new Float32Array(n * 2), 2));
  return g.index ? g.toNonIndexed() : g;
};

const blob = (r: number, x: number, y: number, z: number, c: string, sy = 1, detail = 1) => {
  const g = new THREE.IcosahedronGeometry(r, detail);
  g.scale(1, sy, 1);
  g.translate(x, y, z);
  return colorGeo(g, c);
};

export const treeGeo = (kind: "round" | "pine" | "willow", seed: number) => {
  const R = rng(seed);
  const parts: THREE.BufferGeometry[] = [];
  if (kind === "round") {
    parts.push(colorGeo(new THREE.CylinderGeometry(0.18, 0.28, 2.4, 6).translate(0, 1.2, 0), "#7a5232"));
    const greens = ["#78bf55", "#86c95e", "#6db04c"];
    const n = 4 + Math.floor(R() * 3);
    for (let i = 0; i < n; i++) {
      const a = R() * Math.PI * 2, d = i === 0 ? 0 : 0.8 + R() * 0.5;
      parts.push(blob(1.0 + R() * 0.6, Math.cos(a) * d, 2.9 + R() * 1.3 + (i === 0 ? 0.6 : 0), Math.sin(a) * d, greens[i % 3], 0.9));
    }
  } else if (kind === "pine") {
    parts.push(colorGeo(new THREE.CylinderGeometry(0.14, 0.2, 1.4, 6).translate(0, 0.7, 0), "#6e4a2e"));
    for (let i = 0; i < 3; i++) {
      const g = new THREE.ConeGeometry(1.5 - i * 0.38, 2.0, 7);
      g.translate(0, 1.6 + i * 1.15, 0);
      parts.push(colorGeo(g, i % 2 ? "#3f8a45" : "#367d3e"));
    }
  } else {
    parts.push(colorGeo(new THREE.CylinderGeometry(0.3, 0.5, 4.2, 7).translate(0, 2.1, 0), "#6b4a2c"));
    parts.push(blob(0.6, 0, 8.4, 0, "#6a993b", 0.3, 1));
    for (let k = 0; k < 4; k++) { const a = k * 1.7 + R(); parts.push(blob(0.4, Math.cos(a) * 0.4, 8.0, Math.sin(a) * 0.4, k % 2 ? "#689637" : "#7aa840", 0.15, 1)); }
  }
  const g = mergeGeometries(parts);
  return g;
};

const TREE_GLSL = `
varying vec3 vColorX;
vec3 surf(vec3 wp, vec3 wn, vec2 uv){ return vec3(1.0); }`;

export const treeMaterial = (willow = false) => {
  const m = new THREE.MeshLambertMaterial({ vertexColors: true });
  if (willow) {
    m.onBeforeCompile = (sh) => {
      sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vOP;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvOP = position;");
      sh.fragmentShader = sh.fragmentShader
        .replace("#include <common>", "#include <common>\nvarying vec3 vOP;")
        .replace("#include <color_fragment>", "#include <color_fragment>\n float an = atan(vOP.z,vOP.x)*14.0 + sin(vOP.y*1.3)*0.6; float st = smoothstep(0.32,0.5,abs(fract(an)-0.5)); float ln = smoothstep(0.06,0.0,abs(fract(an*0.5+0.25)-0.5)); if(length(vOP.xz)>0.5){ diffuseColor.rgb *= 1.0-0.22*st; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.05,0.12,0.03), ln*0.55); }");
    };
  }
  return m;
};

// weeping willow curtain: open cone with an alpha texture of hanging strands
const willowTex = () =>
  canvasTex(512, 256, (g, w, h) => {
    const R = rng(77);
    g.clearRect(0, 0, w, h);
    for (let i = 0; i < 300; i++) {
      const x = R() * w, len = h * (0.5 + R() * 0.5), wd = 4 + R() * 6;
      const gr = g.createLinearGradient(0, 0, 0, len);
      gr.addColorStop(0, R() < 0.5 ? "#8cbf55" : "#6f9e3f"); gr.addColorStop(1, "#5a8a36");
      g.strokeStyle = gr; g.lineWidth = wd; g.lineCap = "round";
      g.beginPath(); g.moveTo(x, 0); g.quadraticCurveTo(x + (R() - 0.5) * 4, len * 0.5, x + (R() - 0.5) * 4, len); g.stroke();
      g.strokeStyle = "rgba(60,100,35,0.75)"; g.lineWidth = 1.5;
      g.beginPath(); g.moveTo(x + wd / 2, 10); g.lineTo(x + wd / 2 + (R() - 0.5) * 6, len - 4); g.stroke();
    }
  });
let _wt: THREE.Texture | null = null;
export const willowSkirt = () => {
  _wt = _wt || willowTex();
  _wt.wrapS = THREE.RepeatWrapping;
  const grp = new THREE.Group();
  const mat = new THREE.MeshLambertMaterial({ map: _wt, alphaTest: 0.5, side: THREE.DoubleSide });
  const nd = NDMaterial({ alphaMap: _wt, noEdge: true });
  const R = rng(17);
  for (const [r, len, rep] of [[3.1, 7.6, 4], [2.5, 8.2, 3], [1.8, 8.4, 2], [1.0, 7.8, 1]] as [number, number, number][]) {
    const g = new THREE.CylinderGeometry(r * 0.9, r, len, 40, 1, true);
    const pos = g.attributes.position as THREE.BufferAttribute;
    const uv = g.attributes.uv as THREE.BufferAttribute;
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), z = pos.getZ(i), ang = Math.atan2(z, x);
      const rr = 1 + 0.18 * Math.sin(ang * 3 + r) + 0.1 * Math.sin(ang * 7 + r * 2);
      pos.setX(i, x * rr * 1.25); pos.setZ(i, z * rr * 0.85);
      if (pos.getY(i) < 0) pos.setY(i, pos.getY(i) + (0.5 + 0.5 * Math.sin(ang * 5 + r * 3)) * len * 0.35);
      uv.setX(i, uv.getX(i) * rep);
    }
    g.translate(0, 8.7 - len / 2, 0);
    const m = new THREE.Mesh(g, mat);
    m.userData.nd = nd;
    m.receiveShadow = true;
    grp.add(m);
  }
  const topTex = canvasTex(256, 256, (g, w, h) => {
    const Rt = rng(91);
    g.clearRect(0, 0, w, h);
    g.save();
    g.fillStyle = "#6a953c"; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 26; i++) { g.fillStyle = Rt() < 0.5 ? "#7fb04c" : "#5a8433"; g.globalAlpha = 0.85; g.beginPath(); g.ellipse(Rt() * w, Rt() * h, 20 + Rt() * 30, 14 + Rt() * 20, Rt() * 3, 0, 7); g.fill(); }
    g.globalAlpha = 1;
    for (let i = 0; i < 300; i++) { const x = Rt() * w, y = Rt() * h, L = 14 + Rt() * 26; g.strokeStyle = Rt() < 0.5 ? "#5a8433" : "#86b752"; g.lineWidth = 2 + Rt() * 3; g.lineCap = "round"; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + (Rt() - 0.5) * 6, y + L * 0.5, x + (Rt() - 0.5) * 8, y + L); g.stroke(); }
    g.restore();
  });
  topTex.wrapS = topTex.wrapT = THREE.RepeatWrapping;
  const tm = new THREE.MeshLambertMaterial({ map: topTex });
  for (const [x, z, r] of [[0, 0, 2.6], [1.9, 0.6, 2.0], [-1.8, -0.4, 2.1], [0.4, -1.5, 1.8], [-0.6, 1.6, 1.7]] as [number, number, number][]) {
    const mo = new THREE.Mesh(new THREE.SphereGeometry(r, 16, 10), tm);
    mo.scale.set(1.25, 0.32, 0.85); mo.position.set(x * 1.25, 8.35, z * 0.85);
    mo.userData.nd = NDMaterial({ noEdge: true });
    grp.add(mo);
  }
  return grp;
};

export const scatterTrees = (kind: "round" | "pine" | "willow", positions: [number, number, number][], seed: number) => {
  const grp = new THREE.Group();
  if (kind === "willow") for (const [x, z, sc] of positions) { const sk = willowSkirt(); sk.position.set(x, terrainH(x, z) - 0.1, z); sk.scale.set(sc * 0.8, sc * 1.0, sc * 0.8); sk.rotation.set(-0.7, Math.PI / 2, 0, "XYZ"); grp.add(sk); }
  const variants = [0, 1, 2].map((i) => treeGeo(kind, seed * 10 + i));
  const mat = treeMaterial(false);
  const R = rng(seed);
  const buckets: [number, number, number][][] = [[], [], []];
  positions.forEach((p, i) => buckets[i % 3].push(p));
  buckets.forEach((b, vi) => {
    if (!b.length) return;
    const im = new THREE.InstancedMesh(variants[vi], mat, b.length);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3();
    b.forEach(([x, z, sc], i) => {
      q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), R() * 6.28);
      s.setScalar(sc);
      m4.compose(new THREE.Vector3(x, terrainH(x, z) - 0.1, z), q, s);
      im.setMatrixAt(i, m4);
    });
    im.castShadow = false;
    im.receiveShadow = true;
    if (kind === "willow") im.userData.nd = NDMaterial({ noEdge: true });
    grp.add(im);
  });
  return grp;
};

// ---------- armies: instanced camera-facing (cylindrical) billboards ----------
const soldierTex = (tunic: string, tunicDark: string, shield: string, helmet: string, body = "#c9cdd6") =>
  canvasTex(128, 256, (g, w, h) => {
    g.clearRect(0, 0, w, h);
    g.lineCap = "round";
    const ink = "#4a3c44";
    g.strokeStyle = ink;
    g.lineWidth = 3; g.beginPath(); g.moveTo(106, 250); g.lineTo(106, 14); g.stroke();
    g.fillStyle = "#eef1f5"; g.beginPath(); g.moveTo(106, 2); g.lineTo(113, 26); g.lineTo(99, 26); g.closePath(); g.fill();
    // brown legs
    g.strokeStyle = "#6a4a30"; g.lineWidth = 8; g.beginPath(); g.moveTo(54, 156); g.lineTo(46, 252); g.moveTo(76, 156); g.lineTo(84, 252); g.stroke();
    g.strokeStyle = ink;
    // grey-lavender armoured body
    g.fillStyle = body; g.lineWidth = 3;
    g.beginPath(); g.ellipse(64, 122, 28, 36, 0, 0, Math.PI * 2); g.fill(); g.stroke();
    // team tunic (~30 %)
    g.fillStyle = tunic; g.beginPath(); g.moveTo(40, 124); g.lineTo(88, 124); g.lineTo(85, 156); g.lineTo(43, 156); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = tunicDark; g.fillRect(70, 130, 12, 24);
    // white head + small helmet
    g.fillStyle = "#fffaf6"; g.beginPath(); g.ellipse(64, 72, 20, 19, 0, 0, Math.PI * 2); g.fill(); g.stroke();
    g.fillStyle = helmet; g.beginPath(); g.ellipse(64, 63, 20, 10, 0, Math.PI, 0); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = ink; g.fillRect(56, 73, 4, 6); g.fillRect(68, 73, 4, 6);
  });

const BILLBOARD_VS = `
  attribute vec3 iPos; attribute float iScale; attribute float iPhase;
  uniform float uTime; varying vec2 vUv; varying float vFog; varying float vDepth;
  void main(){
    vUv = uv;
    vec3 camRight = normalize(vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]));
    vec3 camUp = normalize(vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]));
    // blend from upright (cylindrical) at eye level to fully camera-facing when looking down
    vec3 up = normalize(mix(vec3(0.0,1.0,0.0), camUp, clamp(clamp(1.0-camUp.y,0.0,1.0)*0.9+0.55,0.0,1.0)));
    // tilt toward camera when looking down (sprites lean back so they stay readable)
    vec3 camF = -normalize(vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]));
    float bob = 0.0;
    vec3 wp = iPos + camRight*(position.x*iScale) + up*((position.y+bob)*iScale);
    wp += -camF*0.0;
    vec4 mv = viewMatrix*vec4(wp,1.0);
    vDepth = -mv.z;
    gl_Position = projectionMatrix*mv;
  }`;

export const makeArmy = (blocks: { x: number; z: number; cols: number; rows: number; dx: number; dz: number; ang: number; jit?: number }[], team: "red" | "blue", seed: number) => {
  const tex = team === "red" ? soldierTex("#d2413a", "#a8332e", "#e86d66", "#dcdde4", "#d8d3e2") : soldierTex("#2f9ca2", "#22767c", "#3aa8ae", "#c8d6e4", "#c8d6e4");
  const R = rng(seed);
  const pos: number[] = [], sc: number[] = [], ph: number[] = [];
  for (const b of blocks) {
    const ca = Math.cos(b.ang), sa = Math.sin(b.ang);
    for (let r = 0; r < b.rows; r++)
      for (let c = 0; c < b.cols; c++) {
        const colLen = Math.round(b.rows * (0.9 + 0.1 * (((Math.sin(c * 12.9898 + b.z) * 43758.5453) % 1 + 1) % 1)));
        if (r >= colLen) continue;
        const jj = (b.jit || 0.05) * 2;
        const lx = (c - b.cols / 2) * b.dx + (R() - 0.5) * jj, lz = (r - b.rows / 2) * b.dz + (R() - 0.5) * jj;
        const x = b.x + lx * ca - lz * sa, z = b.z + lx * sa + lz * ca;
        pos.push(x, terrainH(x, z), z);
        sc.push(0.95 + R() * 0.15);
        ph.push(R());
      }
  }
  const quad = new THREE.PlaneGeometry(1.14, 2.28);
  quad.translate(0, 1.14, 0);
  const g = new THREE.InstancedBufferGeometry();
  g.index = quad.index;
  g.attributes.position = quad.attributes.position;
  g.attributes.uv = quad.attributes.uv;
  g.setAttribute("iPos", new THREE.InstancedBufferAttribute(new Float32Array(pos), 3));
  g.setAttribute("iScale", new THREE.InstancedBufferAttribute(new Float32Array(sc), 1));
  g.setAttribute("iPhase", new THREE.InstancedBufferAttribute(new Float32Array(ph), 1));
  g.instanceCount = sc.length;
  const uTime = { value: 0 };
  const mat = new THREE.ShaderMaterial({
    uniforms: { map: { value: tex }, uTime, fogColor: { value: new THREE.Color() }, fogNear: { value: 1 }, fogFar: { value: 1000 } },
    vertexShader: BILLBOARD_VS,
    fragmentShader: `uniform sampler2D map; uniform vec3 fogColor; uniform float fogNear, fogFar; varying vec2 vUv; varying float vDepth;
      void main(){ vec4 c=texture2D(map,vUv,1.2); if(c.a<0.05) discard; vec3 col=pow(c.rgb,vec3(2.2))*vec3(1.0,0.98,0.88);
        float f=smoothstep(fogNear,fogFar,vDepth); col=mix(col,fogColor,f); gl_FragColor=vec4(col,smoothstep(0.2,0.7,c.a)); }`,
    side: THREE.DoubleSide,
    alphaToCoverage: true,
  });
  const mesh = new THREE.Mesh(g, mat);
  mesh.frustumCulled = false;
  mesh.userData.ndHide = true;
  mesh.userData.ndOld = new THREE.ShaderMaterial({
    uniforms: { map: { value: tex }, uTime },
    vertexShader: BILLBOARD_VS,
    fragmentShader: `uniform sampler2D map; varying vec2 vUv; varying float vDepth; void main(){ if(texture2D(map,vUv).a<0.5) discard; gl_FragColor=vec4(0.0,0.0,0.0,vDepth);} `,
    side: THREE.DoubleSide,
  });
  mesh.userData.uTime = uTime;
  mesh.userData.fogMat = mat;
  return mesh;
};

// crowd shadow patches (soft dark quads on the ground)
export const shadowPatch = (x: number, z: number, w: number, d: number, ang: number) => {
  const tex = canvasTex(64, 64, (g) => {
    const gr = g.createRadialGradient(32, 32, 4, 32, 32, 32);
    gr.addColorStop(0, "rgba(30,40,80,0.55)");
    gr.addColorStop(1, "rgba(30,40,80,0)");
    g.fillStyle = gr; g.fillRect(0, 0, 64, 64);
  });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false }));
  m.rotation.x = -Math.PI / 2;
  m.rotation.z = -ang;
  m.position.set(x, terrainH(x, z) + 0.08, z);
  m.userData.ndHide = true;
  return m;
};

// ---------- flags (pole + cloth) ----------
export const flagTex = (base: string, emblem: "arrow" | "disc", swallow = true) =>
  canvasTex(256, 512, (g, w, h) => {
    g.clearRect(0, 0, w, h);
    g.fillStyle = base;
    g.strokeStyle = "#2a2230";
    g.lineWidth = 8;
    g.beginPath();
    g.moveTo(8, 8); g.lineTo(w - 8, 8); g.lineTo(w - 8, h - 8);
    if (swallow) { g.lineTo(w / 2, h - 90); }
    g.lineTo(8, h - 8); g.closePath(); g.fill(); g.stroke();
    // shading stripe
    g.fillStyle = "rgba(0,0,0,0.12)"; g.fillRect(w - 60, 12, 48, h - 120);
    g.fillStyle = "rgba(255,255,255,0.10)"; g.fillRect(16, 12, 26, h - 120);
    if (emblem === "arrow") {
      g.fillStyle = "#f2c04a"; g.strokeStyle = "#2a2230"; g.lineWidth = 6;
      g.beginPath(); g.moveTo(128, 70); g.lineTo(168, 140); g.lineTo(140, 140); g.lineTo(140, 300); g.lineTo(116, 300); g.lineTo(116, 140); g.lineTo(88, 140); g.closePath(); g.fill(); g.stroke();
    } else {
      g.fillStyle = "#e8edf2"; g.strokeStyle = "#2a2230"; g.lineWidth = 7;
      g.beginPath(); g.arc(128, 180, 62, 0, 7); g.fill(); g.stroke();
      g.fillStyle = "#9aa6b5"; g.beginPath(); g.arc(128, 180, 22, 0, 7); g.fill();
    }
  });

const FLAG_VS_PATCH = (sh: any, uTime: { value: number }, amp: number) => {
  sh.uniforms.uTime = uTime;
  sh.vertexShader = sh.vertexShader
    .replace("#include <common>", "#include <common>\nuniform float uTime;")
    .replace("#include <begin_vertex>", `#include <begin_vertex>\n float k = (1.0-uv.y); float kx = uv.x; transformed.z += sin(uTime*3.2 + uv.y*5.0 + kx*3.0)*${amp.toFixed(3)}*(0.3+kx);`);
};

export const makeFlag = (tex: THREE.Texture, w: number, h: number, poleH: number, uTime: { value: number }, opts: { hanging?: boolean; poleColor?: string; bright?: boolean; swallow?: boolean } = {}) => {
  const grp = new THREE.Group();
  const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.07, poleH, 8), new THREE.MeshLambertMaterial({ color: opts.poleColor || "#5a3a24" }));
  pole.position.y = poleH / 2;
  pole.castShadow = true;
  grp.add(pole);
  const knob = new THREE.Mesh(new THREE.SphereGeometry(0.11, 10, 8), new THREE.MeshLambertMaterial({ color: "#e0b040" }));
  knob.position.y = poleH + 0.08;
  grp.add(knob);
  const geo = new THREE.PlaneGeometry(w, h, 16, 24);
  const mat = new THREE.MeshLambertMaterial({ map: tex, side: THREE.DoubleSide, alphaTest: 0.5, emissive: opts.bright ? new THREE.Color(1, 1, 1) : new THREE.Color(0, 0, 0), emissiveMap: opts.bright ? tex : null, emissiveIntensity: 0.45 });
  mat.onBeforeCompile = (sh) => FLAG_VS_PATCH(sh, uTime, 0.12 * w);
  const cloth = new THREE.Mesh(geo, mat);
  cloth.castShadow = true;
  cloth.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: tex, alphaTest: 0.5 });
  cloth.userData.nd = NDMaterial({ alphaMap: tex });
  if (opts.hanging) {
    cloth.position.set(w / 2 + 0.06, poleH - h / 2 - 0.15, 0);
    const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, w + 0.3, 6), pole.material);
    bar.rotation.z = Math.PI / 2;
    bar.position.set(w / 2 + 0.06, poleH - 0.12, 0);
    grp.add(bar);
  } else {
    cloth.position.set(w / 2 + 0.06, poleH - h / 2 - 0.05, 0);
  }
  grp.add(cloth);
  return grp;
};

// ---------- castles ----------
export const makeCastle = (roof: string, seed: number, scale = 1) => {
  const R = rng(seed);
  const grp = new THREE.Group();
  const wall = new THREE.MeshLambertMaterial({ color: "#e4e2e6" });
  const wallShade = new THREE.MeshLambertMaterial({ color: "#d8d9e2" });
  const roofM = new THREE.MeshLambertMaterial({ color: roof });
  const add = (m: THREE.Mesh) => { m.castShadow = m.receiveShadow = true; grp.add(m); return m; };
  // curtain wall
  const cw = add(new THREE.Mesh(new THREE.BoxGeometry(46, 14, 12), wallShade));
  cw.position.set(0, 7, 0);
  // crenels
  for (let i = -10; i <= 10; i++) {
    const c = add(new THREE.Mesh(new THREE.BoxGeometry(1.4, 1.6, 12.4), wall));
    c.position.set(i * 2.2, 14.8, 0);
  }
  const towers: [number, number, number, number][] = [
    [-24, 0, 3.6, 24], [24, 0, 3.6, 24], [-11, -6, 4.2, 34], [11, -6, 4.2, 30], [0, -10, 5.2, 46], [-17, -9, 3.0, 28], [17, -9, 3.0, 27],
  ];
  for (const [x, z, r, h] of towers) {
    const t = add(new THREE.Mesh(new THREE.CylinderGeometry(r, r * 1.05, h, 14), wall));
    t.position.set(x, h / 2, z);
    const cone = add(new THREE.Mesh(new THREE.ConeGeometry(r * 1.35, r * 3.2, 14), roofM));
    cone.position.set(x, h + r * 1.6, z);
    // windows strip
    const win = add(new THREE.Mesh(new THREE.BoxGeometry(r * 0.45, r * 1.2, 0.3), new THREE.MeshLambertMaterial({ color: roof })));
    win.position.set(x, h * 0.7, z + r * 0.98);
    // pennant
    const pole = add(new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 5, 5), new THREE.MeshLambertMaterial({ color: "#5a3a24" })));
    pole.position.set(x, h + r * 3.2 + 2.2, z);
    const pen = add(new THREE.Mesh(new THREE.PlaneGeometry(3.2, 1.6), new THREE.MeshLambertMaterial({ color: roof, side: THREE.DoubleSide })));
    pen.position.set(x + 1.6, h + r * 3.2 + 3.6, z);
  }
  grp.scale.setScalar(scale);
  void R;
  return grp;
};

// ---------- mountains ----------
export const makeMountain = (r: number, h: number, seed: number) => {
  const R = rng(seed);
  const g0 = new THREE.ConeGeometry(r, h, 7, 5);
  const pos0 = g0.attributes.position as THREE.BufferAttribute;
  const jr: number[] = [];
  for (let i = 0; i < 8; i++) jr.push(0.82 + R() * 0.36);
  for (let i = 0; i < pos0.count; i++) {
    const x = pos0.getX(i), z = pos0.getZ(i), k = (pos0.getY(i) + h / 2) / h;
    if (k > 0.99) continue;
    const ang = Math.atan2(z, x), seg = Math.round(((ang + Math.PI) / (Math.PI * 2)) * 7) % 7;
    const f = 1 + (jr[seg] - 1) * (1 - k) * 0.8;
    pos0.setX(i, x * f); pos0.setZ(i, z * f);
  }
  const g = g0.toNonIndexed();
  const pos = g.attributes.position as THREE.BufferAttribute;
  const lit = new THREE.Color("#9db4e2"), mid = new THREE.Color("#84a1d8"), shd = new THREE.Color("#5f78c0");
  const snowL = new THREE.Color("#f2f8fd"), snowS = new THREE.Color("#cfdaf0");
  const L = new THREE.Vector3(0.75, 0.45, 0.5).normalize();
  const cols: number[] = [];
  for (let f = 0; f < pos.count; f += 3) {
    const a = new THREE.Vector3().fromBufferAttribute(pos, f), b = new THREE.Vector3().fromBufferAttribute(pos, f + 1), c3 = new THREE.Vector3().fromBufferAttribute(pos, f + 2);
    const cen = a.clone().add(b).add(c3).multiplyScalar(1 / 3);
    const nrm = b.clone().sub(a).cross(c3.clone().sub(a)).normalize();
    if (nrm.dot(new THREE.Vector3(cen.x, 0, cen.z)) < 0) nrm.negate();
    const hz = new THREE.Vector2(nrm.x, nrm.z).normalize();
    const d = hz.x * 0.8 + hz.y * 0.6;
    const k = (cen.y + h / 2) / h;
    const snow = k > 0.74;
    const c = snow ? (d > 0.2 ? snowL : snowS) : d > 0.45 ? lit : d > -0.2 ? mid : shd;
    for (let q = 0; q < 3; q++) cols.push(c.r, c.g, c.b);
  }
  g.setAttribute("color", new THREE.Float32BufferAttribute(cols, 3));
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, fog: false }));
  m.position.y = h / 2;
  m.userData.nd = NDMaterial({ noEdge: true });
  const grp = new THREE.Group();
  grp.add(m);
  return grp;
};

// ---------- sky ----------
export const makeSky = () => {
  const g = new THREE.SphereGeometry(4000, 32, 16);
  const m = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    fog: false,
    vertexShader: `varying vec3 vP; void main(){ vP=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);} `,
    fragmentShader: `varying vec3 vP; void main(){ float k=normalize(vP).y;
      vec3 top=vec3(0.32,0.58,0.84); vec3 mid=vec3(0.6,0.79,0.95); vec3 hor=vec3(0.84,0.92,0.97);
      vec3 c = mix(hor, mid, smoothstep(0.0,0.08,k)); c = mix(c, top, smoothstep(0.08,0.4,k));
      gl_FragColor=vec4(pow(c,vec3(2.2)),1.0);} `,
  });
  const s = new THREE.Mesh(g, m);
  s.userData.ndHide = true;
  s.renderOrder = -10;
  return s;
};

export const cloudTex = (seed: number) =>
  canvasTex(512, 256, (g, w, h) => {
    const R = rng(seed);
    g.clearRect(0, 0, w, h);
    const puffs: [number, number, number][] = [];
    const n = 7 + Math.floor(R() * 4);
    for (let i = 0; i < n; i++) {
      const x = 70 + (i / (n - 1)) * (w - 140) + (R() - 0.5) * 30;
      const r = 40 + R() * 45 * Math.sin((i / (n - 1)) * Math.PI) + 15;
      puffs.push([x, h - 60 - r * 0.55 + (R() - 0.5) * 12, r]);
    }
    // base shadow layer
    g.fillStyle = "#d3d6ee";
    for (const [x, y, r] of puffs) { g.beginPath(); g.arc(x, y + 8, r, 0, 7); g.fill(); }
    g.fillRect(70, h - 62, w - 140, 36);
    const gr = g.createLinearGradient(0, 40, 0, h - 40);
    gr.addColorStop(0, "#ffffff"); gr.addColorStop(1, "#eef0fb");
    g.fillStyle = gr;
    for (const [x, y, r] of puffs) { g.beginPath(); g.arc(x - 8, y - 8, r * 0.86, 0, 7); g.fill(); }
    // flat bottom
    g.globalCompositeOperation = "destination-out";
    g.fillRect(0, h - 28, w, 28);
    g.globalCompositeOperation = "source-over";
  });

export const makeCloud = (seed: number, w: number) => {
  const tex = cloudTex(seed);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, w / 2), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, fog: false }));
  m.userData.ndHide = true;
  return m;
};

// stones along river banks
export const makeBankStones = (seed: number, n = 900) => {
  const R = rng(seed);
  const g = new THREE.DodecahedronGeometry(0.5, 0);
  const im = new THREE.InstancedMesh(g, new THREE.MeshLambertMaterial({ color: "#d8cdb8", flatShading: true }), n);
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3();
  for (let i = 0; i < n; i++) {
    const z = 60 - R() * 700;
    const side = R() < 0.5 ? -1 : 1;
    const x = riverX(z) + side * (riverHalf(z) + 0.2 + R() * 0.8);
    q.setFromEuler(new THREE.Euler(R() * 3, R() * 3, R() * 3));
    s.set(0.5 + R() * 0.7, 0.35 + R() * 0.3, 0.5 + R() * 0.7);
    m4.compose(new THREE.Vector3(x, 0.15 + R() * 0.2, z), q, s);
    im.setMatrixAt(i, m4);
  }
  im.castShadow = true;
  im.receiveShadow = true;
  return im;
};

export { proceduralLambert };
