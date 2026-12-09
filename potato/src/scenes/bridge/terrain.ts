import * as THREE from "three";
import { proceduralLambert } from "../../engine/mat";

// River centre line and terrain height (world units = metres). River flows along Z; bridge at z=0.
export const RIVER_W = 21.0; // water half-width*2 at bridge
export const riverX = (z: number) => (z > -25 ? 0 : 2.6 * Math.sin((z + 25) * 0.014) * Math.min(1, (-25 - z) / 60));
export const riverHalf = (z: number) => RIVER_W / 2;
export const GROUND_Y = 1.6;

const sstep = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

export const terrainH = (x: number, z: number) => {
  const xr = riverX(z);
  const ax = Math.abs(x - xr);
  const hw = riverHalf(z);
  // channel: bottom -1.5, bank wall from hw to hw+1.2
  let h = GROUND_Y * sstep(hw - 0.3, hw + 1.4, ax) - 1.5 * (1 - sstep(hw - 2.5, hw - 0.3, ax));
  // gentle undulation of fields
  h += 0.6 * Math.sin(x * 0.021 + 1.3) * Math.sin(z * 0.017) * sstep(hw + 8, hw + 40, ax);
  // valley slopes where the armies stand (rise gently from the bank)
  h += Math.min(34, 0.8 * Math.max(0, ax - hw - 3)) * sstep(-8, -40, z);
  // main terrain sinks away upstream; the far layer continues the valley
  // hills rising on both sides of the valley upstream (castles sit on them)
  h += 30 * sstep(60, 130, ax) * sstep(-80, -300, z) * (0.85 + 0.15 * Math.sin(z * 0.01 + x * 0.004));
  h += 10 * sstep(110, 320, ax);
  // tall castle hills far up the valley
  // far closing hills behind the valley
  return h;
};

export const FIELD_GLSL = `
float riverXg(float z){ return z > -25.0 ? 0.0 : 2.6*sin((z+25.0)*0.014)*min(1.0,(-25.0-z)/60.0); }
float riverHalfg(float z){ return 10.5; }
vec3 surf(vec3 wp, vec3 wn, vec2 uv){
  if(length(wp - cameraPosition) > 900.0) discard;
  float xr = riverXg(wp.z);
  float dx = wp.x - xr; float ax = abs(dx); float side = dx<0.0?-1.0:1.0;
  float hw = riverHalfg(wp.z);
  vec3 grass = hexc(126.,176.,78.);
  // painterly grass base
  float n = fbm(wp.xz*0.08);
  float n2 = fbm(wp.xz*0.6+7.0);
  vec3 col = mix(hexc(112.,166.,70.), hexc(150.,196.,92.), n);
  col = mix(col, col*0.9, smoothstep(0.55,0.8,n2)*0.5);
  // patchwork fields beyond a grass strip
  float q = ax - hw - 3.0;
  if(q>0.0){
    float rowH = 30.0;
    float zz = wp.z + q*0.5*side;
    float row = floor(zz/rowH);
    float off = h11(row*3.7+side*11.0)*26.0;
    float cw = 26.0 + h11(row*5.1+side)*16.0;
    float colI = floor((q+off)/cw);
    vec2 cell = vec2(row, colI);
    float hh = h21(cell + side*37.0);
    vec3 pc;
    if(hh<0.14) pc = hexc(220.,195.,94.);       // wheat yellow
    else if(hh<0.22) pc = hexc(199.,176.,112.);  // ochre
    else if(hh<0.40) pc = hexc(141.,196.,112.);  // light green
    else if(hh<0.60) pc = hexc(125.,181.,92.);   // mid green #7db55c
    else if(hh<0.68) pc = hexc(203.,177.,113.);  // tan
    else if(hh<0.86) pc = hexc(118.,176.,86.);
    else pc = hexc(150.,198.,98.);
    // stripes in some fields
    float h2 = h21(cell*1.7+3.0);
    if(h2>0.72){
      float sc = (h2>0.8) ? zz*0.9 : (q+zz*0.3)*0.8;
      float st = smoothstep(0.35,0.5,abs(fract(sc)-0.5));
      pc = mix(pc, pc*0.92, st*0.9);
    }
    pc *= 0.97 + 0.05*fbm(wp.xz*0.08+cell*3.0);
    // soft boundary between patches
    float fy = fract(zz/rowH), fx = fract((q+off)/cw);
    float bd = min(min(fy,1.0-fy)*rowH, min(fx,1.0-fx)*cw);
    float edge = smoothstep(0.0, 0.8, bd);
    // soft dappled spots
    pc = mix(pc, pc*1.04+0.02, smoothstep(0.72,0.78,vnoise(wp.xz*0.5+cell*7.0))*0.5);
    col = mix(mix(col, pc, 0.5), pc, edge);
  }
  // sandy bank edge
  float bank = smoothstep(hw+1.3, hw+0.6, ax);
  col = mix(col, hexc(164.,187.,127.), smoothstep(hw+3.0, hw+1.2, ax)*0.8);
  col = mix(col, hexc(206.,196.,170.), bank);
  // wet dark under water level (channel bottom)

  // distance haze is handled by fog
  col *= vec3(0.95, 1.04, 0.97);
  return col;
}`;

