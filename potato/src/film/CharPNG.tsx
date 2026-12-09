// Exports 2D characters as high-res transparent PNG cards (2x the sprite canvas) for the Blender pipeline.
// Frame N -> CHAR_TABLE[N]. Render with: remotion still CharPNG out.png --frame=N --image-format=png
import React, { useLayoutEffect, useRef } from "react";
import { useCurrentFrame } from "remotion";
import { drawPerson, PersonPose, Look, PETTENKOFER, STUDENT_A, STUDENT_B, glassProp } from "./person";
import { setToonStyle, FILM_TOON } from "../engine/toon2d";
export const CHAR_TABLE: [string, Look, PersonPose][] = [
  ["pett_raise", PETTENKOFER, { face: { eyes: "half", brows: "smug", mouth: "smirk", turn: 0.2 }, armR: { sh: 1.9, el: 1.2, hold: glassProp("cloudy") }, armL: { sh: 0.3, el: -0.2 } }],
  ["pett_drink", PETTENKOFER, { face: { eyes: "closed", brows: "smug", mouth: "o", turn: 0.2 }, drink: 1, drinkFill: "cloudy", drinkLevel: 0.5, headTilt: -0.18, armL: { sh: 0.3, el: -0.2 } }],
  ["pett_smug", PETTENKOFER, { face: { eyes: "half", brows: "smug", mouth: "smirk", turn: 0.2, look: [0, 0] }, armR: { sh: 1.6, el: 1.2, hold: glassProp("empty") }, armL: { sh: 1.4, el: 0.6 } }],
  ["studA_calm", STUDENT_A, { face: { eyes: "half", brows: "flat", mouth: "line", turn: 0.5 } }],
  ["studA_gasp", STUDENT_A, { face: { eyes: "ring", brows: "up", mouth: "o", turn: 0.5 }, armR: { sh: 0.6, el: 2.2 }, armL: { sh: 0.6, el: 2.2 } }],
  ["studB_calm", STUDENT_B, { face: { eyes: "half", brows: "flat", mouth: "line", turn: -0.5 } }],
  ["studB_gasp", STUDENT_B, { face: { eyes: "ring", brows: "worried", mouth: "o", turn: -0.5 }, armR: { sh: 2.6, el: 0.4 } }],
];
export const CharPNG: React.FC = () => {
  const f = useCurrentFrame(); const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => { setToonStyle(FILM_TOON); const g = ref.current!.getContext("2d")!; g.clearRect(0, 0, 1400, 2560); g.save(); g.scale(2, 2); const e = CHAR_TABLE[Math.min(f, CHAR_TABLE.length - 1)]; drawPerson(g, e[1], e[2]); g.restore(); }, [f]);
  return <canvas ref={ref} width={1400} height={2560} style={{ width: 1400, height: 2560 }} />;
};
