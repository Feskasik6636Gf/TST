// Continuous 2D character rig for the Blender pipeline: every facial feature and body part is a number,
// so poses can be keyed and interpolated (ease, overshoot, anticipation) instead of swapping drawings.
import { G, V, INK, HEAD, headShape, brushOutline, smoothClosed, blobFill, limb, foot, STYLE, path, drawBeardWedge } from "../engine/toon2d";
import { Look, glassProp, weakTubeProp, drawHat, CW, CH, FOOT } from "./person";

export type RigState = {
  x: number; bob: number; lean: number; sq: number;            // body offset px, vertical bob px, lean rad, squash (1 = rest, <1 squashed)
  headTilt: number; headSq: number; turn: number;               // head rotation rad, head squash, 3/4 turn -1..1
  lid: number; wide: number; lookX: number; lookY: number;      // lid 0 open .. 1 closed, wide 0 normal .. 1 round shocked eyes
  browLY: number; browRY: number; browLT: number; browRT: number; // brow height (-1 down .. 1 up) and tilt (-1 angry .. 1 sad)
  mOpen: number; mSmile: number; mWide: number; mSkew: number;  // mouth open 0..1, smile -1..1, width, smirk skew -1..1
  shL: number; elL: number; shR: number; elR: number;           // arm angles
  drink: number; glassLevel: number; glassOn: number;           // glass at the mouth (0..1), liquid level, glass in right hand (0/1)
  sweat: number; medal: number;
  glassKind: number; holdL: number; walk: number;              // 0 cloudy 1 clear 2 fizz 3 empty; left-hand prop (1 weak tube); walk cycle phase
};
export const REST: RigState = { x: 0, bob: 0, lean: 0, sq: 1, headTilt: 0.12, headSq: 1, turn: 0.15, lid: 0.35, wide: 0, lookX: 0, lookY: 0, browLY: 0, browRY: 0, browLT: 0, browRT: 0, mOpen: 0, mSmile: 0, mWide: 1, mSkew: 0, shL: 0.25, elL: -0.15, shR: 0.25, elR: -0.15, drink: 0, glassLevel: 1, glassOn: 0, sweat: 0, medal: 0, glassKind: 0, holdL: 0, walk: 0 };

// ---------- easing ----------
export type Ease = "io" | "out" | "in" | "back" | "lin" | "hold";
const E = (e: Ease, k: number) => {
  if (e === "lin") return k;
  if (e === "in") return k * k * k;
  if (e === "out") return 1 - Math.pow(1 - k, 3);
  // overshoot then settle, with a smooth start (the old back-out moved 57% in the first frame and read as a teleport)
  if (e === "back") { const io = (x: number) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2); return k < 0.7 ? 1.1 * io(k / 0.7) : 1.1 - 0.1 * io((k - 0.7) / 0.3); }
  if (e === "hold") return k < 1 ? 0 : 1;
  return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
};
export type Key = { f: number; e?: Ease; s: Partial<RigState> };
// Each field interpolates between the keys that set it, with the easing of the arriving key.
export const evalTrack = (keys: Key[], f: number): RigState => {
  const out: any = { ...REST };
  for (const name of Object.keys(REST) as (keyof RigState)[]) {
    let ks = keys.filter((k) => k.s[name] !== undefined).sort((p, q) => p.f - q.f);
    if (!ks.length) continue;
    if (ks[0].f > 0) { const prev = Math.max(0, Math.min(ks[0].f - 8, Math.max(0, ...keys.filter((k) => k.f < ks[0].f).map((k) => k.f)))); ks = [{ f: prev, s: { [name]: (REST as any)[name] } }, ...ks]; }
    if (f <= ks[0].f) { out[name] = ks[0].s[name]; continue; }
    let done = false;
    for (let i = 0; i < ks.length - 1; i++) {
      const a = ks[i], b = ks[i + 1];
      if (f >= a.f && f <= b.f) { const k = (f - a.f) / Math.max(1, b.f - a.f); const e = E(b.e || "io", k); out[name] = (a.s[name] as number) + ((b.s[name] as number) - (a.s[name] as number)) * e; done = true; break; }
    }
    if (!done) out[name] = ks[ks.length - 1].s[name];
  }
  return out as RigState;
};
// procedural life on top: breathing, blinks (5 frames), eye darts
export const addLife = (s: RigState, f: number, seed: number, blinks: number[] = []): RigState => {
  const t = f / 30;
  const r = { ...s };
  r.sq *= 1 + 0.012 * Math.sin(t * 2.6 + seed);
  r.bob += 2.5 * Math.sin(t * 2.6 + seed);
  r.headTilt += 0.015 * Math.sin(t * 1.7 + seed * 2);
  for (const b of blinks) { const d = f - b; if (d >= 0 && d < 5) r.lid = Math.max(r.lid, [0.6, 1, 1, 0.7, 0.4][d]); }
  const dart = Math.floor((t + seed) / 0.9); const ph = ((t + seed) % 0.9) / 0.9;
  if (r.wide < 0.3) { r.lookX += 0.12 * Math.sin(dart * 12.9898) * (ph < 0.85 ? 1 : 1 - (ph - 0.85) / 0.15); }
  return r;
};

