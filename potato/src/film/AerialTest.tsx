import React from "react";
import { Stage } from "../engine/Stage";
import { buildAerial } from "./aerial";
export const AerialTest: React.FC = () => (
  <Stage build={(W, H) => {
    const w = buildAerial(W, H);
    return { scene: w.scene, camera: w.camera, update: (t, f, post) => {
      w.camera.position.set(-6, 150 - t * 25, 95 - t * 12); w.camera.lookAt(-8, 0, -6);
      w.update(t, { crosses: Math.min(1, t / 2), pipes: t > 2 });
      post.focus = w.camera.position.length(); post.focusRange = 80; post.maxBlur = 1.5; post.nearBlur = 0; post.edgeFadeFar = 600;
    } };
  }} />
);