export const makeTerrain = () => {
  const size = 2400, seg = 360;
  const geo = new THREE.PlaneGeometry(size, size, seg, seg);
  geo.rotateX(-Math.PI / 2);
  // denser near origin: remap positions with a power curve
  const pos = geo.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i), z = pos.getZ(i);
    const fx = x / (size / 2), fz = z / (size / 2);
    x = Math.sign(fx) * Math.pow(Math.abs(fx), 2.2) * (size / 2);
    z = Math.sign(fz) * Math.pow(Math.abs(fz), 2.2) * (size / 2);
    pos.setXYZ(i, x, terrainH(x, z), z);
  }
  geo.computeVertexNormals();
  const mat = proceduralLambert(FIELD_GLSL);
  const m = new THREE.Mesh(geo, mat);
  m.receiveShadow = true;
  return m;
};

// Water surface: flat ribbon following the river
export const makeWater = () => {
  const len = 1400, segZ = 700;
  const pts: number[] = [], uvs: number[] = [], idx: number[] = [];
  for (let i = 0; i <= segZ; i++) {
    const z = 120 - (i / segZ) * len;
    const xr = riverX(z), hw = riverHalf(z) + 0.6;
    pts.push(xr - hw, 0, z, xr + hw, 0, z);
    uvs.push(0, (120 - z) / 20, 1, (120 - z) / 20);
    if (i < segZ) { const a = i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  const uTime = { value: 0 };
  const mat = proceduralLambert(
    `vec3 surf(vec3 wp, vec3 wn, vec2 uv){
      if(length(wp - cameraPosition) > 900.0) discard;
      float u = uv.x; float v = uv.y;
      float c = abs(u-0.5)*2.0;
      vec3 centre = hexc(128.,166.,196.); vec3 mid = hexc(160.,193.,218.); vec3 edge = hexc(166.,202.,204.);
      vec3 col = mix(centre, mid, step(0.42, c + 0.06*sin(v*1.3)));
      col = mix(col, edge, step(0.9, c));
      // long soft flow bands
      float s = fbm(vec2(u*7.0, v*0.9 - uTime*0.35));
      col = mix(col, col*1.06+0.015, smoothstep(0.5,0.72,s)*0.7);
      col = mix(col, col*0.93, smoothstep(0.62,0.4,s)*0.4);
      // white ripple dashes
      float s2 = vnoise(vec2(u*34.0, v*5.0 - uTime*1.1));
      float dash = smoothstep(0.955,0.97,s2);
      col = mix(col, vec3(0.96,0.98,1.0), dash*0.7);
      // V foam lines behind the piers (downstream, z>0)
      float jets = 0.0;
      for(int i=0;i<2;i++){
        float px = i==0 ? -8.4 : 8.4;
        float sgn = i==0 ? -1.0 : 1.0;
        float dz = wp.z - 5.6;
        if(dz>0.0 && dz<9.0){
          float cx = px + sgn*(0.15 + 0.58*dz - 0.012*dz*dz);
          float w = 0.9*(1.0 - dz/10.0) + 0.1;
          float d1 = abs(wp.x - cx);
          float fl = smoothstep(w, w*0.7, d1) * smoothstep(9.0, 3.0, dz);
          jets = max(jets, fl);
        }
      }
      // soft light reflection of the arch opening just downstream
      // crisp dark band under the bridge with a light ellipse coming through the arch
      // very dark under the deck, lighter curved shadow band in front of it
      float under = step(-4.5, wp.z) * step(wp.z, 4.0);
      float edgeZ = 7.2 + 1.2*cos(wp.x*0.21);
      float band = step(4.0, wp.z) * step(wp.z, edgeZ);
      float ell = 1.0 - smoothstep(0.85, 1.0, length(vec2(wp.x/5.2, (wp.z-5.8)/1.4)));
      col = mix(col, col*0.85, band*(1.0-ell*0.9));
      col = mix(col, hexc(14.,32.,62.), under);
      col = mix(col, hexc(242.,247.,251.), jets);
      col *= 0.9;
      col = mix(vec3(dot(col, vec3(0.299,0.587,0.114))), col, 1.3);
      col = mix(col, hexc(166.,207.,212.), smoothstep(60.0, 940.0, length(wp - cameraPosition))*0.4);
      return col;
    }`,
    { uTime },
    {},
    0.1
  );
  const m = new THREE.Mesh(g, mat);
  m.receiveShadow = true;
  m.userData.uTime = uTime;
  return m;
};

// ---- far layer hills (castle hills + closing hills), simple green with haze ----
export const farHillH = (x: number, z: number) => {
  const ax = Math.abs(x);
  let h = 70 * sstep(55, 140, ax) * sstep(-560, -800, z) * (1 - 0.45 * sstep(220, 420, ax));
  h += Math.min(16, Math.max(0, ax - 12) * 0.22);
  h += 40 * sstep(-900, -1250, z) * (0.7 + 0.3 * Math.sin(x * 0.008 + 0.7));
  h += 6 * Math.sin(x * 0.03) * Math.sin(z * 0.02);
  return h;
};
export const makeFarHills = () => {
  const g = new THREE.PlaneGeometry(3200, 2100, 220, 150);
  g.rotateX(-Math.PI / 2);
  g.translate(0, 0, -1550);
  const pos = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < pos.count; i++) pos.setY(i, farHillH(pos.getX(i), pos.getZ(i)));
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, proceduralLambert(`vec3 surf(vec3 wp, vec3 wn, vec2 uv){
    float n = fbm(wp.xz*0.02);
    vec3 c = mix(hexc(126.,184.,96.), hexc(158.,204.,118.), n);
    // tree dapple on slopes
    float t = smoothstep(0.55,0.75,vnoise(wp.xz*0.12));
    c = mix(c, hexc(84.,140.,72.), t*0.55*smoothstep(8.0,30.0,wp.y));
    return c;
  }`));
  return m;
};
