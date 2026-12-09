// Renders one keyed performance (TRACKS[track]) as a transparent PNG sequence, 1.5x the sprite canvas.
// remotion render CharSeq OUTDIR --sequence --image-format=png --props='{"track":"hook_pett"}'
import React, { useLayoutEffect, useRef } from "react";
import { useCurrentFrame } from "remotion";
import { drawRig, evalTrack, addLife } from "./rig";
import { coatBody, armPts } from "./person";
import { TRACKS } from "./tracks";
import { setToonStyle, FILM_TOON } from "../engine/toon2d";
export const SEQ_W = 1050, SEQ_H = 1920;
export const SEQ_PAD = 120, SEQ_TOP = 160; // SEQ_TOP: room above the head for the helmet spike / raised arms
export const _unused = 0; // extra canvas on both sides: an outstretched arm reaches past the 700 px sprite width
export const CharSeq: React.FC<{ track: string; scale?: number }> = ({ track, scale = 1.5 }) => {
  const f = useCurrentFrame(); const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    setToonStyle(FILM_TOON);
    const tr = TRACKS[track]; const g = ref.current!.getContext("2d")!;
    const WD = tr.wide ?? 0; const W = Math.round((700 + 2 * (SEQ_PAD + WD)) * scale), H = Math.round((1280 + SEQ_TOP) * scale); g.clearRect(0, 0, W, H); g.save(); g.scale(scale, scale); g.translate(SEQ_PAD + WD, SEQ_TOP);
    const st = addLife(evalTrack(tr.keys, f), f, tr.seed, tr.blinks);
    drawRig(g, tr.look, st, coatBody, (sx, sy, side, a) => armPts(sx, sy, side, a));
    g.restore();
  }, [f, track, scale]);
  const W = Math.round((700 + 2 * (SEQ_PAD + (TRACKS[track]?.wide ?? 0))) * scale), H = Math.round((1280 + SEQ_TOP) * scale);
  return <canvas ref={ref} width={W} height={H} style={{ width: W, height: H }} />;
};
