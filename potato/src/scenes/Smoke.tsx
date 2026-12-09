import React from "react";
import * as THREE from "three";
import { Stage, World } from "../engine/Stage";
const build = (W: number, H: number): World => {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#8cc4f0");
  const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 1000);
  scene.add(new THREE.HemisphereLight(0xcfe6ff, 0x8a7a60, 1.2));
  const sun = new THREE.DirectionalLight(0xfff1d6, 2.2); sun.position.set(10, 20, 8); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -20, right: 20, top: 20, bottom: -20 }); scene.add(sun);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.MeshLambertMaterial({ color: "#e0cfa8" }));
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
  for (let i = 0; i < 6; i++) { const m = new THREE.Mesh(i % 2 ? new THREE.BoxGeometry(2, 2, 2) : new THREE.IcosahedronGeometry(1.2, 2), new THREE.MeshLambertMaterial({ color: ["#c0392b", "#2a9d8f", "#e9c46a"][i % 3] })); m.position.set((i - 2.5) * 3, 1.2, -i * 3); m.castShadow = true; m.receiveShadow = true; scene.add(m); }
  return { scene, camera, update: (t, f, p) => { camera.position.set(Math.sin(t) * 4, 4, 14); camera.lookAt(0, 1, -4); p.focus = 14; p.focusRange = 4; } };
};
export const Smoke: React.FC = () => <Stage build={build} />;
