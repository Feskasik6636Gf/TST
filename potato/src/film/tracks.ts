// Keyframed character performances (frames at 30 fps, local to the shot). Rendered to PNG sequences by CharSeq.
import { Key } from "./rig";
import { Look, PETTENKOFER, STUDENT_A, STUDENT_B } from "./person";
import { FILM_TRACKS } from "./tracks_film";
import { CITY_TRACKS } from "./tracks_city";

export type Track = { look: Look; frames: number; seed: number; blinks: number[]; keys: Key[]; wide?: number };   // wide: extra canvas px per side (a body that falls flat needs ~900)

// mouth flaps for a stretch of speech (frames a..b), every 4 frames, slightly irregular
const talk = (a: number, b: number, base: Partial<Record<string, number>> = {}) => {
  const ks: Key[] = [];
  for (let f = a, i = 0; f <= b; f += 4, i++) ks.push({ f, e: "io", s: { mOpen: i % 2 ? 0.05 : 0.32 + 0.12 * Math.sin(i * 1.7), ...base } as any });
  ks.push({ f: b + 4, e: "io", s: { mOpen: 0 } });
  return ks;
};

export const TRACKS: Record<string, Track> = {
  // HOOK 0–4.4 s: looks at the cloudy glass, anticipation, drinks in three gulps, slams it down, "ah", smug look, explains to camera
  hook_pett: {
    look: PETTENKOFER, frames: 132, seed: 1, blinks: [70, 118],
    keys: [
      { f: 0, s: { glassOn: 1, glassLevel: 1, shR: 1.55, elR: 1.55, lookX: 0.7, lookY: -0.4, lid: 0.25, browRY: 0.55, browLY: 0.1, mSmile: 0.25, mSkew: 0.55, headTilt: 0.2, lean: 0, sq: 1, drink: 0 } },
      { f: 9, e: "io", s: { lean: -0.05, sq: 1.04, lid: 0.45, browLT: -0.5, browRT: -0.3, browRY: 0.2, mSkew: 0.2, lookX: 0.3, headTilt: 0.16 } },
      { f: 13, e: "in", s: { drink: 0, lean: -0.05 } },
      { f: 21, e: "back", s: { drink: 1, headTilt: -0.28, sq: 1.07, lid: 1, lookX: 0, lookY: 0, browLT: 0, browRT: 0, browLY: 0.3, browRY: 0.3, mSkew: 0, mSmile: 0 } },
      { f: 24, e: "io", s: { bob: -12 } }, { f: 28, e: "io", s: { bob: 0 } }, { f: 33, e: "io", s: { bob: -12 } }, { f: 37, e: "io", s: { bob: 0 } }, { f: 42, e: "io", s: { bob: -12 } }, { f: 46, e: "io", s: { bob: 0 } },
      { f: 22, e: "io", s: { glassLevel: 1 } }, { f: 45, e: "io", s: { glassLevel: 0 } },
      { f: 46, e: "io", s: { drink: 1, headTilt: -0.28, sq: 1.07, lid: 1, mOpen: 0 } },
      { f: 57, e: "io", s: { drink: 0 } },
      { f: 52, e: "back", s: { headTilt: 0.3, sq: 0.93, lean: 0.03, lid: 0.15, mOpen: 0.45, glassLevel: 0, shR: 1.25, elR: 1.35, browLY: 0.5, browRY: 0.5 } },
      { f: 62, e: "out", s: { headTilt: 0.12, sq: 1, lean: 0, mOpen: 0, lid: 0.35 } },
      { f: 66, e: "back", s: { lookX: 1.1, lookY: 0.1, mSmile: 0.65, mSkew: 0.6, browRY: 0.8, browLY: -0.1, browRT: 0.1, turn: 0.35 } },
      { f: 80, e: "io", s: { lookX: 1.0 } },
      { f: 86, e: "back", s: { lookX: 0, lookY: 0, turn: 0.15, mSmile: 0.3, mSkew: 0.3, shL: 1.25, elL: 1.75, browRY: 0.5 } },
      { f: 112, e: "io", s: { shL: 1.3, elL: 1.6 } },
      { f: 122, e: "io", s: { shL: 0.4, elL: 0.2, mSmile: 0.55 } },
      ...talk(69, 109),
    ],
  },
  hook_studA: {
    look: STUDENT_A, frames: 132, seed: 2, blinks: [20, 98],
    keys: [
      { f: 0, s: { lid: 0.35, turn: 0.55, lookX: -0.8, mSmile: 0.05 } },
      { f: 34, e: "io", s: { lean: 0, lid: 0.3 } },
      { f: 43, e: "io", s: { lean: 0.03, sq: 0.96, lid: 0.45, shL: 0.35, elL: 0.9, shR: 0.35, elR: 0.9 } },
      { f: 53, e: "back", s: { lean: -0.09, sq: 1.08, wide: 1.15, lid: 0, browLY: 0.9, browRY: 0.9, browLT: -0.5, browRT: -0.5, mOpen: 0.85, mWide: 0.9, shL: 0.55, elL: 2.3, shR: 0.55, elR: 2.3 } },
      { f: 60, e: "out", s: { lean: -0.05, sq: 1, wide: 1.0, mOpen: 0.7 } },
      { f: 100, e: "io", s: { wide: 0.95, mOpen: 0.55 } },
      { f: 131, e: "io", s: { wide: 0.9 } },
    ],
  },
  hook_studB: {
    look: STUDENT_B, frames: 132, seed: 3, blinks: [33, 110],
    keys: [
      { f: 0, s: { lid: 0.35, turn: -0.55, lookX: 0.8, mSmile: 0 } },
      { f: 38, e: "io", s: { lean: 0 } },
      { f: 47, e: "io", s: { lean: -0.03, sq: 0.95, lid: 0.5, shR: 1.0, elR: 0.5, shL: 0.35, elL: 0.9 } },
      { f: 57, e: "back", s: { lean: 0.1, sq: 1.1, wide: 1.2, lid: 0, browLY: 0.8, browRY: 0.8, browLT: -0.6, browRT: -0.6, mOpen: 0.7, mWide: 0.85, shR: 2.7, elR: 0.3, shL: 0.6, elL: 2.2, sweat: 1 } },
      { f: 66, e: "out", s: { lean: 0.06, sq: 1, wide: 1.0 } },
      { f: 131, e: "io", s: { wide: 0.95 } },
    ],
  },
};
Object.assign(TRACKS, FILM_TRACKS, CITY_TRACKS);
