import * as THREE from "three";
import { proceduralLambert } from "../../engine/mat";

export const DECK_Y = 8.5;
export const DECK_Z0 = -4.5; // far edge
export const DECK_Z1 = 4.0; // near edge
// arches: [centerX, halfSpan, rise]  springing at y=-0.6
export const ARCHES: [number, number, number][] = [
  [0, 6.7, 6.4],
  [-15.7, 5.6, 5.0],
  [15.7, 5.6, 5.0],
  [-29.7, 5.2, 4.6],
  [29.7, 5.2, 4.6],
  [-42.9, 4.8, 4.2],
  [42.9, 4.8, 4.2],
];
const SPRING = -0.6;

const ARCH_GLSL = `
const int NA = 7;
vec3 ARC[7] = vec3[7](vec3(0.,6.7,6.4),vec3(-15.7,5.6,5.0),vec3(15.7,5.6,5.0),vec3(-29.7,5.2,4.6),vec3(29.7,5.2,4.6),vec3(-42.9,4.8,4.2),vec3(42.9,4.8,4.2));
// returns (ringDist, angle) for nearest arch
vec2 archRing(vec2 p){
  float best=1e3; float ang=0.0;
  for(int i=0;i<NA;i++){
    vec3 a=ARC[i]; vec2 q=vec2((p.x-a.x)/a.y,(p.y+0.6)/a.z);
    if(q.y<0.0) continue;
    float r=length(q); float d=(r-1.0)*min(a.y,a.z);
    if(abs(d)<abs(best)){ best=d; ang=atan(q.y,q.x); }
  }
  return vec2(best,ang);
}
float blocks(vec2 p, float rowH, float len, out vec2 cell){
  float row=floor(p.y/rowH);
  float off = mod(row,2.0)*0.5*len + h11(row*1.3)*0.3*len;
  float colI=floor((p.x+off)/len);
  cell=vec2(row,colI);
  float fy=fract(p.y/rowH), fx=fract((p.x+off)/len);
  float d=min(min(fy,1.0-fy)*rowH, min(fx,1.0-fx)*len);
  return d;
}
`;

const STONE_GLSL = `${ARCH_GLSL}
vec3 surf(vec3 wp, vec3 wn, vec2 uv){
  vec3 an=abs(wn);
  vec2 p; bool front=false;
  if(an.z>0.7){ p=wp.xy; front=true; }
  else if(an.y>0.7){ p=vec2(wp.x, wp.z); }
  else { p=vec2(wp.z, wp.y); }
  vec2 cell;
  float d=blocks(p, 0.62, 1.25, cell);
  float hh=h21(cell);
  vec3 base = mix(hexc(196.,182.,170.), hexc(214.,200.,184.), hh);
  base = mix(base, hexc(178.,170.,176.), step(0.82,hh)*0.6);
  // voussoir ring around arches on faces
  if(front){
    vec2 ar=archRing(wp.xy);
    if(ar.x>-0.05 && ar.x<0.85){
      float seg=floor(ar.y*18.0/3.14159);
      float fa=fract(ar.y*18.0/3.14159);
      hh=h11(seg*7.7);
      base=mix(hexc(214.,204.,192.),hexc(226.,216.,202.),hh);
      d=min(min(fa,1.0-fa)*1.2, min(ar.x+0.05, 0.85-ar.x));
    }
  }
  // arch intrados: deep navy shade (as in the reference)
  if(!front && wn.y<0.5 && abs(wp.x)<56.0 && wp.y<8.0){
    float k = clamp((wp.y+0.6)/7.0,0.0,1.0);
    vec3 dk = mix(hexc(30.,56.,78.), hexc(16.,36.,56.), k);
    return mix(dk, dk*0.8, (1.0-smoothstep(0.0,0.05,d))*0.6);
  }
  float mortar = 1.0-smoothstep(0.0,0.055,d);
  vec3 col = mix(base, hexc(120.,104.,100.), mortar*0.85);
  col *= 0.93+0.1*fbm(wp.xy*1.3+wp.z);
  // dirt toward the waterline
  col = mix(col, col*vec3(0.78,0.84,0.8), smoothstep(2.0,-0.5,wp.y)*0.7);
  return col;
}`;

