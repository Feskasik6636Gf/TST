import React from "react";
import * as THREE from "three";
import { Stage } from "../engine/Stage";
import { loadModels, MODEL_NAMES } from "./models";
import { FINAL_GRADE } from "../scenes/bridge/BridgeWorld";
// contact sheet of the Blender props under a warm key light, one prop per 10 frames
export const ModelSheet: React.FC = () => (
  <Stage build={(W, H) => {
    const scene = new THREE.Scene(); scene.background = new THREE.Color("#e8d8c0");
    const camera = new THREE.PerspectiveCamera(36, W / H, 0.01, 200);
    scene.add(new THREE.HemisphereLight("#f4ecf6", "#b89a86", 1.8));
    const sun = new THREE.DirectionalLight("#ffe2b0", 3.0); sun.position.set(-4, 6, 5); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); scene.add(sun);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshLambertMaterial({ color: "#c4874c" })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
    const items: THREE.Object3D[] = [];
    const ready = loadModels([...MODEL_NAMES]).then((m) => { for (const n of MODEL_NAMES) { const o = m[n]; o.visible = false; scene.add(o); items.push(o); } });
    return { scene, camera, ready, update: (t, f, post) => {
      const i = Math.min(items.length - 1, Math.floor(f / 10));
      items.forEach((o, k) => (o.visible = k === i));
      const o = items[i]; if (!o) return;
      const b = new THREE.Box3().setFromObject(o); const c = b.getCenter(new THREE.Vector3()); const s = b.getSize(new THREE.Vector3()).length();
      const a = 0.6 + (f % 10) * 0.02;
      camera.position.set(c.x + Math.sin(a) * s * 1.3, c.y + s * 0.45, c.z + Math.cos(a) * s * 1.3); camera.lookAt(c);
      sun.target.position.copy(c); sun.target.updateMatrixWorld(); sun.shadow.camera.left = -s; sun.shadow.camera.right = s; sun.shadow.camera.top = s; sun.shadow.camera.bottom = -s; sun.shadow.camera.updateProjectionMatrix();
      FINAL_GRADE(post); post.focus = s * 1.4; post.focusRange = s; post.maxBlur = 0; post.nearBlur = 0; post.edgeFadeFar = 400;
    } };
  }} />
);
