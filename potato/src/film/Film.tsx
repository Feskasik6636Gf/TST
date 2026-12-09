// "Профессор, который выпил холеру" — the whole film. Times in seconds, from the measured voice (words.ts).
import React from "react";
import { AbsoluteFill, Sequence, Audio, staticFile, useCurrentFrame, interpolate } from "remotion";
import * as THREE from "three";
import { Stage } from "../engine/Stage";
import { PostParams } from "../engine/post";
import { camAt, CamKey } from "../scenes/bridge/world";
import { buildLab, LabWorld } from "./lab";
import { buildHamburg } from "./hamburg";
import { buildMicro } from "./micro";
import { buildCity } from "./city";
import { buildField, buildRail } from "./field";
import { buildSection } from "./section";
import { FINAL_GRADE } from "../scenes/bridge/BridgeWorld";
import { glassProp, weakTubeProp, PersonPose, setClock, PETT_SOLDIER } from "./person";
import { loadModel, loadModels } from "./models";
import { drawPerson, PETTENKOFER as P_LOOK } from "./person";
import { vibrio } from "./kit";
import { Captions, groupWords } from "./Captions";
import { WORDS } from "./words";
import { box, L, flask, glowSprite } from "./kit";
import { canvasTex } from "../engine/tex";
import { setToonStyle, FILM_TOON } from "../engine/toon2d";
import { proceduralLambert } from "../engine/mat";

export const FPS = 30;
export const DUR = 58.1;
const ease = (x: number) => (x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x));
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const q2 = (t: number) => Math.floor(t * 15) / 15; // characters on twos

type ShotDef = { from: number; to: number; xin?: number; whip?: number; render: () => React.ReactElement };

const setCam = (cam: THREE.PerspectiveCamera, keys: CamKey[], t: number) => {
  const c = camAt(keys, t);
  cam.position.copy(c.p); cam.fov = c.fov; cam.updateProjectionMatrix(); cam.lookAt(c.q);
  return c;
};
const dof = (post: PostParams, d: number, range: number, far = 4, near = 2, edgeFar = 80) => { FINAL_GRADE(post); post.edgeThin = 0; post.ao = 0.42; post.aoRadius = Math.max(0.12, d * 0.09); post.lift.setRGB(0.025, 0.012, 0.025); post.shadowTint.setRGB(0.008, -0.006, 0.01); post.focus = d; post.focusRange = range; post.maxBlur = far; post.nearBlur = near; post.edgeFadeFar = edgeFar; };

// ---------- lab helpers ----------
const labScene = (opts: { berlin?: boolean; crowd?: [number, number][]; board?: "formula" | "water" | "none"; props?: (w: LabWorld) => void; keys: CamKey[]; anim: (w: LabWorld, t: number, f: number, post: PostParams) => void; t0: number }) => (
  <Stage build={(W, H) => {
    const w = buildLab(W, H, { berlin: opts.berlin, boardText: opts.board, crowd: opts.crowd });
    opts.props?.(w);
    return { scene: w.scene, camera: w.camera, ready: w.ready, update: (tt, f, post) => {
      const t = tt; // local time inside the sequence
      setClock(t + opts.t0);
      const c = setCam(w.camera, opts.keys, t);
      dof(post, c.p.distanceTo(c.q), 1.1, 1.2, 1.5, 60);
      post.bloom = 0.45; post.bloomThreshold = 0.985; post.vignette = 0.28;
      if (opts.berlin) post.saturation = 1.42;
      opts.anim(w, t, f, post);
      w.update(t + opts.t0);
    } };
  }} />
);

const idle = (t: number, k: number) => Math.sin(q2(t) * 2.1 + k) * 0.6;
const blink = (t: number, at: number[]) => (at.some((a) => Math.abs(t - a) < 0.08) ? 1 : 0);

// ---------- shots ----------
const CROWD: [number, number][] = [[-2.5, -0.7], [-1.35, -1.55], [-0.35, -2.1], [1.6, -1.95], [2.45, -1.0], [2.95, -0.25], [-3.1, 0.3]];
const crowdReact = (w: LabWorld, t: number, shock: boolean, hands = 0) => w.crowd.forEach((p, i) => {
  const sh0 = shock && t > 0.05 * i; const up = hands > 0 && (i % 2 === 0 || hands > 0.5);
  p.draw({ face: { eyes: sh0 ? "ring" : "half", brows: sh0 ? (i % 2 ? "worried" : "up") : "flat", mouth: sh0 ? "o" : (i % 3 ? "line" : "smirk"), turn: p.mesh.position.x < 0.3 ? 0.5 : -0.5, blink: blink(t, [0.7 + i * 0.37]) }, sway: idle(t, i + 3),
    armR: up ? { sh: lerp(0.3, 2.9, ease(hands * 2 - (i % 3) * 0.2)), el: lerp(-0.1, 0.15, ease(hands * 2)) } : undefined });
});

// HOOK: the professor raises a glass of live cholera before his students, then drinks.
const S1 = () => labScene({
  t0: 0, crowd: CROWD,
  keys: [[0, [0.72, 1.6, 2.05], [0.45, 1.5, 0.35], 33], [1.25, [0.7, 1.6, 1.95], [0.44, 1.5, 0.35], 32], [1.85, [0.95, 1.5, 4.4], [0.32, 1.12, 0.2], 40], [4.4, [0.8, 1.47, 3.6], [0.32, 1.18, 0.25], 38]],
  anim: (w, t) => {
    const raise = 1, tip = t < 0.12 ? 0.55 + t * 3.5 : Math.min(1, 0.97 + 0.03 * Math.sin(t * 9)), lower = ease((t - 1.12) / 0.22), lvl = Math.max(0, 1 - ease((t - 0.12) / 0.9)), drink = tip * (1 - lower);
    w.setNight(0.42);
    const pose: PersonPose = { face: { eyes: t < 1.15 ? "closed" : "half", brows: "smug", mouth: t < 1.15 ? "o" : "smirk", turn: 0.2, blink: blink(t, [2.4]) }, sway: idle(t, 0),
      armR: { sh: lerp(0.3, 1.9, raise), el: lerp(-0.1, 1.2, raise), hold: glassProp(t > 1.3 ? "empty" : "cloudy", true, lvl) }, armL: { sh: t > 2.0 && t < 3.0 ? 1.4 : 0.3, el: t > 2.0 && t < 3.0 ? 0.6 : -0.2 },
      drink: t < 1.34 ? drink : undefined, drinkFill: "cloudy", drinkLevel: lvl, headTilt: 0.22 - 0.4 * drink };
    w.pett.draw(pose);
    w.studA.draw({ face: { eyes: t > 1.4 ? "ring" : "half", brows: t > 1.4 ? "up" : "flat", mouth: t > 1.4 ? "o" : "line", turn: 0.5 }, sway: idle(t, 1) });
    w.studB.draw({ face: { eyes: t > 1.5 ? "ring" : "half", brows: t > 1.5 ? "worried" : "flat", mouth: t > 1.5 ? "o" : "line", turn: -0.5 }, sway: idle(t, 2) });
    crowdReact(w, t, t > 1.5);
  },
});

// Hamburg 1892 from above: the notice board counts the sick, crosses pop on roofs, every second townsperson falls.
const S2 = () => (
  <Stage build={(W, H) => {
    const w = buildCity(W, H, { mode: "hamburg" });
    const keys: CamKey[] = [[0, [70, 170, 150], [25, 0, -40], 42], [1.5, [44, 74, 46], [20, 6, -26], 40], [2.2, [34, 50, 26], [20, 7, -24], 38], [3.7, [29, 40, 18], [20, 6, -25], 36]];
    return { scene: w.scene, camera: w.camera, ready: w.ready, update: (t, f, post) => {
      const c = setCam(w.camera, keys, t);
      const k = ease((t - 0.25) / 1.45);
      w.update(t, { count: 17000 * k * k * (3 - 2 * k) / (1) , crosses: k, fall: ease((t - 2.25) / 0.45) }); { const d = c.p.distanceTo(c.q); const fg = w.scene.fog as THREE.Fog; fg.near = d * 0.95; fg.far = d * 3.2; } post.saturation = 1.4;
      dof(post, c.p.distanceTo(c.q), 60, 1.6, 0, 900); post.edgeThin = 260; post.bloom = 0.35; post.vignette = 0.3;
    } };
  }} />
);

