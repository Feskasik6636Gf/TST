import React from "react";
import { Stage } from "../engine/Stage";
import { buildMicro } from "./micro";
const MODES = ["eyepiece", "stomach", "blood", "filter"] as const;
export const MicroTest: React.FC<{ mode: number }> = ({ mode }) => (
  <Stage build={(W, H) => {
    const w = buildMicro(W, H, MODES[mode]);
    return { scene: w.scene, camera: w.camera, update: (t, f, post) => {
      w.camera.position.set(Math.sin(t * 0.3) * 0.5, 0.3, 3 - t * 0.5); w.camera.lookAt(0, -0.3, -8);
      w.update(t, { melt: Math.min(1, t / 2) });
      post.focus = 6; post.focusRange = 4; post.maxBlur = 4; post.nearBlur = 3; post.edgeFadeFar = 40;
    } };
  }} />
);