// ---------- drawing ----------
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const drawFaceC = (g: G, cx: number, cy: number, Rw: number, s: RigState, mustache: boolean, moustacheCol = "#1c181f") => {
  const ex = Rw * 0.3 * (1 - Math.abs(s.turn) * 0.1), ey = cy - Rw * 0.05, ox = s.turn * Rw * 0.24;
  g.save(); g.strokeStyle = INK; g.fillStyle = INK; g.lineCap = "round"; g.lineJoin = "round";
  // eyes: black oval under a lid line; "wide" grows a white round eye with a dot pupil (overshoot-friendly)
  for (const sx of [-1, 1]) {
    const x = cx + ox + sx * ex, y = ey;
    const px = s.lookX * Rw * 0.06, py = s.lookY * Rw * 0.04;
    const w = s.wide;
    if (w > 0.02) {
      const rr = Rw * lerp(0.1, 0.15, Math.min(1.3, w));
      g.save(); g.globalAlpha = Math.min(1, w * 2.2); g.fillStyle = "#ffffff"; g.lineWidth = Rw * 0.04;
      g.beginPath(); g.ellipse(x, y, rr, rr * 1.06, 0, 0, 7); g.fill(); g.stroke(); g.fillStyle = INK;
      g.beginPath(); g.arc(x + px, y + py, Rw * lerp(0.07, 0.045, Math.min(1, w)), 0, 7); g.fill(); g.restore();
    }
    if (w < 0.6) {
      g.save(); g.globalAlpha = 1 - Math.max(0, (w - 0.1) / 0.5);
      const lid = Math.min(1, Math.max(0, s.lid));
      const ly = lerp(y - Rw * 0.115, y + Rw * 0.035, lid);
      if (lid < 0.96) { g.save(); g.beginPath(); g.rect(x - Rw * 0.2, ly, Rw * 0.4, Rw * 0.4); g.clip(); g.fillStyle = "#231c1f"; g.beginPath(); g.ellipse(x + px, y + Rw * 0.01 + py * 0.5, Rw * 0.1, Rw * 0.12, 0, 0, 7); g.fill(); g.restore(); }
      g.lineWidth = Rw * 0.05;
      g.beginPath(); g.moveTo(x - Rw * 0.15, ly + Rw * 0.012); g.quadraticCurveTo(x, ly - Rw * 0.025 * (1 - lid), x + Rw * 0.15, ly + Rw * 0.012); g.stroke();
      g.restore();
    }
  }
  // brows: thick bars; height and tilt per side
  for (const sx of [-1, 1]) {
    const by = ey - Rw * 0.135 - (sx < 0 ? s.browLY : s.browRY) * Rw * 0.12 - s.wide * Rw * 0.06;
    const tl = sx < 0 ? s.browLT : s.browRT;
    const xc = cx + ox + sx * ex, x0 = xc - sx * Rw * 0.17, x1 = xc + sx * Rw * 0.19;
    const y0 = by + tl * Rw * 0.09, y1 = by - tl * Rw * 0.07, th = Rw * 0.085;
    g.beginPath(); g.moveTo(x0, y0); g.quadraticCurveTo((x0 + x1) / 2, (y0 + y1) / 2 - th * 1.3, x1, y1 - th * 0.2); g.lineTo(x1, y1); g.lineTo(x0, y0 + th * 0.1); g.closePath(); g.fill(); g.lineWidth = Rw * 0.03; g.stroke();
  }
  // mouth: open dark shape with smile curve, width and smirk skew
  const my = cy + Rw * (mustache ? 0.44 : 0.34), mx = cx + ox + s.mSkew * Rw * 0.06, hw = Rw * (0.13 + 0.06 * Math.max(0, s.mOpen)) * s.mWide;
  const lc = -s.mSmile * Rw * 0.08 - s.mSkew * Rw * 0.06, rc = -s.mSmile * Rw * 0.08 + s.mSkew * Rw * 0.06;
  const op = Math.max(0, s.mOpen) * Rw * 0.34;
  g.lineWidth = Rw * 0.045;
  if (op < Rw * 0.015) { g.beginPath(); g.moveTo(mx - hw, my + lc); g.quadraticCurveTo(mx, my + s.mSmile * Rw * 0.07, mx + hw, my + rc); g.stroke(); }
  else {
    g.beginPath(); g.moveTo(mx - hw, my + lc); g.quadraticCurveTo(mx, my + s.mSmile * Rw * 0.05 - op * 0.15, mx + hw, my + rc);
    g.quadraticCurveTo(mx + hw * 0.6, my + op, mx, my + op * 1.05); g.quadraticCurveTo(mx - hw * 0.6, my + op, mx - hw, my + lc); g.closePath(); g.fill();
    if (op > Rw * 0.08) { g.fillStyle = "#d9677a"; g.beginPath(); g.ellipse(mx, my + op * 0.78, hw * 0.55, op * 0.2, 0, 0, 7); g.fill(); g.fillStyle = INK; }
  }
  // walrus moustache: ends follow the smile and the skew
  if (mustache) {
    const m0 = cy + Rw * 0.36, uL = Math.max(-0.4, s.mSmile + s.mSkew * -0.5), uR = Math.max(-0.4, s.mSmile + s.mSkew * 0.8);
    const eL = m0 + Rw * (0.08 - 0.26 * uL), eR = m0 + Rw * (0.08 - 0.26 * uR), c = cx + ox;
    g.fillStyle = moustacheCol; g.lineWidth = Rw * 0.02;
    g.beginPath(); g.moveTo(c, m0 - Rw * 0.14);
    g.bezierCurveTo(c - Rw * 0.25, m0 - Rw * 0.22, c - Rw * 0.5, m0 - Rw * 0.05 - Rw * 0.2 * Math.max(0, uL), c - Rw * 0.5, eL);
    g.bezierCurveTo(c - Rw * 0.3, m0 + Rw * 0.02 - Rw * 0.06 * Math.max(0, uL), c - Rw * 0.12, m0 + Rw * 0.04 + s.mOpen * Rw * 0.03, c, m0 - Rw * 0.02 + s.mOpen * Rw * 0.04);
    g.bezierCurveTo(c + Rw * 0.12, m0 + Rw * 0.04 + s.mOpen * Rw * 0.03, c + Rw * 0.3, m0 + Rw * 0.02 - Rw * 0.06 * Math.max(0, uR), c + Rw * 0.5, eR);
    g.bezierCurveTo(c + Rw * 0.5, m0 - Rw * 0.05 - Rw * 0.2 * Math.max(0, uR), c + Rw * 0.25, m0 - Rw * 0.22, c, m0 - Rw * 0.14);
    g.fill(); g.stroke();
  }
  if (s.sweat > 0.05) { g.globalAlpha = Math.min(1, s.sweat); g.fillStyle = "#9bd0f0"; g.lineWidth = Rw * 0.025; g.beginPath(); const sx0 = cx + Rw * 0.62, sy0 = cy - Rw * 0.45; g.moveTo(sx0, sy0 - Rw * 0.12); g.quadraticCurveTo(sx0 + Rw * 0.09, sy0, sx0, sy0 + Rw * 0.05); g.quadraticCurveTo(sx0 - Rw * 0.09, sy0, sx0, sy0 - Rw * 0.12); g.fill(); g.stroke(); g.globalAlpha = 1; }
  g.restore();
};