const S3 = () => labScene({
  t0: 10, berlin: true,
  props: (w) => { w.pett.mesh.position.set(-0.35, 0, -1.55); w.studA.mesh.position.set(-1.9, 0, -1.2); w.studB.mesh.position.set(1.5, 0, -1.3); },
  keys: [[0, [0.1, 1.45, 4.6], [-0.25, 1.15, -0.8], 40], [0.9, [-0.15, 1.3, 2.2], [-0.25, 1.1, -0.85], 36], [1.5, [-0.25, 1.17, -0.55], [-0.25, 1.15, -0.95], 34], [1.9, [-0.25, 1.16, -0.78], [-0.25, 1.15, -0.98], 32]],
  anim: (w, t) => {
    w.pett.draw({ face: { eyes: "half", brows: "flat", mouth: "line", turn: -0.3, look: [-0.5, 0.6], blink: blink(t, [0.5]) }, sway: idle(t, 3), armL: { sh: 1.0, el: 0.9 }, armR: { sh: 0.9, el: 1.0 } });
    w.studA.draw({ face: { eyes: "half", brows: "smug", mouth: "smirk", turn: 0.4 }, sway: idle(t, 4) });
    w.studB.draw({ face: { eyes: "half", brows: "smug", mouth: "smirk", turn: -0.4 }, sway: idle(t, 5) });
  },
});

const S3b = () => (
  <Stage build={(W, H) => {
    const w = buildMicro(W, H, "eyepiece");
    return { scene: w.scene, camera: w.camera, overlay: w.overlay, overlayCamera: w.overlayCamera, update: (t, f, post) => {
      w.camera.position.set(Math.sin(t * 0.9) * 0.6, 0.2 + t * 0.15, 6 - t * 1.6); w.camera.lookAt(0, 0, -10);
      w.update(t);
      // "Нет микроба — нет болезни": vibrios shrink away
      const k = ease((t - 1.45) / 0.35);
      for (const v of w.vibrios) v.scale.setScalar((v.userData.s0 ??= v.scale.x) * (1 - k));
      dof(post, 6, 4, 4, 3, 40); post.vignette = 0.5;
    } };
  }} />
);

const S3c = () => labScene({
  t0: 15, berlin: true,
  props: (w) => { w.pett.mesh.position.set(-0.35, 0, -1.55); w.studA.mesh.position.set(-1.6, 0, 0.5); w.studB.mesh.position.set(1.3, 0, 0.6); },
  keys: [[0, [-0.2, 1.3, 0.6], [-0.3, 1.2, -1.3], 40], [1.4, [0.3, 1.6, 4.8], [-0.2, 1.25, -0.6], 40]],
  anim: (w, t) => {
    w.pett.draw({ face: { eyes: t > 0.3 ? "happy" : "half", brows: "smug", mouth: t > 0.3 ? "grin" : "smirk", turn: 0.1, blink: blink(t, [0.9]) }, sway: idle(t, 3), armR: { sh: 2.2 + Math.sin(q2(t) * 9) * 0.12, el: 0.5 }, armL: { sh: 0.4, el: 0.9 } });
    const nod = Math.sin(q2(t) * 12) > 0 ? 6 : 0;
    w.studA.draw({ face: { eyes: "happy", brows: "up", mouth: "smile", turn: 0.4 }, bob: nod, sway: idle(t, 4) });
    w.studB.draw({ face: { eyes: "happy", brows: "up", mouth: "smile", turn: -0.4 }, bob: 6 - nod, sway: idle(t, 5) });
  },
});

const S4 = () => labScene({
  t0: 20, board: "formula",
  props: (w) => {
    w.pett.mesh.position.set(3.4, 0, 0.3);
    w.studA.mesh.position.set(1.9, 0, -0.7); w.studB.mesh.position.set(3.95, 0, -0.5);
    const jarTex = canvasTex(320, 400, (g) => { g.clearRect(0, 0, 320, 400); const ink = "#3b2a16";
      g.fillStyle = "rgba(226,240,246,0.55)"; g.beginPath(); g.moveTo(60, 70); g.lineTo(60, 360); g.quadraticCurveTo(60, 385, 90, 385); g.lineTo(230, 385); g.quadraticCurveTo(260, 385, 260, 360); g.lineTo(260, 70); g.closePath(); g.fill();
      g.fillStyle = "#5a3a22"; g.beginPath(); g.moveTo(66, 150); g.bezierCurveTo(120, 135, 200, 160, 254, 142); g.lineTo(254, 358); g.quadraticCurveTo(254, 378, 230, 378); g.lineTo(90, 378); g.quadraticCurveTo(66, 378, 66, 358); g.closePath(); g.fill();
      g.fillStyle = "#3e2616"; for (let k = 0; k < 26; k++) { g.beginPath(); g.ellipse(80 + (k * 53) % 165, 175 + (k * 37) % 190, 6 + k % 4 * 2, 4 + k % 3, k, 0, 7); g.fill(); }
      g.fillStyle = "#87787d"; g.strokeStyle = ink; g.lineWidth = 4; for (const [x, y] of [[110, 300], [205, 240]]) { g.beginPath(); g.ellipse(x, y, 14, 9, 0.4, 0, 7); g.fill(); g.stroke(); }
      g.strokeStyle = "#e08a9a"; g.lineWidth = 9; g.lineCap = "round"; g.beginPath(); g.moveTo(150, 330); g.bezierCurveTo(170, 310, 190, 345, 215, 325); g.stroke();
      g.strokeStyle = "#c9a46a"; g.lineWidth = 4; g.beginPath(); g.moveTo(100, 150); g.bezierCurveTo(110, 190, 90, 220, 105, 260); g.stroke();
      g.strokeStyle = ink; g.lineWidth = 8; g.beginPath(); g.moveTo(60, 70); g.lineTo(60, 360); g.quadraticCurveTo(60, 385, 90, 385); g.lineTo(230, 385); g.quadraticCurveTo(260, 385, 260, 360); g.lineTo(260, 70); g.stroke();
      g.fillStyle = "#efe2c4"; g.beginPath(); g.moveTo(44, 72); g.quadraticCurveTo(160, 30, 276, 72); g.lineTo(262, 96); g.lineTo(58, 96); g.closePath(); g.fill(); g.stroke(); g.strokeStyle = "#a8703e"; g.lineWidth = 6; g.beginPath(); g.moveTo(58, 92); g.lineTo(262, 92); g.stroke();
      g.fillStyle = "rgba(255,255,255,0.6)"; g.fillRect(76, 110, 12, 220);
      g.fillStyle = "#f4ecd8"; g.fillRect(96, 112, 128, 52); g.strokeStyle = ink; g.lineWidth = 6; g.strokeRect(96, 112, 128, 52); g.fillStyle = ink; g.font = "bold 36px Georgia"; g.textAlign = "center"; g.fillText("ЗЕМЛЯ", 160, 150); });
    const soil = new THREE.Sprite(new THREE.SpriteMaterial({ map: jarTex, transparent: true, depthWrite: false })); soil.renderOrder = 3; soil.center.set(0.5, 0.03); soil.scale.set(0.46, 0.575, 1); soil.userData.ndHide = true;
    soil.position.set(3.0, 0.81, 0.62); w.scene.children.forEach((o) => { if (o.position.distanceTo(new THREE.Vector3(2.4, 0.83, 0.8)) < 0.05) o.visible = false; }); soil.visible = false; w.scene.add(soil); w.scene.userData.soil = soil;
    const yc = document.createElement("canvas"); yc.width = 320; yc.height = 200; const yt = new THREE.CanvasTexture(yc); yt.colorSpace = THREE.SRGBColorSpace;
    const year = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 0.5), new THREE.MeshLambertMaterial({ map: yt })); year.rotation.y = -Math.PI / 2; year.position.set(4.42, 2.45, 0.3); year.scale.setScalar(0.85); w.scene.add(year);
    w.scene.userData.setYear = (y: number) => { if (w.scene.userData.lastYear === y) return; w.scene.userData.lastYear = y; const g = yc.getContext("2d")!; g.fillStyle = "#f4efe4"; g.fillRect(0, 0, 320, 200); g.fillStyle = "#b8352f"; g.fillRect(0, 0, 320, 50); g.strokeStyle = "#3b2a16"; g.lineWidth = 10; g.strokeRect(5, 5, 310, 190); g.fillStyle = "#fff"; g.font = "bold 34px Georgia"; g.textAlign = "center"; g.fillText("ГОД", 160, 38); g.fillStyle = "#2a2230"; g.font = "bold 110px Georgia"; g.fillText(String(y), 160, 170); yt.needsUpdate = true; };
    const t2 = box(0.6, 0.06, 0.4, L("#7a4a2a"), 3.1, 0.85, -0.35); w.scene.add(t2);
  },
  keys: [[0, [0.9, 1.75, 3.6], [3.6, 1.3, -0.2], 40], [1.1, [0.6, 1.75, 3.8], [3.8, 1.5, 0.45], 40], [1.75, [0.9, 1.65, 3.4], [3.7, 1.18, -0.2], 40], [4.3, [1.5, 1.45, 2.65], [3.3, 1.22, -0.05], 38]],
  anim: (w, t, f, post) => {
    const wave = t > 1.6 && t < 2.6;
    w.pett.draw({ face: { eyes: "half", brows: "smug", mouth: t > 2.7 ? "smirk" : "open", turn: -0.4, blink: blink(t, [1.2, 3.4]) }, sway: idle(t, 0),
      armR: { sh: wave ? 1.9 + Math.sin(q2(t) * 22) * 0.6 : 0.3, el: wave ? 0.3 + Math.sin(q2(t) * 22 + 1) * 0.4 : -0.2 }, armL: { sh: t > 2.9 ? 0.9 : 0.3, el: t > 2.9 ? 1.4 : -0.2 } });
    (w.scene.userData.soil as THREE.Object3D).visible = t > 3.2; if (t > 3.1) { post.nearBlur = 0; post.focusRange = 3; }
    (w.scene.userData.setYear as (y: number) => void)(1884 + Math.floor(Math.min(1, Math.max(0, (t - 0.75) / 0.5)) * 8));
    w.studA.draw({ face: { eyes: "half", brows: "angry", mouth: "frown", turn: 0.6 }, sway: idle(t, 1) });
    w.studB.draw({ face: { eyes: "half", brows: "angry", mouth: "frown", turn: 0.6 }, sway: idle(t, 2) });
  },
});