const DECK_GLSL = `
vec3 surf(vec3 wp, vec3 wn, vec2 uv){
  if(wn.y<0.5){ return hexc(190.,176.,164.); }
  vec2 p=vec2(wp.x, wp.z);
  float plaza = step(-9.5, wp.x)*step(wp.x, 5.0);
  if(plaza<0.5){ float rr=floor(p.y/0.42); float oo=mod(rr,2.0)*0.42; float cc=floor((p.x+oo)/0.84); float fy2=fract(p.y/0.42), fx2=fract((p.x+oo)/0.84); float d2=min(min(fy2,1.0-fy2)*0.42,min(fx2,1.0-fx2)*0.84); float h2=h21(vec2(rr,cc)); vec3 b2=mix(hexc(226.,200.,158.),hexc(236.,212.,172.),h2); return mix(b2, hexc(160.,132.,108.), (1.0-smoothstep(0.0,0.03,d2))*0.4); }
  float row=floor(p.y/1.0);
  float off=mod(row,2.0)*0.78;
  float colI=floor((p.x+off)/1.55);
  float fy=fract(p.y/1.0), fx=fract((p.x+off)/1.55);
  float d=min(min(fy,1.0-fy)*1.0, min(fx,1.0-fx)*1.55);
  float hh=h21(vec2(row,colI));
  vec3 base=mix(hexc(226.,207.,162.),hexc(234.,215.,172.),hh);
  base=mix(base,hexc(210.,184.,146.),step(0.8,hh));
  // speckles/stains
  // occasional crack line
  if(hh>0.86){ float cr=abs(fx*1.55*0.7 - fy + 0.15*sin(fx*9.0)); base=mix(base, hexc(120.,98.,84.), (1.0-smoothstep(0.0,0.025,cr))*step(0.2,fx)*step(fx,0.8)); }
  float mortar=1.0-smoothstep(0.0,0.045,d);
  vec3 col=mix(base, hexc(150.,120.,96.), mortar*0.7);
  col*=0.95+0.07*fbm(p*0.7);
  return col;
}`;

