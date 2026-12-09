import React from "react";
import { Stage } from "../engine/Stage";
import { buildCity } from "./city";
const view = (mode: "hamburg" | "border") => (W: number, H: number) => {
  const w = buildCity(W, H, { mode });
  return { scene: w.scene, camera: w.camera, update: (t: number, f: number, post: any) => {
    const v = Math.floor(f / 10);
    const cams = mode === "hamburg"
      ? [[0, 160, 120, 0, 0, -60], [20, 70, 60, 0, 0, -10], [-60, 120, -40, 0, 0, -260], [0, 40, 30, 0, 6, -18]]
      : [[0, 180, 140, -10, 0, 0], [-30, 70, 70, -20, 0, 10], [40, 90, 60, 10, 0, -20], [-10, 300, 220, 0, 0, 0]];
    const c = cams[v % 4];
    w.camera.position.set(c[0], c[1], c[2]); w.camera.lookAt(c[3], c[4], c[5]); w.camera.fov = 40; w.camera.updateProjectionMatrix();
    w.update(t, { crosses: v >= 1 ? 1 : 0.3, fall: v === 3 ? 1 : 0, count: v * 5000, pipes: v >= 1 ? 1 : 0, quarterGlow: v >= 1 ? 1 : 0 });
    post.focus = w.camera.position.distanceTo(new (w.camera.position.constructor as any)(c[3], c[4], c[5])); post.focusRange = 200; post.maxBlur = 1.5; post.nearBlur = 0; post.edgeFadeFar = 2400;
  } };
};
export const CityH: React.FC = () => <Stage build={view("hamburg")} />;
export const CityB: React.FC = () => <Stage build={view("border")} />;
