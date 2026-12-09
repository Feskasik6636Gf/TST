// City crowds: every townsperson is a fully drawn rig character with its own look and acting.
import { Key, Ease } from "./rig";
import { Look } from "./person";
import { FTrack } from "./tracks_film";

const k = (f: number, s: Key["s"], e: Ease = "io"): Key => ({ f, e, s });
const COATS = ["#6b5a7a", "#3e5a7a", "#7a4a3a", "#4a6a4a", "#8a6a3a", "#5a3e5a", "#2f4a5a", "#7a6a5a", "#9a4a4a", "#3a3a4a"];
const SKIRTS = ["#7a3a4a", "#3a5a7a", "#5a6a3a", "#8a5a7a"];
const HAIR = ["#3e2c22", "#c48a3a", "#5a3a28", "#2e2630", "#8a6a4a", "#9a96a2"];
const HATS: Look["hat"][] = ["bowler", "cap", "top", "none", "bowler", "cap", "bonnet"];

export const townLook = (i: number): Look => {
  const woman = i % 3 === 1;
  return {
    seed: 200 + i * 7, coat: COATS[i % COATS.length], vest: "#e9e2d6", tie: ["#d9a441", "#c0392b", "#2f9ca2"][i % 3],
    trousers: "#2e2a33", hair: woman ? "curly" : (["side", "bald", "side", "curly"] as const)[i % 4], hairColor: HAIR[(i * 5) % HAIR.length],
    hat: woman ? (i % 2 ? "bonnet" : "none") : HATS[(i * 3) % HATS.length], skirt: woman ? SKIRTS[i % SKIRTS.length] : undefined,
    mustache: !woman && i % 4 === 0, apron: i % 7 === 5 ? "#f0ece0" : undefined, bodyW: 230 + ((i * 37) % 50), bodyH: 400 + ((i * 53) % 70),
  };
};

const tracks: Record<string, FTrack> = {};

// H02 Hamburg square: the crowd reads the board; at "умер каждый второй" every second one keels over.
for (let i = 0; i < 14; i++) {
  const side = i % 2 ? 1 : -1, falls = i % 2 === 0, tf = 64 + (i % 5) * 3;
  const keys: Key[] = [
    k(0, { turn: (i % 3 - 1) * 0.4, lookY: -0.4, lookX: (i % 3 - 1) * 0.5, lid: 0.35, shL: 0.3 + (i % 3) * 0.2, elL: (i % 2) * 1.2 - 0.2 }),
    k(28 + (i % 4) * 3, { wide: 0.5, browLT: -0.5, browRT: -0.5, browLY: 0.5, browRY: 0.5, mOpen: 0.35, mSmile: -0.3 }, "back"),
  ];
  if (falls) keys.push(
    k(tf - 6, { lean: -0.05 * side, sq: 1.03, lid: 0.7, sweat: 1, wide: 0 }),
    k(tf + 8, { lean: 1.45 * side, sq: 1.0, lid: 1, mOpen: 0.2, mSmile: -0.5, shL: 1.5, elL: 0.3, shR: 1.5, elR: 0.3 }, "in"),
    k(tf + 11, { lean: 1.38 * side }, "out"), k(tf + 14, { lean: 1.45 * side }, "io"),
  );
  else keys.push(k(tf + 6, { wide: 1.0, mOpen: 0.7, shL: 1.25, elL: 2.2, shR: 1.25, elR: 2.2, lookX: side * 0.8, lookY: 0.3 }, "back"));
  tracks[`h02_p${i}`] = { look: townLook(i), frames: 105, seed: 40 + i, blinks: [12 + i * 5], keys, wide: falls ? 900 : 0 };
}

// H17 street: neighbouring street (0-7): the sick lie on the cobbles or sway with sweat; the quarter (8-15): cheerful, waving.
for (let i = 0; i < 16; i++) {
  const sick = i < 8, side = i % 2 ? 1 : -1;
  const keys: Key[] = sick
    ? (i % 3 === 2
      ? [k(0, { lean: 0.15 * side, sq: 0.92, sweat: 1, lid: 0.7, mSmile: -0.6, browLT: -0.6, browRT: -0.6, shL: 0.5, elL: -1.5, shR: 0.5, elR: -1.5, bob: 24 }),
         ...[10, 22, 34, 46, 58, 70, 82, 94].map((f, j) => k(f, { lean: (j % 2 ? 0.2 : 0.1) * side }))]
      : [k(0, { lean: 1.45 * side, lid: 1, mOpen: 0.15, mSmile: -0.5, shL: 1.5, elL: 0.3, shR: 1.5, elR: 0.3, sq: 0.98 }),
         ...[14, 30, 46, 62, 78, 94].map((f, j) => k(f, { sq: j % 2 ? 0.98 : 1.02, mOpen: j % 2 ? 0.15 : 0.3 }))])   // laboured breathing
    : [k(0, { turn: (i % 3 - 1) * 0.3, lid: 0.3, mSmile: 0.6, browLY: 0.4, browRY: 0.4, shR: i % 2 ? 2.7 : 0.3, elR: i % 2 ? 0.3 : -0.2, shL: i % 3 === 0 ? 1.3 : 0.3, elL: i % 3 === 0 ? 1.7 : -0.2 }),
       ...[8, 16, 24, 32, 40, 48, 56, 64, 72, 80, 88, 96].map((f, j) => k(f, i % 2 ? { elR: j % 2 ? -0.2 : 0.5 } : { bob: j % 2 ? -12 : 0 }))];
  tracks[`h17_p${i}`] = { look: townLook(i + 20), frames: 99, seed: 70 + i, blinks: sick ? [] : [20 + i * 4], keys, wide: sick && i % 3 !== 2 ? 900 : 0 };
}

export const CITY_TRACKS = tracks;