export const drawRig = (g: G, look: Look, s: RigState, bodyFn: (g: G, cx: number, top: number, bw: number, bh: number, look: Look) => void, armPtsFn: (sx: number, sy: number, side: number, a: { sh: number; el: number }) => V[]) => {
  const cx = CW / 2 + s.x;
  const Rw = look.headR || 190, bw = look.bodyW || 250, bh = (look.bodyH || 440) * s.sq;
  const top = 430 + (440 - bh) + s.bob;
  g.save();
  g.translate(cx, FOOT); g.rotate(s.lean); g.translate(-cx, -FOOT);
  // legs
  const legTop = top + bh * 0.92, lc = look.trousers || INK;
  const wph = s.walk * Math.PI * 2, wa = s.walk ? 1 : 0;
  const sL = Math.sin(wph) * 70 * wa, sR = -sL, lL = Math.max(0, Math.cos(wph)) * 28 * wa, lR = Math.max(0, -Math.cos(wph)) * 28 * wa;
  if (look.skirt) {
    blobFill(g, smoothClosed([[cx - bw * 0.36, legTop - 40], [cx + bw * 0.36, legTop - 40], [cx + bw * 0.62, FOOT - 40], [cx, FOOT - 30], [cx - bw * 0.62, FOOT - 40]], 10), look.skirt, { outline: 12, shade: "rgba(40,20,30,0.22)", seed: look.seed + 9 });
  } else {
    limb(g, [[cx - 36, legTop], [cx - 50 + sL * 0.5, (legTop + FOOT) / 2 - lL], [cx - 44 + sL, FOOT - lL]], 14, { color: lc });
    limb(g, [[cx + 36, legTop], [cx + 52 + sR * 0.5, (legTop + FOOT) / 2 - lR], [cx + 48 + sR, FOOT - lR]], 14, { color: lc });
  }
  foot(g, cx - 44 + sL, FOOT + 3 - lL, 14, -1); foot(g, cx + 48 + sR, FOOT + 3 - lR, 14, 1);
  // body (squash/stretch keeps the width-height product roughly constant)
  g.save(); g.translate(cx, legTop); g.scale(1 / Math.sqrt(s.sq), 1); g.translate(-cx, -legTop);
  bodyFn(g, cx, top, bw, bh / 1, look);
  g.restore();
  const arm = (side: number, sh: number, el: number, hold?: (gg: G, x: number, y: number) => void) => {
    const pts = armPtsFn(cx + side * bw * 0.42, top + 60, side, { sh, el });
    limb(g, pts, 15); const h = pts[2]; g.fillStyle = INK; g.beginPath(); g.arc(h[0], h[1], 16, 0, 7); g.fill();
    if (hold) hold(g, h[0], h[1]);
  };
  arm(-1, s.shL, s.elL, s.holdL > 0.5 ? weakTubeProp : undefined);
  const hy = top - Rw * 0.82;
  if (s.medal > 0.5) { const mx = cx - bw * 0.22, my = top + 120; g.fillStyle = "#c33a3a"; g.strokeStyle = INK; g.lineWidth = 6; g.beginPath(); g.moveTo(mx - 18, my - 50); g.lineTo(mx + 18, my - 50); g.lineTo(mx + 12, my); g.lineTo(mx - 12, my); g.closePath(); g.fill(); g.stroke(); g.fillStyle = "#e9b93c"; g.beginPath(); g.arc(mx, my + 32, 36, 0, 7); g.fill(); g.stroke(); g.fillStyle = INK; g.font = "bold 24px Georgia"; g.textAlign = "center"; g.fillText("1854", mx, my + 41); }
  // head with squash/stretch and tilt around the neck
  g.save(); g.translate(cx, hy + Rw * 0.8); g.rotate(s.headTilt - 0.12); g.scale(1 / Math.sqrt(s.headSq), s.headSq); g.translate(-cx, -(hy + Rw * 0.8));
  const shape = headShape(look.seed, 1.07); const pts = smoothClosed(shape, 16).map(([x, y]) => [cx + x * Rw, hy + y * Rw * 0.98] as V);
  g.fillStyle = HEAD; path(g, pts); g.fill();
  g.save(); path(g, pts); g.clip(); g.fillStyle = STYLE.shade; g.beginPath(); g.rect(cx - Rw * 2, hy - Rw * 2, Rw * 4, Rw * 4); g.ellipse(cx - Rw * 0.1, hy - Rw * 0.12, Rw, Rw * 0.98, 0, 0, Math.PI * 2, true); g.fill(); g.restore();
  if (look.hair === "side" || look.hair === "curly") { g.fillStyle = look.hairColor || "#5a3a28"; g.beginPath(); g.ellipse(cx - Rw * 0.1, hy - Rw * 0.78, Rw * 0.85, Rw * 0.32, -0.08, Math.PI, 0); g.fill();
    if (look.hair === "curly") for (let i = 0; i < 7; i++) { g.beginPath(); g.arc(cx - Rw * 0.7 + i * Rw * 0.23, hy - Rw * 0.8, Rw * 0.16, 0, 7); g.fill(); } }
  brushOutline(g, pts, Rw * STYLE.outlineK, { seed: look.seed, minK: STYLE.minK, shadowDir: [0.7, 0.71] });
  if (look.sideburns) for (const sd of [-1, 1]) {
    const pp: V[] = [];
    for (let i = 0; i <= 8; i++) { const a0 = -0.62 + (i / 8) * 0.82; pp.push([cx + sd * Math.cos(a0) * Rw * (1.08 + 0.06 * Math.sin(i * 2.1)), hy + Math.sin(a0) * Rw * 0.98]); }
    for (let i = 8; i >= 0; i -= 2) { const a0 = -0.62 + (i / 8) * 0.82; pp.push([cx + sd * Math.cos(a0) * Rw * 0.9, hy + Math.sin(a0) * Rw * 0.9 * 0.98]); }
    blobFill(g, smoothClosed(pp, 4), look.sideburns, { outline: Rw * 0.07, shade: "rgba(40,30,50,0.2)", seed: look.seed + sd, minK: 0.7 });
  }
  if (look.beard === "wedge") drawBeardWedge(g, cx + s.turn * Rw * 0.2, hy, Rw, look.seed, s.turn);
  drawFaceC(g, cx, hy, Rw, s, !!look.mustache);
  if (look.glasses) { g.strokeStyle = INK; g.lineWidth = 7; for (const sg of [-1, 1]) { g.beginPath(); g.arc(cx + s.turn * Rw * 0.24 + sg * Rw * 0.3, hy - Rw * 0.02, Rw * 0.18, 0, 7); g.stroke(); } }
  drawHat(g, look, cx, hy, Rw);
  g.restore();
  // right arm, one continuous limb: forward kinematics from shR/elR, and while drinking the hand travels to the mouth
  // along an eased path solved with 2-bone IK (same elbow side as the FK pose) so it never jumps; drawn over the face
  {
    const sx = cx + bw * 0.42, sy = top + 60, l = 125;
    const fk = armPtsFn(sx, sy, 1, { sh: s.shR, el: s.elR });
    const dk = Math.max(0, s.drink);
    let pts = fk;
    if (dk > 0) {
      const tx = cx + Rw * 0.2 + 40, ty = hy + Rw * 0.55 + 50;
      // curved path: hand goes out-and-up first, then in to the mouth (arc, not a straight slide)
      const bx = (fk[2][0] + tx) / 2 + 60, by = Math.min(fk[2][1], ty) - 40;
      const u = Math.min(dk, 1.15), iu = 1 - u;
      const hx = iu * iu * fk[2][0] + 2 * iu * u * bx + u * u * tx, hyy = iu * iu * fk[2][1] + 2 * iu * u * by + u * u * ty;
      let dx = hx - sx, dy = hyy - sy; let d = Math.hypot(dx, dy); const dm = Math.min(d, 2 * l - 1); const ux = dx / d, uy = dy / d;
      const beta = Math.acos(Math.min(1, dm / (2 * l)));
      const side0 = Math.sign((fk[2][0] - sx) * (fk[1][1] - sy) - (fk[2][1] - sy) * (fk[1][0] - 8 - sx)) || 1;
      const rot = (vx: number, vy: number, a0: number) => [vx * Math.cos(a0) - vy * Math.sin(a0), vx * Math.sin(a0) + vy * Math.cos(a0)];
      let best: V = [0, 0];
      for (const sg of [1, -1]) {
        const [ex, ey] = rot(ux, uy, sg * beta); const E: V = [sx + ex * l, sy + ey * l];
        const sd = Math.sign((hx - sx) * (E[1] - sy) - (hyy - sy) * (E[0] - sx));
        if (sd === side0) best = E;
      }
      if (best[0] === 0 && best[1] === 0) { const [ex, ey] = rot(ux, uy, beta); best = [sx + ex * l, sy + ey * l]; }
      pts = [[sx, sy], [best[0] + 8, best[1]], [sx + ux * dm, sy + uy * dm]];
    }
    limb(g, pts, 15); const h = pts[2]; g.fillStyle = INK; g.beginPath(); g.arc(h[0], h[1], 16, 0, 7); g.fill();
    if (s.glassOn > 0.5) {
      const e = Math.min(1, dk);
      g.save(); g.translate(h[0] - 40 * e, h[1] - 10 * e); g.rotate(-1.3 * Math.min(1.1, dk)); glassProp((["cloudy", "clear", "fizz", "empty"] as const)[Math.round(s.glassKind)] || "cloudy", s.glassKind < 0.5, s.glassLevel)(g, 0, 0); g.restore();
    }
  }
  g.restore();
};
export { CW, CH };