const S5 = () => labScene({
  t0: 30, berlin: true,
  props: (w) => {
    w.pett.mesh.visible = false;
    w.studA.mesh.position.set(-0.45, 0, -1.4); w.studB.mesh.position.set(0.85, 0, -1.35);
    const parcel = new THREE.Group();
    parcel.add(box(0.5, 0.28, 0.36, L("#b88a5a")));
    const lab = canvasTex(512, 224, (g) => { g.fillStyle = "#f4ecd8"; g.fillRect(0, 0, 512, 224); g.fillStyle = "#2a2230"; g.font = "bold 72px Georgia"; g.textAlign = "center"; g.fillText("ГАМБУРГ", 256, 96); g.font = "bold 52px Georgia"; g.fillText("→ МЮНХЕН", 256, 178); g.strokeStyle = "#2a2230"; g.lineWidth = 10; g.strokeRect(5, 5, 502, 214); });
    const tag = new THREE.Mesh(new THREE.PlaneGeometry(0.3, 0.13), new THREE.MeshLambertMaterial({ map: lab })); tag.position.set(-0.07, -0.01, 0.184); parcel.add(tag);
    for (const [x, c] of [[0.17, "#c0392b"], [0.2, "#2f6f9a"]] as [number, string][]) { const st = canvasTex(64, 80, (g) => { g.fillStyle = "#fff"; g.fillRect(0, 0, 64, 80); g.fillStyle = c; g.fillRect(8, 8, 48, 64); g.fillStyle = "#fff"; g.font = "bold 28px Georgia"; g.textAlign = "center"; g.fillText("10", 32, 52); }); const sm = new THREE.Mesh(new THREE.PlaneGeometry(0.06, 0.075), new THREE.MeshLambertMaterial({ map: st })); sm.position.set(c === "#2f6f9a" ? 0.215 : 0.215, c === "#2f6f9a" ? 0.03 : 0.1, 0.182); parcel.add(sm); }
    const twine = L("#d8c08a"); parcel.add(box(0.52, 0.012, 0.012, twine, 0, 0.142, 0), box(0.012, 0.012, 0.38, twine, 0, 0.142, 0), box(0.012, 0.29, 0.012, twine, 0.155, 0, 0.183));
    const seal = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.012, 16), L("#b02a2a")); seal.position.set(0, 0.15, 0); parcel.add(seal);
    parcel.position.set(0.2, 0.98, -0.3); w.scene.add(parcel); w.scene.userData.parcel = parcel;
    const tube = flask("#c8d890", "tube", 2.2); tube.position.set(0.55, 0.85, -0.25); w.scene.add(tube);
  },
  keys: [[0, [0.25, 1.55, 4.0], [0.2, 1.2, -0.6], 40], [1.4, [0.22, 1.4, 2.6], [0.2, 1.1, -0.4], 36], [2.4, [0.22, 1.42, 2.45], [0.2, 1.2, -0.6], 38], [3.7, [0.2, 1.3, 1.6], [0.2, 1.02, -0.3], 34]],
  anim: (w, t) => {
    w.studA.draw({ face: { eyes: "half", brows: "smug", mouth: "grin", turn: 0.3 }, sway: idle(t, 1), armR: { sh: 1.4, el: 1.1 } });
    w.studB.draw({ face: { eyes: "happy", brows: "smug", mouth: "grin", turn: -0.3 }, sway: idle(t, 2), armL: { sh: 1.4, el: 1.1 } });
    const p = w.scene.userData.parcel as THREE.Group; p.position.y = 0.98 + ease((t - 2.0) / 0.4) * 0.03;
  },
});

// "Прямо из Гамбурга": the post train runs across the fields towards Munich.
const S5b = () => (
  <Stage build={(W, H) => {
    const w = buildRail(W, H);
    const keys: CamKey[] = [[0, [-22, 2.6, 21], [-15.6, 2.4, 0], 42], [1.7, [-7, 2.4, 19], [-0.6, 2.4, 0], 40]];
    return { scene: w.scene, camera: w.camera, ready: w.ready, update: (t, f, post) => {
      const c = setCam(w.camera, keys, t);
      w.update(t);
      dof(post, c.p.distanceTo(c.q), 6, 1.5, 0, 400); post.bloom = 0.3;
    } };
  }} />
);

const S6 = () => labScene({
  t0: 40,
  props: (w) => { w.pett.mesh.position.set(0.3, 0, 0.35); w.studA.mesh.position.set(-1.6, 0, 0.6); w.studB.mesh.visible = false; },
  keys: [[0, [0.65, 1.5, 3.4], [0.38, 1.35, 0.3], 38], [1.4, [0.6, 1.45, 2.4], [0.4, 1.38, 0.3], 34], [2.4, [0.55, 1.42, 1.9], [0.42, 1.38, 0.35], 31]],
  anim: (w, t) => {
    w.pett.draw({ face: { eyes: "half", brows: "smug", mouth: "smirk", turn: 0.3, look: [0.7, 0.3], blink: blink(t, [1.1]) }, sway: idle(t, 0), armR: { sh: 1.2, el: 1.25, hold: glassProp(Math.floor(q2(t) * 15) % 2 ? "fizz" : "clear", false) }, armL: { sh: 0.3, el: -0.2 } });
    w.studA.draw({ face: { eyes: "half", brows: "worried", mouth: "frown", turn: 0.5 }, sway: idle(t, 1) });
  },
});

