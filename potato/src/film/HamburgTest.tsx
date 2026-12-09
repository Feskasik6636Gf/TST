import React from "react";
import { Stage } from "../engine/Stage";
import { buildHamburg } from "./hamburg";
import { camAt, CamKey } from "../scenes/bridge/world";
const KEYS: CamKey[] = [
  [0, [0, 2.2, 12], [0, 3.5, -20], 50],
  [3.4, [0, 26, 2], [0, 6, -60], 50],
];
export const HamburgTest: React.FC = () => (
  <Stage build={(W, H) => {
    const w = buildHamburg(W, H);
    return { scene: w.scene, camera: w.camera, update: (t, f, post) => {
      const c = camAt(KEYS, t); w.camera.position.copy(c.p); w.camera.fov = c.fov; w.camera.updateProjectionMatrix(); w.camera.lookAt(c.q);
      w.setDark(t > 2.2 ? Math.min(0.5, (t - 2.2) * 0.8) : 0);
      for (const p of w.people) p.draw({ face: { eyes: "half", brows: "worried", mouth: "frown" }, walk: (t * 1.2) % 1 });
      w.update(t);
      post.focus = c.p.distanceTo(c.q); post.focusRange = 30; post.maxBlur = 2; post.nearBlur = 0; post.edgeFadeFar = 150; post.bloom = 0.8; post.bloomThreshold = 0.75;
    } };
  }} />
);
