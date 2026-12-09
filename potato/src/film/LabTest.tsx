import React from "react";
import * as THREE from "three";
import { Stage } from "../engine/Stage";
import { buildLab } from "./lab";
import { glassProp } from "./person";
import { camAt, CamKey } from "../scenes/bridge/world";
const KEYS: CamKey[] = [
  [0, [0.6, 1.6, 4.8], [0.3, 1.35, 0], 40],
  [2, [0.5, 1.6, 3.8], [0.3, 1.45, 0], 38],
];
export const LabTest: React.FC = () => (
  <Stage build={(W, H) => {
    const w = buildLab(W, H);
    return { scene: w.scene, camera: w.camera, update: (t, f, post) => {
      const c = camAt(KEYS, t); w.camera.position.copy(c.p); w.camera.fov = c.fov; w.camera.updateProjectionMatrix(); w.camera.lookAt(c.q);
      const tq = Math.floor(f / 2) * 2 / 30;
      w.pett.draw({ face: { eyes: "half", brows: "smug", mouth: "smirk" }, sway: Math.sin(tq * 2) * 0.5, armR: { sh: 1.2, el: 1.3, hold: glassProp("cloudy") }, armL: { sh: 0.3, el: -0.2 } });
      w.studA.draw({ face: { eyes: "ring", brows: "worried", mouth: "o" }, sway: Math.sin(tq * 2 + 1) * 0.5 });
      w.studB.draw({ face: { eyes: "ring", brows: "up", mouth: "o" }, sway: Math.sin(tq * 2 + 2) * 0.5 });
      w.update(t);
      post.focus = c.p.distanceTo(c.q); post.focusRange = 1.2; post.maxBlur = 5; post.nearBlur = 3; post.edgeFadeFar = 60;
    } };
  }} />
);