const S6b = () => (
  <Stage build={(W, H) => {
    const w = buildMicro(W, H, "stomach");
    return { scene: w.scene, camera: w.camera, update: (t, f, post) => {
      w.camera.position.set(Math.sin(t * 0.5) * 0.4, 0.2, 2.5 - t * 0.4); w.camera.lookAt(0, -1.6, -6);
      w.update(t, { melt: ease((t - 0.6) / 1.6) });
      dof(post, 5, 3, 4, 2, 40); post.vignette = 0.4;
    } };
  }} />
);

const S7 = () => labScene({
  t0: 50, crowd: CROWD,
  props: (w) => {
    w.pett.mesh.position.set(0.3, 0, 0.35); w.studA.mesh.position.set(-0.75, 0, 0.85); w.studB.mesh.position.set(1.35, 0, 0.95);
    // birthday cake "73" on the table
    const cake = new THREE.Group();
    const base = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.14, 24), L("#f2d6e0")); base.position.y = 0.07; cake.add(base);
    const top = new THREE.Mesh(new THREE.CylinderGeometry(0.205, 0.205, 0.03, 24), L("#c94a6a")); top.position.y = 0.15; cake.add(top);
    const num = canvasTex(256, 128, (g) => { g.clearRect(0, 0, 256, 128); g.font = "bold 110px Georgia"; g.textAlign = "center"; g.lineWidth = 10; g.strokeStyle = "#3b2a16"; g.fillStyle = "#ffd84a"; g.strokeText("73", 128, 104); g.fillText("73", 128, 104); });
    const nm = new THREE.Mesh(new THREE.PlaneGeometry(0.36, 0.18), new THREE.MeshBasicMaterial({ map: num, transparent: true })); nm.position.set(0, 0.36, 0.05); nm.userData.ndHide = true; cake.add(nm);
    for (let i = 0; i < 7; i++) { const a = i / 7 * Math.PI * 2; const c = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.07, 6), L("#f4efe2")); c.position.set(Math.cos(a) * 0.14, 0.2, Math.sin(a) * 0.14); cake.add(c); const fl = glowSprite("rgba(255,200,90,0.9)", 0.05); fl.position.set(Math.cos(a) * 0.14, 0.25, Math.sin(a) * 0.14); cake.add(fl); }
    cake.position.set(-0.25, 0.86, 0.15); w.scene.add(cake);
  },
  keys: [[0, [-0.2, 1.25, 1.6], [-0.25, 1.0, 0.15], 36], [0.85, [-0.05, 1.45, 3.0], [0.1, 1.15, 0.2], 40], [1.3, [0.55, 1.6, 4.3], [0.3, 1.15, -0.2], 44], [2.3, [0.5, 1.58, 3.9], [0.3, 1.18, -0.1], 42], [2.75, [0.85, 1.48, 2.35], [0.35, 1.42, 0.35], 36], [4.5, [0.7, 1.5, 1.9], [0.38, 1.47, 0.35], 33]],
  anim: (w, t) => {
    const refuse = ease((t - 2.25) / 0.3);
    w.pett.draw({ face: { eyes: "half", brows: t > 2.3 ? "angry" : "flat", mouth: t > 2.6 && t < 4.4 ? (Math.floor(q2(t) * 7.5) % 2 ? "open" : "line") : "line", turn: 0.0, blink: blink(t, [1.6, 3.9]) }, sway: idle(t, 0),
      armR: { sh: 1.2, el: 1.3, hold: glassProp("cloudy") }, armL: { sh: lerp(0.3, 1.6, refuse), el: lerp(-0.2, 0.15, refuse) } });
    const reach = ease((t - 1.15) / 0.35);
    w.studA.draw({ face: { eyes: t > 2.4 ? "ring" : "happy", brows: t > 2.4 ? "worried" : "up", mouth: t > 2.4 ? "o" : "open", turn: 0.6, sweat: t > 2.4 }, sway: idle(t, 1), armR: { sh: lerp(0.3, 2.9, reach), el: lerp(-0.1, 0.1, reach) } });
    w.studB.draw({ face: { eyes: t > 2.4 ? "ring" : "happy", brows: t > 2.4 ? "worried" : "up", mouth: t > 2.4 ? "o" : "open", turn: -0.6 }, sway: idle(t, 2), armL: { sh: lerp(0.3, 2.9, reach), el: lerp(-0.1, 0.1, reach) } });
    crowdReact(w, t, t > 2.45, t > 1.1 && t < 2.5 ? (t - 1.1) / 0.6 : 0);
  },
});

// "...как солдат на поле боя": the professor in a spiked helmet on a smoky battlefield crest.
const S7b = () => (
  <Stage build={(W, H) => {
    const w = buildField(W, H); const readyF = w.ready;
    const keys: CamKey[] = [[0, [2.6, 4.4, 8.0], [0, 2.4, -3], 46], [1.7, [1.2, 3.6, 4.8], [0, 2.6, -2], 42]];
    return { scene: w.scene, camera: w.camera, ready: readyF, update: (t, f, post) => {
      const c = setCam(w.camera, keys, t);
      w.hero.draw({ face: { eyes: "half", brows: "angry", mouth: "frown", turn: -0.2, blink: blink(t, [1.2]) }, sway: idle(t, 0), armR: { sh: 2.1, el: 1.0, hold: glassProp("cloudy") }, armL: { sh: 0.4, el: -0.3 } });
      w.troops.forEach((p, i) => p.draw({ face: { eyes: "half", brows: "angry", mouth: "line", turn: 0.3 }, sway: idle(t, i), armR: { sh: 0.5, el: 0.3 } }));
      w.update(t);
      dof(post, c.p.distanceTo(c.q), 3, 2.5, 0, 300); post.bloom = 0.4;
    } };
  }} />
);

const S8 = () => labScene({
  t0: 60,
  props: (w) => { w.pett.mesh.position.set(0.3, 0, 0.35); w.studA.mesh.position.set(-0.75, 0, 0.85); w.studB.mesh.position.set(1.35, 0, 0.95); },
  keys: [[0, [0.7, 1.58, 1.95], [0.45, 1.5, 0.35], 32], [1.0, [0.68, 1.58, 1.85], [0.44, 1.5, 0.35], 31], [1.45, [0.55, 1.47, 2.95], [0.36, 1.36, 0.35], 35], [2.9, [0.52, 1.47, 2.8], [0.36, 1.37, 0.35], 34]],
  anim: (w, t) => {
    const drink = ease((t - 0.02) / 0.22), down = ease((t - 1.0) / 0.12);
    w.pett.draw({ face: { eyes: t > 0.2 && t < 1.0 ? "closed" : t >= 1.0 ? "ring" : "half", brows: t >= 1.0 ? "up" : "smug", mouth: t >= 1.0 ? (t > 2.0 ? "smile" : "o") : "o", turn: 0.1, look: t >= 1.0 ? [0, 0] : undefined }, sway: idle(t, 0),
      armR: { sh: lerp(1.9, 0.9, down), el: lerp(1.7, 1.3, down), hold: glassProp("empty") }, drink: t < 1.0 ? drink : undefined, drinkFill: "cloudy", drinkLevel: Math.max(0, 1 - ease((t - 0.2) / 0.6)), headTilt: 0.22 - 0.45 * drink, bob: t > 1.0 && t < 1.12 ? 18 : undefined });
    w.studA.draw({ face: { eyes: "ring", brows: "up", mouth: "o", turn: 0.6 }, sway: 0 });
    w.studB.draw({ face: { eyes: "ring", brows: "up", mouth: "o", turn: -0.6 }, sway: 0 });
  },
});

