// GLB props modelled in Blender (rc/blender/props.py): vertex colours carry the flat paint with baked AO.
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { staticFile } from "remotion";

export const MODEL_NAMES = ["microscope", "tumbler", "street_pump", "wall_tap", "cannon", "locomotive", "post_wagon", "lab_table", "flasks", "house0", "house1", "house2", "house3", "coffee_filter"] as const;
export type ModelName = (typeof MODEL_NAMES)[number];

const cache = new Map<string, Promise<THREE.Group>>();
const loader = new GLTFLoader();

const prep = (root: THREE.Object3D) => {
  root.traverse((o: any) => {
    if (!o.isMesh) return;
    const glass = /glass_/.test(o.name) || /glass_/.test(o.parent?.name || "");
    if (glass) {
      o.material = new THREE.MeshLambertMaterial({ vertexColors: true, transparent: true, opacity: 0.38, depthWrite: false, side: THREE.DoubleSide });
      o.renderOrder = 4; o.castShadow = false; o.receiveShadow = false;
    } else {
      o.material = new THREE.MeshLambertMaterial({ vertexColors: true });
      o.castShadow = true; o.receiveShadow = true;
    }
  });
  return root;
};

export const loadModel = (name: ModelName): Promise<THREE.Group> => {
  if (!cache.has(name)) cache.set(name, new Promise((res, rej) => loader.load(staticFile(`models/${name}.glb`), (g) => res(prep(g.scene) as THREE.Group), undefined, rej)));
  return cache.get(name)!.then((g) => g.clone(true));
};

// load several, resolve to a map
export const loadModels = async (names: ModelName[]) => {
  const out: Record<string, THREE.Group> = {};
  await Promise.all(names.map(async (n) => { out[n] = await loadModel(n); }));
  return out as Record<ModelName, THREE.Group>;
};