export const makeBridge = () => {
  const grp = new THREE.Group();
  // body with arch holes, extruded along z
  const s = new THREE.Shape();
  s.moveTo(-60, -3);
  s.lineTo(60, -3);
  s.lineTo(60, DECK_Y - 0.35);
  s.lineTo(-60, DECK_Y - 0.35);
  s.lineTo(-60, -3);
  for (const [cx, hs, rise] of ARCHES) {
    const h = new THREE.Path();
    h.moveTo(cx - hs, -3);
    h.lineTo(cx - hs, SPRING);
    const N = 40;
    for (let i = 1; i <= N; i++) {
      const a = Math.PI - (i / N) * Math.PI;
      h.lineTo(cx + Math.cos(a) * hs, SPRING + Math.sin(a) * rise);
    }
    h.lineTo(cx + hs, -3);
    h.lineTo(cx - hs, -3);
    s.holes.push(h);
  }
  const body = new THREE.ExtrudeGeometry(s, { depth: DECK_Z1 - DECK_Z0 - 0.4, bevelEnabled: false, curveSegments: 40 });
  body.translate(0, 0, DECK_Z0 + 0.2);
  const stone = proceduralLambert(STONE_GLSL);
  const bm = new THREE.Mesh(body, stone);
  bm.castShadow = bm.receiveShadow = true;
  grp.add(bm);
  // deck slab (slight overhang, string course)
  const deckMat = proceduralLambert(DECK_GLSL);
  const deck = new THREE.Mesh(new THREE.BoxGeometry(120, 0.45, DECK_Z1 - DECK_Z0 + 0.3), deckMat);
  deck.position.set(0, DECK_Y - 0.225, (DECK_Z0 + DECK_Z1) / 2);
  deck.castShadow = deck.receiveShadow = true;
  grp.add(deck);
  // far parapet
  const parMat = proceduralLambert(STONE_GLSL, {}, {}, 0.9);
  const par = new THREE.Mesh(new THREE.BoxGeometry(120, 1.05, 0.55), parMat);
  par.position.set(0, DECK_Y + 0.525, DECK_Z0 + 0.12);
  par.castShadow = par.receiveShadow = true;
  grp.add(par);
  const cope = new THREE.Mesh(new THREE.BoxGeometry(120, 0.16, 0.72), deckMat);
  cope.position.set(0, DECK_Y + 1.13, DECK_Z0 + 0.12);
  cope.castShadow = cope.receiveShadow = true;
  grp.add(cope);
  // cutwaters on both faces of the piers
  const cwMat = proceduralLambert(`${ARCH_GLSL}
vec3 surf(vec3 wp, vec3 wn, vec2 uv){
  vec3 base = hexc(226.,210.,176.);
  return mix(base*vec3(0.86,0.9,0.92), base, smoothstep(-0.5,1.2,wp.y));
}`);
  const pierXs: number[] = [];
  for (let i = 0; i < ARCHES.length; i++) {
    // gaps between arches
  }
  const sorted = [...ARCHES].sort((a, b) => a[0] - b[0]);
  for (let i = 0; i < sorted.length - 1; i++) pierXs.push((sorted[i][0] + sorted[i][1] + sorted[i + 1][0] - sorted[i + 1][1]) / 2);
  for (const px of pierXs) {
    for (const dir of [1, -1]) {
      const w = 2.4, pr = 2.4, top = 2.6;
      const sh = new THREE.Shape();
      sh.moveTo(-w / 2, 0);
      sh.lineTo(-w / 2, pr * 0.5);
      sh.lineTo(0, pr);
      sh.lineTo(w / 2, pr * 0.5);
      sh.lineTo(w / 2, 0);
      sh.lineTo(-w / 2, 0);
      const g = new THREE.ExtrudeGeometry(sh, { depth: top + 2.5, bevelEnabled: false });
      // shape in x-y => rotate so y->z (pointing out of face), extrude along y (up)
      g.rotateX(-Math.PI / 2);
      g.translate(0, -2.5, 0);
      const m = new THREE.Mesh(g, cwMat);
      m.position.set(px, 0, dir > 0 ? DECK_Z1 - 0.2 : DECK_Z0 + 0.2);
      if (dir > 0) m.rotation.y = Math.PI;
      m.castShadow = m.receiveShadow = true;
      grp.add(m);
      // pyramid cap
      // pyramid cap over the triangular prism (4-sided cone squashed to the plan)
      // pyramid cap: apex above the prism centre
      const capG = new THREE.BufferGeometry();
      const yb = top, yt = top + 1.3, zc = pr * 0.45;
      const P = [[-w / 2, yb, 0], [-w / 2, yb, pr * 0.5], [0, yb, pr], [w / 2, yb, pr * 0.5], [w / 2, yb, 0]];
      const v: number[] = [];
      for (let k = 0; k < P.length - 1; k++) v.push(...P[k], ...P[k + 1], 0, yt, zc);
      capG.setAttribute("position", new THREE.Float32BufferAttribute(v, 3));
      capG.computeVertexNormals();
      const cm = new THREE.Mesh(capG, cwMat);
      cm.material.side = THREE.DoubleSide;
      cm.position.set(px, 0, dir > 0 ? DECK_Z1 - 0.2 : DECK_Z0 + 0.2);
      cm.rotation.y = dir > 0 ? 0 : Math.PI;
      cm.castShadow = cm.receiveShadow = true;
      grp.add(cm);
    }
  }
  grp.userData.pierXs = pierXs;
  return grp;
};