const S9 = () => labScene({
  t0: 70, crowd: [],
  props: (w) => {
    w.pett.mesh.position.set(0.3, 0, 0.35); w.studA.mesh.visible = false; w.studB.mesh.visible = false;
    const ct = canvasTex(512, 512, (g) => { g.fillStyle = "#e6e2b0"; g.beginPath(); g.arc(256, 256, 250, 0, 7); g.fill(); g.strokeStyle = "#2f9ca2"; g.lineCap = "round"; for (let i = 0; i < 70; i++) { const a = i * 2.39996, r = 30 + (i * 37) % 200; g.lineWidth = 9; g.beginPath(); g.arc(256 + Math.cos(a) * r, 256 + Math.sin(a) * r, 13, a, a + 2.4); g.stroke(); } });
    const dish = new THREE.Group(); const base = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.025, 28), new THREE.MeshLambertMaterial({ color: "#eef6f2", transparent: true, opacity: 0.6 })); dish.add(base);
    const agar = new THREE.Mesh(new THREE.CircleGeometry(0.16, 32), new THREE.MeshLambertMaterial({ map: ct })); agar.rotation.x = -Math.PI / 2; agar.position.y = 0.014; dish.add(agar); dish.position.set(0.95, 0.865, -0.3); w.scene.add(dish); w.scene.userData.agar = agar;
  },
  keys: [[0, [0.6, 1.8, 4.6], [0.3, 1.25, 0], 42], [0.8, [0.55, 1.7, 4.0], [0.3, 1.25, 0], 40], [1.2, [1.12, 1.22, 0.42], [0.95, 0.87, -0.3], 34], [2.4, [1.08, 1.18, 0.3], [0.95, 0.87, -0.3], 31], [2.75, [0.45, 1.55, 3.2], [0.3, 1.35, 0.3], 38], [5.4, [0.4, 1.5, 2.5], [0.3, 1.4, 0.35], 34]],
  anim: (w, t, f, post) => {
    // time-lapse: day -> night -> day -> night -> sunrise ("Но он выжил"); each switch takes 8 frames
    const sw = (a: number) => Math.min(1, Math.max(0, (t - a) / 0.27));
    const night = sw(0.12) - sw(0.92) + sw(2.2) - sw(3.0);
    const dawn = Math.max(0, 1 - Math.abs(t - 3.12) / 0.2);
    w.setNight(night);
    const nt = new THREE.Color(1.1, 1.1, 1.1).lerp(new THREE.Color(0.55, 0.58, 1.0), night).lerp(new THREE.Color(1.25, 0.95, 0.78), dawn * 0.6);
    post.tint.copy(nt); post.lift.setRGB(0.07 * (1 - night) + 0.02 * night, 0.022 * (1 - night) + 0.03 * night, 0.06 * (1 - night) + 0.12 * night);
    w.setCalendar(t < 0.4 ? 7 : t < 1.0 ? 9 : t < 2.5 ? 11 : t < 3.0 ? 13 : 14);
    (w.scene.userData.agar as THREE.Mesh).rotation.z = Math.sin(t * 3) * 0.08 + t * 0.3;
    const sick = t < 3.03; const how = t >= 4.13;
    w.pett.draw({ face: { eyes: sick ? "squint" : how ? "ring" : "happy", brows: sick ? "worried" : how ? "smug" : "up", mouth: sick ? "frown" : how ? "smirk" : "smile", turn: how ? 0 : 0.2, sweat: sick, look: how ? [0, 0] : undefined, blink: blink(t, [4.6]) }, sway: sick ? Math.sin(q2(t) * 14) * 1.2 : idle(t, 0),
      lean: sick ? 0.11 + 0.04 * Math.sin(q2(t) * 9) : 0, armL: { sh: sick ? 0.35 : 0.3, el: sick ? -1.9 : -0.2 }, armR: { sh: sick ? 0.35 : 0.3, el: sick ? -1.9 : -0.2 }, bob: sick ? 30 : undefined });
  },
});

const S10 = () => (
  <Stage build={(W, H) => {
    const w = buildMicro(W, H, "blood");
    return { scene: w.scene, camera: w.camera, update: (t, f, post) => {
      w.camera.position.set(0, 0, 2.2 - t * 0.35); w.camera.lookAt(0, -0.2, -6);
      const grab = ease((t - 1.6) / 0.8);
      w.update(t, { eyes: "half", brows: "angry", mouth: grab > 0.5 ? "grin" : "smirk" });
      w.vibrios.forEach((v, i) => { v.position.y = 0.4 + (i % 2) * 0.6 - grab * 0.9; v.position.x = (-2 + i * 0.8) * (1 - grab * 0.4); });
      dof(post, 4, 3, 4, 2, 40); post.vignette = 0.45;
    } };
  }} />
);

const S10b = () => labScene({
  t0: 80, berlin: true,
  props: (w) => { w.pett.mesh.position.set(-0.4, 0, -1.6); w.studA.mesh.position.set(-0.3, 0, 0.6); w.studB.mesh.position.set(1.0, 0, 0.7); },
  keys: [[0, [0.3, 1.45, 5.2], [0.35, 1.18, 0.2], 40], [1.0, [0.05, 1.38, 3.5], [-0.2, 1.22, 0.6], 38], [2.6, [0.03, 1.37, 3.3], [-0.2, 1.22, 0.6], 37]],
  anim: (w, t) => {
    w.pett.draw({ face: { eyes: "half", brows: "flat", mouth: "line", turn: 0.4 }, sway: idle(t, 0), armL: { sh: 0.3, el: -0.2 } });
    const shrug = ease((t - 0.8) / 0.3);
    w.studA.draw({ face: { eyes: "half", brows: "up", mouth: "smirk", turn: 0.2 }, sway: idle(t, 1), armL: { sh: lerp(0.3, 1.9, shrug), el: lerp(-0.2, -1.6, shrug) }, armR: { sh: 0.55, el: 1.55, hold: weakTubeProp } });
    w.studB.draw({ face: { eyes: "half", brows: "up", mouth: "smirk", turn: -0.2 }, sway: idle(t, 2), armL: { sh: lerp(0.3, 1.9, shrug), el: lerp(-0.2, -1.6, shrug) }, armR: { sh: lerp(0.3, 1.9, shrug), el: lerp(-0.2, -1.6, shrug) } });
  },
});

// The border street Hamburg | Altona: one Hamburg block glows, the pipe from the Altona sand filters reaches it.
const S11 = () => (
  <Stage build={(W, H) => {
    const w = buildCity(W, H, { mode: "border" });
    const keys: CamKey[] = [[0, [10, 230, 260], [0, 0, -10], 40], [1.2, [-10, 110, 120], [-14, 0, 8], 40], [2.1, [-20, 70, 74], [-18, 0, 12], 40], [3.2, [6, 80, 76], [12, 0, -2], 42], [4.5, [26, 72, 62], [22, 0, -10], 42]];
    return { scene: w.scene, camera: w.camera, ready: w.ready, update: (t, f, post) => {
      const c = setCam(w.camera, keys, t);
      w.update(t, { crosses: 1, quarterGlow: ease((t - 0.15) / 0.4), pipes: ease((t - 2.95) / 1.2) }); { const d = c.p.distanceTo(c.q); const fg = w.scene.fog as THREE.Fog; fg.near = d * 0.95; fg.far = d * 3.2; } post.saturation = 1.4;
      dof(post, c.p.distanceTo(c.q), 80, 1.4, 0, 900); post.edgeThin = 260; post.bloom = 0.3; post.vignette = 0.28;
    } };
  }} />
);

// Under the quarter: Hamburg soil; the blue pipe brings filtered water from Altona.
const S11s = () => (
  <Stage build={(W, H) => {
    const w = buildSection(W, H); const readyS = w.ready;
    const keys: CamKey[] = [[0, [-0.6, 7.5, 11], [-0.6, 3.2, 0], 40], [0.9, [-0.6, -0.8, 9.5], [-0.6, -2.0, 0], 40], [1.3, [1.0, -0.9, 9.4], [1.6, -2.0, 0], 40], [2.55, [11.5, -0.2, 9.4], [13.5, -1.0, 0], 40]];
    return { scene: w.scene, camera: w.camera, ready: readyS, update: (t, f, post) => {
      const c = setCam(w.camera, keys, t);
      w.update(t, { flowL: 0, flowR: Math.min(1, Math.max(0, (t - 0.95) / 1.0)), glow: 1 });
      dof(post, c.p.distanceTo(c.q), 6, 1.2, 0, 300); post.bloom = 0.3;
    } };
  }} />
);

