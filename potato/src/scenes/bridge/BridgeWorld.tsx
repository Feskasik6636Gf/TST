import * as THREE from "three";
import React from "react";
import { AbsoluteFill } from "remotion";
import { Captions } from "../../film/Captions";
import { Stage } from "../../engine/Stage";
import { buildBridgeWorld, camAt, CamKey } from "./world";
import { setToonStyle, DEFAULT_TOON } from "../../engine/toon2d";
import { CharSprite, OLD_MAN, RED_KING, BLACKSMITH, BLUE_KING } from "./chars";

// test-local time 0..3.75 s == reference v3 8.00..11.75 s
export const TEST_CAM: CamKey[] = [
  [0.0, [-5.37, 11.32, 9.55], [-5.37, 10.6, 0.6], 41],
  [0.2, [-5.35, 11.3, 9.6], [-5.35, 10.62, 0.6], 41],
  [0.37, [-5.35, 11.3, 9.6], [-5.35, 10.62, 0.6], 41],
  [0.5, [-5.3, 11.28, 9.7], [-5.32, 10.61, 0.6], 42],
  [0.97, [-4.4, 11.2, 11.0], [-4.45, 10.35, 0.3], 69],
  [1.3, [-3.5, 12.6, 15.0], [-3.4, 9.7, -1.9], 79],
  [1.83, [-1.0, 19.0, 21.8], [-0.9, 8.0, -6.2], 80],
  [2.33, [0.0, 34.0, 27.5], [0.0, 5.6, -12.6], 76],
  [2.83, [-0.2, 55.0, 33.0], [-0.2, 5.6, -14.0], 67],
  [3.67, [-1.3, 83.0, 40.0], [-1.3, 5.3, -14.0], 57],
  [4.2, [-2.3, 83.6, 40.1], [-2.3, 5.28, -14.0], 57.1],
];

export const BridgeWorldFly: React.FC<{ keys?: CamKey[]; chars?: boolean }> = ({ keys = TEST_CAM, chars = false }) => (
  <Stage
    build={(W, H) => {
      const w = buildBridgeWorld(W, H);
      const cast: [CharSprite, number, number, number][] = chars
        ? [[new CharSprite(OLD_MAN, 2.45), -4.3, 0.85, 0], [new CharSprite(RED_KING, 2.75), -2.35, 1.05, 1], [new CharSprite(BLACKSMITH, 2.6), -0.3, -0.15, 2], [new CharSprite(BLUE_KING, 2.75), 1.25, 0.75, 3]]
        : [];
      const blobTex = new THREE.CanvasTexture((() => { const cv = document.createElement("canvas"); cv.width = cv.height = 64; const g = cv.getContext("2d")!; const gr = g.createRadialGradient(32, 32, 2, 32, 32, 32); gr.addColorStop(0, "rgba(70,40,60,0.55)"); gr.addColorStop(1, "rgba(70,40,60,0)"); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); return cv; })());
      for (const [c, x, z] of cast) {
        c.mesh.position.set(x, w.deck.y, z); w.scene.add(c.mesh);
        const b = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 0.45), new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false }));
        b.rotation.x = -Math.PI / 2; b.position.set(x + 0.05, w.deck.y + 0.02, z + 0.05); b.userData.ndHide = true; w.scene.add(b);
      }
      return {
        ...w,
        overlay: w.overlay,
        overlayCamera: w.overlayCamera,
        update: (t, f, post) => {
          w.update(t, f, post);
          const c = camAt(keys, t);
          w.setShadowSpan(70);
          w.setFarOverride((tt) => { const k = Math.min(1, Math.max(0, tt / 1.7)); const e = k * k * (3 - 2 * k); const kq = Math.min(1, Math.max(0, (tt - 1.0) / 1.7)); const kp = kq * kq * (3 - 2 * kq); const kl = Math.min(1, Math.max(0, (tt - 2.2) / 1.3)); return { yaw: 0.025 * e - 0.02 * kl * kl * (3 - 2 * kl), pitch: -0.02 - 0.012 * Math.min(1, tt / 1.0) - 0.19 * kp }; });
          w.setCam(c.p, c.q, c.fov);
          const tq = Math.floor(f / 2) * 2 / 30; // characters animate on twos
          for (const [ch, , , i] of cast) {
            const bt = [2.2, 2.6, 3.0, 3.4][i];
            const blink = Math.abs(tq - bt) < 0.07 ? 1 : 0;
            const face: any = { blink };
            if (i === 0) { if (f >= 12) face.look = [0.9, 0.25]; if (f >= 18 && f <= 22) face.mouth = "o"; else face.mouth = "line"; }
            ch.draw({ t: tq, sway: Math.sin(tq * 2.2 + i) * 0.6, face });
            ch.face(w.camera);
          }
          const d = c.p.distanceTo(c.q);
          post.focus = d; post.focusRange = d * 0.6; post.maxBlur = 0.15; post.nearBlur = 0;
          post.edgeFadeFar = 600;
          FINAL_GRADE(post);
          { const kw = Math.min(1, Math.max(0, (c.p.y - 12) / 13)); const g = 1.1 - 0.22 * kw; post.tint.setRGB(g, g, g); post.lift.setRGB(0.12 * kw, 0.12 * kw, 0.115 * kw); post.softClip = 0.9 - 0.17 * kw; post.saturation = 1.14 + 0.12 * kw; }
          (w.sign.userData.setNumber as (n: string, split?: boolean) => void)(f < 1 ? "100" : "100", f < 1);
        },
      };
    }}
  />
);

export const FINAL_GRADE = (post: any) => {
  post.gamma = 0.9; post.saturation = 1.14; post.contrast = 1.0; post.tint.setRGB(1.1, 1.1, 1.1); post.inkColor.set("#3b2a16"); post.softClip = 0.9; post.edgeWidth = 2.2;
  post.grain = 0.004; post.animGrain = 0; post.edgeThin = 250; post.shadowTint.setRGB(0.0, -0.006, 0.015); post.inkAfter = 1;
};

// test cards (reference captions, local time = ref time - 8.0)
const TF: [number, string][] = [[-30, "for 100"], [7, "years,"], [22, "and now"], [39, "each"], [48, "king"], [56, "finally"], [73, "had the"], [81, "weapon"], [90, "to end"], [102, "it."], [110, "So both"]];
const TEST_CARDS = TF.map(([f, text], i) => ({ t0: f / 30 + 0.5 / 30, t1: (i + 1 < TF.length ? TF[i + 1][0] : 140) / 30 + 0.5 / 30, text }));
export const BridgeTest: React.FC = () => { setToonStyle(DEFAULT_TOON); return (
  <AbsoluteFill>
    <BridgeWorldFly chars />
    <Captions cards={TEST_CARDS} />
  </AbsoluteFill>
); };