const S11b = () => (
  <Stage build={(W, H) => {
    const w = buildMicro(W, H, "filter");
    return { scene: w.scene, camera: w.camera, update: (t, f, post) => {
      const k = ease(t / 1.6); w.camera.position.set(lerp(-0.5, 4.2, k), lerp(1.6, -3.4, k), lerp(5.5, 3.2, k)); w.camera.lookAt(lerp(-0.3, 5.2, k), lerp(0.6, -4.6, k), -6);
      w.update(t);
      dof(post, 9, 6, 2, 2, 40);
    } };
  }} />
);

// Neighbouring streets: black flags and fallen people; inside the glowing quarter everyone stands.
const S12 = () => (
  <Stage build={(W, H) => {
    const w = buildCity(W, H, { mode: "border", seed: 11 });
    const keys: CamKey[] = [[0, [-62, 66, 74], [-24, 0, 16], 40], [1.8, [-48, 54, 60], [-21, 0, 15], 38], [2.3, [-31, 30, 36], [-19, 0, 15], 36], [3.35, [-30, 29, 35], [-19, 0, 15], 35.5]];
    return { scene: w.scene, camera: w.camera, ready: w.ready, update: (t, f, post) => {
      const c = setCam(w.camera, keys, t);
      w.update(t, { crosses: 0.4 + 0.6 * ease(t / 0.8), fall: ease(t / 0.9), quarterGlow: ease((t - 2.0) / 0.3), pipes: 0 }); { const d = c.p.distanceTo(c.q); const fg = w.scene.fog as THREE.Fog; fg.near = d * 0.95; fg.far = d * 3.2; } post.saturation = 1.4;
      dof(post, c.p.distanceTo(c.q), 60, 0.6, 0, 900); post.edgeThin = 260; post.bloom = 0.3; post.vignette = 0.28;
    } };
  }} />
);

const S13a = () => (
  <Stage build={(W, H) => {
    const w = buildSection(W, H); const readyS = w.ready;
    const keys: CamKey[] = [[0, [-4.6, 3.4, 34], [-4.6, -1.2, 0], 40], [0.95, [-4.6, 2.8, 30], [-4.6, -1.2, 0], 40], [1.38, [-7.45, 1.05, 4.6], [-7.35, 0.6, 2.3], 36], [1.5, [-7.4, 1.0, 4.4], [-7.35, 0.6, 2.3], 36], [2.2, [-0.8, 1.0, 4.4], [-0.75, 0.6, 2.3], 36], [2.45, [-0.8, 0.98, 4.25], [-0.75, 0.6, 2.3], 35.5]];
    return { scene: w.scene, camera: w.camera, ready: readyS, update: (t, f, post) => {
      const c = setCam(w.camera, keys, t);
      w.update(t, { flowL: 1, flowR: 1, glow: 0.6 });
      dof(post, c.p.distanceTo(c.q), 6, 1.2, 0, 300); post.bloom = 0.35;
    } };
  }} />
);

const S13 = () => labScene({
  t0: 90, board: "water",
  props: (w) => { w.pett.mesh.position.set(3.4, 0, 0.3); w.studA.mesh.visible = false; w.studB.mesh.visible = false;
    const st = new THREE.Group(); st.add(new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.04, 24), L("#8a5a32"))); st.children[0].position.y = 0.76; st.add(new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.05, 0.76, 10), L("#6a4224"))); st.children[1].position.y = 0.38; st.position.set(9, 0, 9); void st;
    loadModel("tumbler").then((tb) => { void tb; }); },
  keys: [[0, [1.3, 1.55, 3.0], [3.7, 1.75, -0.3], 42], [1.75, [1.55, 1.5, 2.75], [3.6, 1.7, -0.25], 40]],
  anim: (w, t) => {
    const up = ease((t - 0.25) / 0.3);
    w.pett.draw({ face: { eyes: "half", brows: up > 0.5 ? "smug" : "flat", mouth: up > 0.5 ? "smirk" : "line", turn: 0.3, look: up > 0.5 ? [0, 0] : [0.6, 0.5], blink: blink(t, [1.4]) }, sway: idle(t, 0),
      armR: { sh: 1.2 + up * 0.9, el: 1.3 + up * 0.5, hold: glassProp("clear", false) } });
  },
});


// "…как солдат на поле боя": in the lab he claps on a spiked helmet and salutes with the glass.
const S7h = () => labScene({
  t0: 58, crowd: CROWD,
  props: (w) => { w.pett.look = PETT_SOLDIER; w.pett.mesh.position.set(0.3, 0, 0.35); w.studA.mesh.position.set(-0.75, 0, 0.85); w.studB.mesh.position.set(1.35, 0, 0.95);
    const fl = canvasTex(256, 160, (g) => { g.fillStyle = "#f4f0e6"; g.fillRect(0, 0, 256, 160); g.fillStyle = "#2c2a33"; g.fillRect(0, 0, 256, 53); g.fillStyle = "#c0392b"; g.fillRect(0, 107, 256, 53); g.strokeStyle = "#141017"; g.lineWidth = 8; g.strokeRect(4, 4, 248, 152); });
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.025, 2.2, 8), L("#5a3a22")); pole.position.set(-0.55, 1.1, -0.3); w.scene.add(pole);
    const flag = new THREE.Mesh(new THREE.PlaneGeometry(0.7, 0.44), new THREE.MeshLambertMaterial({ map: fl, side: THREE.DoubleSide })); flag.position.set(-0.2, 1.98, -0.3); w.scene.add(flag); },
  keys: [[0, [0.15, 0.95, 2.1], [0.32, 1.35, 0.35], 40], [1.5, [0.2, 1.0, 1.75], [0.32, 1.4, 0.35], 38]],
  anim: (w, t, f, post) => {
    w.setNight(0.25);
    w.pett.draw({ face: { eyes: "half", brows: "angry", mouth: "frown", turn: 0, blink: blink(t, [1.1]) }, sway: idle(t, 0), armL: { sh: 2.55, el: 1.85 }, armR: { sh: 2.4, el: 0.5, hold: glassProp("cloudy") } });
    w.studA.draw({ face: { eyes: "ring", brows: "up", mouth: "o", turn: 0.6 }, sway: idle(t, 1) });
    w.studB.draw({ face: { eyes: "ring", brows: "up", mouth: "o", turn: -0.6 }, sway: idle(t, 2) });
    crowdReact(w, t, true);
  },
});

// "…кислоту в желудке. Ту самую, что убивает микробов": an anatomical chart on an easel — acid flames burn the commas, soda bubbles douse them.
const S6c = () => labScene({
  t0: 44,
  props: (w) => {
    w.pett.mesh.position.set(-0.55, 0, 0.45); w.studA.mesh.visible = false; w.studB.mesh.visible = false;
    const cv = document.createElement("canvas"); cv.width = 768; cv.height = 1024; const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace;
    const easel = new THREE.Group(); for (const x of [-0.42, 0.42]) { const leg = box(0.04, 1.9, 0.04, L("#6a4224"), x, 0.95, 0); leg.rotation.z = x > 0 ? -0.06 : 0.06; easel.add(leg); } const back = box(0.04, 1.8, 0.04, L("#6a4224"), 0, 0.9, -0.35); back.rotation.x = 0.2; easel.add(back);
    const board = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 1.2), new THREE.MeshLambertMaterial({ map: tx })); board.position.set(0, 1.42, 0.03); easel.add(board); easel.add(box(0.94, 0.04, 0.08, L("#6a4224"), 0, 0.8, 0.04));
    easel.position.set(0.55, 0, 0.55); easel.rotation.y = -0.15; w.scene.add(easel);
    w.scene.userData.drawChart = (t: number) => {
      const g = cv.getContext("2d")!; const W2 = 768, H2 = 1024; g.fillStyle = "#f4ecd8"; g.fillRect(0, 0, W2, H2); g.strokeStyle = "#141017"; g.lineWidth = 12; g.strokeRect(6, 6, W2 - 12, H2 - 12);
      g.fillStyle = "#141017"; g.font = "bold 64px Georgia"; g.textAlign = "center"; g.fillText("ЖЕЛУДОК", W2 / 2, 90);
      g.fillStyle = "#f0a8a8"; g.beginPath(); g.moveTo(260, 160); g.bezierCurveTo(560, 120, 700, 420, 620, 700); g.bezierCurveTo(560, 930, 220, 940, 150, 760); g.bezierCurveTo(100, 620, 260, 560, 300, 420); g.bezierCurveTo(320, 320, 220, 260, 260, 160); g.closePath(); g.fill(); g.lineWidth = 14; g.stroke();
      const dous = Math.min(1, Math.max(0, (t - 0.25) / 1.4));
      for (let i = 0; i < 7; i++) { const x = 230 + i * 55, base = 830 - Math.abs(i - 3) * 18, hgt = (150 + (i % 3) * 40) * (1 - 0.85 * dous) * (0.85 + 0.15 * Math.sin(t * 14 + i));
        g.fillStyle = "#ff7a2a"; g.beginPath(); g.moveTo(x - 34, base); g.quadraticCurveTo(x - 30, base - hgt * 0.6, x, base - hgt); g.quadraticCurveTo(x + 30, base - hgt * 0.6, x + 34, base); g.closePath(); g.fill(); g.lineWidth = 6; g.stroke();
        g.fillStyle = "#ffd84a"; g.beginPath(); g.moveTo(x - 16, base); g.quadraticCurveTo(x, base - hgt * 0.55, x + 16, base); g.fill(); }
      g.fillStyle = "#141017"; g.font = "bold 46px Georgia"; g.fillText("КИСЛОТА", W2 / 2, 900);
      for (let i = 0; i < 4; i++) { const x = 270 + i * 80, y = 660 - (i % 2) * 40; g.strokeStyle = "#2f9ca2"; g.lineWidth = 14; g.lineCap = "round"; g.beginPath(); g.arc(x, y, 22, 0.4, 2.6); g.stroke(); g.strokeStyle = "#141017"; g.lineWidth = 4; g.beginPath(); g.moveTo(x - 10, y - 8); g.lineTo(x - 2, y); g.moveTo(x - 2, y - 8); g.lineTo(x - 10, y); g.stroke(); }
      g.fillStyle = "#ffffff"; g.strokeStyle = "#141017"; g.lineWidth = 5; for (let i = 0; i < 26; i++) { const k = ((t * 0.9 + i * 0.37) % 1); if (t < 0.25 + (i % 5) * 0.08) continue; const x = 220 + ((i * 97) % 340), y = 180 + k * 640; g.beginPath(); g.arc(x, y, 12 + (i % 3) * 5, 0, 7); g.fill(); g.stroke(); }
      g.fillStyle = "#2a5aa0"; g.font = "bold 46px Georgia"; g.fillText("+ СОДА", W2 / 2, 990);
      tx.needsUpdate = true;
    };
  },
  keys: [[0, [0.2, 1.5, 3.3], [0.35, 1.3, 0.5], 40], [2.45, [0.45, 1.45, 2.35], [0.5, 1.38, 0.55], 36]],
  anim: (w, t) => {
    (w.scene.userData.drawChart as (t: number) => void)(Math.floor(t * 15) / 15);
    w.pett.draw({ face: { eyes: "half", brows: "smug", mouth: t > 0.5 && t < 2.0 ? (Math.floor(q2(t) * 7.5) % 2 ? "open" : "line") : "smirk", turn: 0.5, look: [0.8, 0.2], blink: blink(t, [1.6]) }, sway: idle(t, 0), armR: { sh: 1.6, el: 0.2 } });
  },
});

// "…40 лет назад, и тело помнило врага": a portrait from 1854 on the wall; then he taps the medal on his chest.
const S10p = () => labScene({
  t0: 76,
  props: (w) => {
    w.pett.mesh.position.set(-1.1, 0, -2.4); w.studA.mesh.visible = false; w.studB.mesh.visible = false;
    const pc = document.createElement("canvas"); pc.width = 700; pc.height = 1280;
    drawPerson(pc.getContext("2d")!, { ...P_LOOK, hair: "side", hairColor: "#3a2a22", sideburns: "#3a2a22" }, { face: { eyes: "squint", brows: "worried", mouth: "frown", sweat: true } });
    const ptex = canvasTex(600, 760, (g, W2, H2) => {
      g.fillStyle = "#c9a24a"; g.fillRect(0, 0, W2, H2); g.fillStyle = "#e8dcc0"; g.fillRect(34, 34, W2 - 68, H2 - 68);
      g.fillStyle = "#8a5a32"; g.fillRect(70, 300, 460, 260); g.fillStyle = "#6a4224"; g.fillRect(70, 250, 40, 330);
      g.save(); g.translate(330, 420); g.rotate(-Math.PI / 2); g.drawImage(pc, -170, -300, 350, 640); g.restore();
      g.fillStyle = "#7a9ab8"; g.fillRect(150, 430, 380, 130); g.strokeStyle = "#141017"; g.lineWidth = 8; g.strokeRect(150, 430, 380, 130);
      g.fillStyle = "#141017"; g.fillRect(200, 620, 200, 70); g.fillStyle = "#f0dca0"; g.font = "bold 56px Georgia"; g.textAlign = "center"; g.fillText("1854", 300, 672);
      g.strokeStyle = "#141017"; g.lineWidth = 14; g.strokeRect(7, 7, W2 - 14, H2 - 14);
    });
    const pm = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 1.52), new THREE.MeshLambertMaterial({ map: ptex })); pm.position.set(-2.7, 2.15, -3.95); w.scene.add(pm);
  },
  keys: [[0, [-2.4, 2.1, -1.2], [-2.7, 2.1, -3.95], 40], [1.7, [-2.3, 2.0, -1.0], [-2.6, 2.05, -3.95], 40], [2.2, [-1.4, 1.55, 0.2], [-1.6, 1.35, -2.4], 40], [3.65, [-1.35, 1.52, -0.05], [-1.55, 1.38, -2.4], 38]],
  anim: (w, t) => {
    const tap = t > 2.3;
    w.pett.draw({ face: { eyes: tap ? "happy" : "half", brows: "smug", mouth: tap ? "grin" : "smirk", turn: 0.2, look: tap ? [0, 0] : [-0.8, 0.4], blink: blink(t, [1.2]) }, sway: idle(t, 0), medal: t > 2.2,
      armR: tap ? { sh: 0.6, el: -1.6 } : { sh: 0.3, el: -0.2 }, armL: { sh: 1.4, el: 0.3 } });
  },
});

// "…как кофе через фильтр": the porcelain filter on the bench, brown water in, clear drops out.
const S11c = () => labScene({
  t0: 96,
  props: (w) => {
    w.pett.mesh.visible = false; w.studA.mesh.visible = false; w.studB.mesh.visible = false;
    loadModel("coffee_filter").then((cf) => { cf.scale.setScalar(1.6); cf.position.set(0.35, 0.86, -0.25); w.scene.add(cf); });
    const drops: THREE.Mesh[] = []; for (let i = 0; i < 6; i++) { const d = new THREE.Mesh(new THREE.SphereGeometry(0.012, 10, 8), new THREE.MeshBasicMaterial({ color: "#d8f0ff" })); d.userData.k = i / 6; w.scene.add(d); drops.push(d); } w.scene.userData.drops = drops;
  },
  keys: [[0, [0.62, 1.55, 0.75], [0.35, 1.28, -0.25], 36], [1.6, [0.58, 1.45, 0.62], [0.35, 1.25, -0.25], 34]],
  anim: (w, t) => { (w.scene.userData.drops as THREE.Mesh[]).forEach((d) => { const k = (d.userData.k + t * 1.4) % 1; d.position.set(0.35, 1.25 - k * 0.2, -0.25); }); },
});

// "Земля та же. Вода другая.": two jars of the same soil, then two glasses — cloudy Hamburg, clear Altona.
const S13t = () => labScene({
  t0: 100,
  props: (w) => {
    w.pett.mesh.visible = false; w.studA.mesh.visible = false; w.studB.mesh.visible = false;
    const jarTex = canvasTex(320, 400, (g) => { g.clearRect(0, 0, 320, 400); g.fillStyle = "rgba(226,240,246,0.55)"; g.fillRect(60, 70, 200, 315); g.fillStyle = "#5a3a22"; g.fillRect(66, 150, 188, 228); g.fillStyle = "#3e2616"; for (let k = 0; k < 22; k++) { g.beginPath(); g.ellipse(80 + (k * 53) % 165, 175 + (k * 37) % 190, 7, 4, k, 0, 7); g.fill(); } g.strokeStyle = "#141017"; g.lineWidth = 8; g.strokeRect(60, 70, 200, 315); g.fillStyle = "#efe2c4"; g.fillRect(48, 56, 224, 30); g.strokeRect(48, 56, 224, 30); g.fillStyle = "#f4ecd8"; g.fillRect(96, 112, 128, 52); g.lineWidth = 6; g.strokeRect(96, 112, 128, 52); g.fillStyle = "#141017"; g.font = "bold 36px Georgia"; g.textAlign = "center"; g.fillText("ЗЕМЛЯ", 160, 150); });
    const card = (txt: string, col: string) => canvasTex(320, 120, (g) => { g.fillStyle = "#f4ecd8"; g.fillRect(0, 0, 320, 120); g.strokeStyle = "#141017"; g.lineWidth = 8; g.strokeRect(4, 4, 312, 112); g.fillStyle = col; g.font = "bold 56px Georgia"; g.textAlign = "center"; g.fillText(txt, 160, 80); });
    for (const [x, txt, col] of [[-0.25, "ГАМБУРГ", "#b71c1c"], [0.45, "АЛЬТОНА", "#1e6b8a"]] as [number, string, string][]) {
      const jar = new THREE.Sprite(new THREE.SpriteMaterial({ map: jarTex, transparent: true, depthWrite: false })); jar.center.set(0.5, 0.03); jar.scale.set(0.26, 0.33, 1); jar.position.set(x - 0.12, 0.86, -0.35); jar.renderOrder = 3; w.scene.add(jar);
      const cd = new THREE.Mesh(new THREE.PlaneGeometry(0.26, 0.1), new THREE.MeshLambertMaterial({ map: card(txt, col) })); cd.position.set(x + 0.02, 0.9, -0.12); cd.rotation.x = -0.5; w.scene.add(cd);
    }
    loadModels(["tumbler"]).then((m) => { [[-0.25 + 0.14, true], [0.45 + 0.14, false]].forEach(([x, cloudy]) => { const tb = m.tumbler.clone(true); tb.scale.setScalar(2.2); tb.position.set(x as number, 0.86, -0.3); tb.traverse((o: any) => { if (o.isMesh && /liquid/.test(o.name)) { o.material = o.material.clone(); o.material.color.set(cloudy ? "#b8a060" : "#bfe8ff"); o.material.opacity = 0.9; } }); w.scene.add(tb);
      if (cloudy) for (let k = 0; k < 5; k++) { const v = vibrio(0.035); v.position.set((x as number) - 0.03 + (k % 3) * 0.03, 0.9 + Math.floor(k / 3) * 0.05, -0.27); v.rotation.z = k; w.scene.add(v); } else { const sp = glowSprite("rgba(255,255,255,0.95)", 0.08); sp.position.set((x as number) + 0.04, 1.02, -0.26); w.scene.add(sp); } }); });
  },
  keys: [[0, [0.0, 1.22, 0.55], [0.0, 0.97, -0.35], 36], [1.05, [0.05, 1.2, 0.5], [0.05, 0.97, -0.35], 36], [1.4, [0.35, 1.15, 0.45], [0.3, 0.98, -0.3], 34], [2.3, [0.38, 1.14, 0.42], [0.3, 0.98, -0.3], 33]],
  anim: () => {},
});

// timeline (seconds). Each shot plays from its start with a short cross-dissolve (xin) from the previous.
const SHOTS: ShotDef[] = [
  // (see FilmCheck for single-shot renders)
  { from: 0.0, to: 4.4, render: S1 },
  { from: 4.2, to: 7.85, xin: 0.33, render: S2 },
  { from: 7.75, to: 9.25, xin: 0.25, render: S3 },
  { from: 9.1, to: 10.95, xin: 0.15, render: S3b },
  { from: 10.85, to: 12.25, xin: 0.15, render: S3c },
  { from: 12.15, to: 17.0, xin: 0.25, render: S4 },
  { from: 16.9, to: 20.6, xin: 0.25, render: S5 },
  { from: 20.5, to: 22.9, xin: 0.25, render: S6 },
  { from: 22.8, to: 25.25, xin: 0.33, render: S6c },
  { from: 25.15, to: 29.75, xin: 0.25, render: S7 },
  { from: 29.65, to: 31.15, xin: 0.25, render: S7h },
  { from: 31.0, to: 33.9, xin: 0.15, render: S8 },
  { from: 33.8, to: 39.2, xin: 0.3, render: S9 },
  { from: 39.1, to: 42.75, xin: 0.33, render: S10p },
  { from: 42.65, to: 45.1, xin: 0.33, render: S10b },
  { from: 45.0, to: 49.5, xin: 0.25, render: S11 },
  { from: 49.4, to: 51.0, xin: 0.25, render: S11c },
  { from: 50.9, to: 54.25, xin: 0.33, render: S12 },
  { from: 54.15, to: 56.45, xin: 0.25, render: S13t },
  { from: 56.35, to: DUR, xin: 0.15, render: S13 },
];

const Shot: React.FC<{ s: ShotDef }> = ({ s }) => {
  const f = useCurrentFrame();
  if (s.whip) {
    // whip-pan: the new shot slams in sideways over 6 frames with a directional blur (overscanned, no edge showing)
    const k = Math.min(1, f / 6); const e = 1 - Math.pow(1 - k, 3);
    const x = (1 - e) * 100 * s.whip; const blur = (1 - e) * 26;
    return <AbsoluteFill style={{ transform: `translateX(${x}%) scale(${1 + 0.1 * (1 - e)})`, filter: blur > 0.5 ? `blur(${blur.toFixed(1)}px)` : undefined }}>{s.render()}</AbsoluteFill>;
  }
  const xin = s.xin ? Math.max(0.24, s.xin) : 0;
  const lin = xin ? Math.min(1, Math.max(0, f / (xin * FPS))) : 1;
  const a = lin * lin * (3 - 2 * lin);
  return <AbsoluteFill style={{ opacity: a }}>{s.render()}</AbsoluteFill>;
};

const CARDS = groupWords(WORDS);

export const Film: React.FC<{ only?: number }> = ({ only }) => { setToonStyle(FILM_TOON); return (
  <AbsoluteFill style={{ background: "#000" }}>
    {SHOTS.map((s, i) => (only === undefined || only === i) && (
      <Sequence key={i} from={Math.round(s.from * FPS)} durationInFrames={Math.round((Math.max(s.to, i + 1 < SHOTS.length ? SHOTS[i + 1].from + (SHOTS[i + 1].whip ? 0.3 : Math.max(0.24, SHOTS[i + 1].xin || 0)) + 0.07 : s.to) - s.from) * FPS)}>
        <Shot s={s} />
      </Sequence>
    ))}
    <Captions cards={CARDS} />
    <Audio src={staticFile("audio/mix.wav")} />
  </AbsoluteFill>
); };

export { glowSprite };
