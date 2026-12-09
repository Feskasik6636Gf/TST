// Character performances for every lab shot of the film (frames at 30 fps, local to the shot).
// Shot timing comes from the voice-over (разбор/vo/final_words.json); see blender/shots/*.py for staging and cameras.
import { Key, Ease } from "./rig";
import { Look, PETTENKOFER, KOCH, STUDENT_A, STUDENT_B, KOCHMAN_A, KOCHMAN_B, PETT_SOLDIER } from "./person";
const PETT_YOUNG: Look = { ...PETTENKOFER, seed: 86, hair: "side", hairColor: "#4a3020", sideburns: "#4a3020", coat: "#4a3f38" };   // 1854, 36 years old

export type FTrack = { look: Look; frames: number; seed: number; blinks: number[]; keys: Key[]; wide?: number };
type S = Key["s"];
const k = (f: number, s: S, e: Ease = "io"): Key => ({ f, e, s });

// mouth flaps for a stretch of speech (frames a..b), every 4 frames
const talk = (a: number, b: number, amp = 0.32): Key[] => {
  const ks: Key[] = [];
  for (let f = a, i = 0; f <= b; f += 4, i++) ks.push(k(f, { mOpen: i % 2 ? 0.05 : amp + 0.1 * Math.sin(i * 1.7) }));
  ks.push(k(b + 4, { mOpen: 0 }));
  return ks;
};
// repeated alternation of one field between two values (waves, bounces, head shakes)
const osc = (field: string, a: number, b: number, from: number, to: number, step: number, end?: number): Key[] => {
  const ks: Key[] = [];
  for (let f = from, i = 0; f <= to; f += step, i++) ks.push(k(f, { [field]: i % 2 ? b : a } as S));
  if (end !== undefined) ks.push(k(to + step, { [field]: end } as S));
  return ks;
};

const SMUG: S = { lid: 0.4, browRY: 0.6, browLY: 0.1, mSmile: 0.3, mSkew: 0.5 };

export const FILM_TRACKS: Record<string, FTrack> = {
  // H03 Berlin: Koch bent over the microscope looks up knowingly ("уже знал виновника"), then dives back in.
  h03_koch: { look: KOCH, frames: 63, seed: 11, blinks: [26], keys: [
    k(0, { lean: 0.1, headTilt: 0.45, lid: 0.75, shR: 1.0, elR: 0.6, shL: 0.5, elL: -1.2, browLY: -0.2, browRY: 0.1, turn: 0.35 }),
    k(8, { lean: 0.11, headTilt: 0.47 }),
    k(18, { lean: 0.02, headTilt: 0.08, lid: 0.25, turn: 0.1, mSmile: 0.45, mSkew: 0.5, browRY: 0.7, browLY: 0.1, shL: 1.2, elL: 1.75, shR: 0.4, elR: 0.1 }, "back"),
    k(34, { shL: 1.25, elL: 1.6 }),
    k(40, { lean: 0.05, headTilt: 0.12 }),
    k(52, { lean: 0.11, headTilt: 0.47, lid: 0.8, turn: 0.35, mSmile: 0.2, mSkew: 0.2, browRY: 0.2, shL: 0.5, elL: -1.2, shR: 1.0, elR: 0.6 }, "back"),
  ] },

  // H05 Munich: hero turn, dismissive hand wave for 8 years, "микроб — полдела" finger, emphatic point at the soil jar.
  h05_pett: { look: PETTENKOFER, frames: 141, seed: 12, blinks: [30, 96], keys: [
    k(0, { turn: 0.35, lookX: 0.6, ...SMUG, shR: 0.3, elR: -0.2, shL: 0.3, elL: -0.2 }),
    k(14, { turn: 0.3 }),
    k(24, { turn: 0.0, lookX: 0, sq: 1.04, browLY: 0.4, browRY: 0.8, mSmile: 0.45, mSkew: 0.3 }, "back"),
    k(38, { shR: 0.9, elR: 0.5, sq: 1.0, lid: 0.55 }),
    k(44, { shR: 1.3, elR: 1.5, headTilt: 0.26, lid: 0.75, mSkew: -0.5, mSmile: -0.1, turn: 0.25 }, "back"),
    ...osc("elR", 0.55, 1.5, 49, 69, 5, 0.9),
    k(76, { shR: 0.3, elR: -0.2, headTilt: 0.12, lid: 0.3, turn: 0.05, mSkew: 0.2 }),
    k(84, { shL: 1.25, elL: 1.75, browLY: 0.6, browRY: 0.6 }, "back"),
    ...talk(78, 98),
    k(100, { shL: 1.2, elL: 1.6 }),
    k(104, { lean: -0.04, sq: 1.03, shR: 1.9, elR: 1.3, shL: 0.35, elL: -0.2, browLT: 0.4, browRT: 0.4 }),
    k(114, { lean: 0.07, sq: 0.95, shR: 0.95, elR: 0.15, lookX: 0.8, lookY: 0.5, mOpen: 0.4, wide: 0.35 }, "back"),
    k(126, { lean: 0.03, sq: 1.0, mOpen: 0.1, mSmile: 0.5 }, "out"),
    k(140, { lean: 0.02 }),
  ] },
  h05_studA: { look: STUDENT_A, frames: 141, seed: 13, blinks: [20, 70, 118], keys: [
    k(0, { turn: -0.5, lookX: 0.8, browLT: 0.3, browRT: 0.3, mSmile: -0.2 }),
    k(110, { lookX: 0.9, lookY: 0.4 }),
    k(118, { headTilt: 0.25, mSmile: 0.3, browLT: 0, browRT: 0 }, "back"),
    k(124, { headTilt: 0.05 }), k(130, { headTilt: 0.22 }), k(136, { headTilt: 0.1 }),
  ] },
  h05_studB: { look: STUDENT_B, frames: 141, seed: 14, blinks: [44, 100], keys: [
    k(0, { turn: -0.45, lookX: 0.7, browLT: 0.2, browRT: 0.2, shL: 0.6, elL: -1.4, shR: 0.6, elR: -1.4 }),
    k(112, { lookX: 0.9, lookY: 0.5 }),
    k(120, { headTilt: 0.24, mSmile: 0.35, browLT: 0, browRT: 0 }, "back"),
    k(126, { headTilt: 0.06 }), k(132, { headTilt: 0.2 }),
  ] },

  // H07: soda: sniffs the fizzing glass, gulps it down, hiccup, pats the belly.
  h07_pett: { look: PETTENKOFER, frames: 69, seed: 15, blinks: [60], keys: [
    k(0, { glassOn: 1, glassKind: 2, glassLevel: 1, shR: 1.55, elR: 1.55, lookX: 0.7, lookY: -0.3, browRY: 0.6, lid: 0.3, mSkew: 0.3, drink: 0 }),
    k(8, { lean: -0.04, sq: 1.03 }),
    k(16, { drink: 1, headTilt: -0.25, lid: 1, lookX: 0, lookY: 0, sq: 1.06, mSkew: 0 }, "back"),
    k(19, { bob: -10 }), k(23, { bob: 0 }), k(27, { bob: -10 }), k(31, { bob: 0 }),
    k(17, { glassLevel: 1 }), k(32, { glassLevel: 0 }),
    k(33, { drink: 1, headTilt: -0.25 }),
    k(43, { drink: 0 }),
    k(41, { headTilt: 0.28, sq: 0.94, lean: 0.02, lid: 0.1, wide: 0.5, mOpen: 0.45, mWide: 1.2, browLY: 0.6, browRY: 0.6 }, "back"),
    k(50, { headTilt: 0.12, sq: 1.0, wide: 0, mOpen: 0, lid: 0.45, mSmile: 0.45, shL: 0.6, elL: -1.4 }, "out"),
    ...osc("elL", -1.4, -1.2, 52, 64, 4, -1.35),
  ] },

  // H08: points at the stomach chart, taps it, turns to camera with a raised brow.
  h08_pett: { look: PETTENKOFER, frames: 72, seed: 16, blinks: [30], keys: [
    k(0, { turn: -0.35, lookX: -0.8, lookY: -0.2, shL: 1.45, elL: 0.15, browLY: 0.4, mSkew: 0.2 }),
    ...osc("elL", 0.15, 0.4, 12, 28, 4, 0.2),
    k(40, { turn: -0.35, lookX: -0.8 }),
    k(48, { turn: 0.05, lookX: 0, lookY: 0, ...SMUG, browRY: 0.8 }, "back"),
    k(60, { shL: 1.35, elL: 0.3 }),
  ] },

  // H09: cake 73; students jump in eagerly ("me! me!"); he snatches the glass up and refuses, finger raised.
  h09_pett: { look: PETTENKOFER, frames: 135, seed: 17, blinks: [20, 120], keys: [
    k(0, { glassOn: 1, glassKind: 0, shR: 1.2, elR: 1.3, lookY: 0.5, lookX: 0.2, lid: 0.45, mSmile: 0.35, mSkew: 0.3, browRY: 0.3 }),
    k(30, { lookY: 0.4 }),
    k(40, { lookX: 0.8, lookY: 0, lid: 0.3, browLY: 0.3, browRY: 0.6, mSmile: 0.1 }, "back"),
    k(60, { lookX: -0.8 }, "out"),
    k(67, { lean: -0.03, sq: 0.97, shR: 1.1, elR: 1.2 }),
    k(76, { lean: 0.02, sq: 1.04, shR: 2.6, elR: 0.2, shL: 1.5, elL: 0.2, browLT: 0.45, browRT: 0.45, browLY: -0.1, browRY: -0.1, mSmile: -0.45, mSkew: 0, lookX: 0, lid: 0.2 }, "back"),
    ...osc("headTilt", 0.24, 0.0, 80, 96, 4, 0.12),
    k(104, { shL: 1.2, elL: 1.75, shR: 2.4, elR: 0.35, browLT: 0.25, browRT: 0.25 }, "back"),
    ...talk(104, 130),
  ] },
  h09_studA: { look: STUDENT_A, frames: 135, seed: 18, blinks: [12, 100], keys: [
    k(0, { turn: -0.4, lookX: 0.6, lookY: 0.5, mSmile: 0.2 }),
    k(30, { sq: 0.93, lean: 0.02, lid: 0.45 }),
    k(39, { sq: 1.06, lean: -0.08, wide: 0.7, lid: 0, mOpen: 0.55, mSmile: 0.6, browLY: 0.7, browRY: 0.7, shR: 2.85, elR: 0.1, lookX: -0.8, lookY: 0 }, "back"),
    ...osc("bob", -28, 0, 42, 64, 5, 0),
    ...osc("elR", 0.35, -0.1, 41, 65, 4, 0.1),
    k(72, { sq: 0.96, lean: 0, wide: 0, lid: 0.45, mOpen: 0, mSmile: -0.45, browLT: -0.6, browRT: -0.6, browLY: 0.4, browRY: 0.4, shR: 0.35, elR: -0.2 }),
    k(110, { headTilt: 0.22 }),
  ] },
  h09_studB: { look: STUDENT_B, frames: 135, seed: 19, blinks: [50, 118], keys: [
    k(0, { turn: 0.4, lookX: -0.6, lookY: 0.5, mSmile: 0.2 }),
    k(33, { sq: 0.93, lean: -0.02 }),
    k(42, { sq: 1.06, lean: 0.08, wide: 0.6, mOpen: 0.5, mSmile: 0.55, browLY: 0.6, browRY: 0.6, shR: 1.9, elR: 0.3, shL: 2.4, elL: 0.5, lookX: 0.8, lookY: 0 }, "back"),
    ...osc("bob", 0, -24, 45, 66, 5, 0),
    k(76, { sq: 0.96, lean: 0, wide: 0, mOpen: 0.1, mSmile: -0.4, browLT: -0.6, browRT: -0.6, browLY: 0.4, browRY: 0.4, shR: 0.35, elR: -0.2, shL: 0.35, elL: -0.2 }),
    k(112, { headTilt: 0.05, lookY: 0.4 }),
  ] },

  // H10: spiked helmet, snaps to attention, salute, glass held high.
  h10_pett: { look: PETT_SOLDIER, frames: 44, seed: 20, blinks: [], keys: [
    k(0, { glassOn: 1, sq: 0.95, lean: 0.02, shR: 1.6, elR: 1.0, shL: 0.4, elL: -0.2, lid: 0.3 }),
    k(10, { sq: 1.07, lean: 0, shL: 2.55, elL: 1.85, shR: 2.45, elR: 0.45, browLT: 0.55, browRT: 0.55, browLY: -0.1, browRY: -0.1, mSmile: -0.35, lid: 0.15, headTilt: 0.04 }, "back"),
    k(17, { sq: 1.04 }, "out"),
    ...osc("shR", 2.45, 2.5, 18, 42, 6),
  ] },
  h10_studA: { look: STUDENT_A, frames: 44, seed: 21, blinks: [], keys: [
    k(0, { turn: -0.5, lookX: -0.8, wide: 0.9, lid: 0, mOpen: 0.5, browLY: 0.8, browRY: 0.8, browLT: -0.4, browRT: -0.4 }),
    k(8, { sq: 1.05, lean: -0.04, shR: 1.3, elR: 1.7 }, "back"),
  ] },
  h10_studB: { look: STUDENT_B, frames: 44, seed: 22, blinks: [], keys: [
    k(0, { turn: 0.5, lookX: 0.8, wide: 1.0, lid: 0, mOpen: 0.6, browLY: 0.8, browRY: 0.8, browLT: -0.5, browRT: -0.5 }),
    k(9, { sq: 1.05, lean: 0.04, shL: 1.3, elL: 1.7 }, "back"),
  ] },

  // H11: quick drink, smacks lips, "clean water!", chef's kiss.
  h11_pett: { look: PETTENKOFER, frames: 82, seed: 23, blinks: [70], keys: [
    k(0, { glassOn: 1, glassKind: 0, glassLevel: 1, shR: 1.55, elR: 1.55, browLT: 0.4, browRT: 0.4, lid: 0.25, mSmile: -0.2, drink: 0 }),
    k(6, { drink: 1, headTilt: -0.28, lid: 1, sq: 1.06, browLT: 0, browRT: 0, mSmile: 0 }, "back"),
    k(9, { bob: -11 }), k(13, { bob: 0 }), k(17, { bob: -11 }), k(21, { bob: 0 }),
    k(7, { glassLevel: 1 }), k(21, { glassLevel: 0 }),
    k(22, { drink: 1 }), k(32, { drink: 0 }),
    k(30, { headTilt: 0.15, sq: 1.0, lid: 0.35, lookY: -0.6, lookX: 0.3 }),
    k(29, { glassKind: 0 }), k(30, { glassKind: 3 }, "hold"), // the glass is now empty (a switch, not a blend)
    ...osc("mOpen", 0.15, 0.0, 34, 46, 4, 0),
    k(52, { wide: 0.45, lid: 0, lookY: 0, lookX: 0, browLY: 0.8, browRY: 0.8, mSmile: 0.65 }, "back"),
    k(58, { shL: 1.3, elL: 1.95, wide: 0.2 }),
    k(68, { shL: 1.65, elL: 0.45, lid: 0.7, mSmile: 0.7 }, "back"),
    k(81, { lid: 0.5 }),
  ] },
  h11_studA: { look: STUDENT_A, frames: 82, seed: 24, blinks: [], keys: [
    k(0, { turn: -0.5, lookX: -0.8, wide: 1.0, lid: 0, mOpen: 0.6, browLY: 0.9, browRY: 0.9, browLT: -0.5, browRT: -0.5, sweat: 1, shR: 0.55, elR: 2.2, shL: 0.55, elL: 2.2 }),
    k(52, { wide: 0.6, mOpen: 0.3, browLT: 0.1, browRT: -0.3 }),
    k(62, { headTilt: 0.25 }, "back"),
  ] },
  h11_studB: { look: STUDENT_B, frames: 82, seed: 25, blinks: [40], keys: [
    k(0, { turn: 0.5, lookX: 0.8, wide: 1.0, lid: 0, mOpen: 0.5, browLY: 0.8, browRY: 0.8, browLT: -0.6, browRT: -0.6 }),
    k(56, { wide: 0.5, mOpen: 0.15, mSkew: -0.4 }),
    k(64, { headTilt: -0.05, lookX: 0.4, lookY: -0.4 }, "back"),
  ] },

  // H12: a week of cholera in fast-forward: wobbling, clutching the belly; at dawn he straightens triumphant; "how?" smirk.
  h12_pett: { look: PETTENKOFER, frames: 159, seed: 26, blinks: [140], wide: 900, keys: [
    // v6: a sick week in bed (lying: lean 1.45, the quilt hides the body), at dawn he springs up on the mattress
    k(0, { lean: 1.45, sq: 0.97, lid: 0.7, sweat: 1, mSmile: -0.6, browLT: -0.6, browRT: -0.6, browLY: 0.3, browRY: 0.3, shL: 0.4, elL: -0.4, shR: 0.4, elR: -0.4, headTilt: 0.1, turn: 0.2 }),
    ...osc("lean", 1.41, 1.48, 4, 92, 10),
    ...osc("mOpen", 0.05, 0.3, 6, 90, 12),
    k(94, { lean: 1.45, lid: 0.9 }),
    k(104, { lean: 0, sq: 1.08, bob: -18, lid: 0, wide: 0.4, sweat: 0, mOpen: 0.3, mSmile: 0.8, browLT: 0, browRT: 0, browLY: 0.7, browRY: 0.7, shL: 2.6, elL: 0.3, shR: 2.6, elR: 0.3, headTilt: 0.0, turn: 0.1 }, "back"),
    k(114, { sq: 1.02, bob: 0, mOpen: 0 }, "out"),
    k(124, { shL: 0.3, elL: -0.2, shR: 0.3, elR: -0.2, wide: 0, mSmile: 0.4 }),
    k(134, { ...SMUG, browRY: 0.9, headTilt: 0.16 }, "back"),
  ] },

  // H13 v6: Munich 1854, the young Pettenkofer lies sick on the cobbles, gets up, and the 1854 medal appears on his chest.
  h13y_pett: { look: PETT_YOUNG, frames: 105, seed: 29, blinks: [80], wide: 900, keys: [
    k(0, { lean: 1.45, sq: 0.97, lid: 0.8, sweat: 1, mSmile: -0.55, browLT: -0.6, browRT: -0.6, shL: 1.4, elL: 0.3, shR: 1.4, elR: 0.3, medal: 0 }),
    ...osc("sq", 0.96, 1.0, 4, 40, 8),
    k(42, { lean: 1.45, lid: 0.9 }),
    k(56, { lean: 0, sq: 1.06, bob: -10, lid: 0.25, sweat: 0, mSmile: 0.5, browLT: 0, browRT: 0, browLY: 0.5, browRY: 0.5, shL: 0.3, elL: -0.2, shR: 0.3, elR: -0.2 }, "back"),
    k(60, { medal: 1 }, "back"),
    k(68, { turn: 0.1, lookX: 0, lookY: 0, lid: 0.75, mSmile: 0.7, shR: 0.6, elR: -1.6, sq: 1.04, bob: 0 }, "back"),
    ...osc("elR", -1.6, -1.35, 74, 94, 5, -1.6),
    k(100, { lid: 0.4 }),
  ] },

  // H13: looks up at his 1854 portrait, then proudly taps the medal on his chest.
  h13_pett: { look: PETTENKOFER, frames: 105, seed: 27, blinks: [40], keys: [
    k(0, { medal: 1, turn: -0.3, lookX: -0.6, lookY: -0.7, lid: 0.3, mSmile: 0.2, shL: 1.4, elL: 0.3 }),
    k(58, { lookY: -0.6 }),
    k(68, { turn: 0.1, lookX: 0, lookY: 0, lid: 0.75, mSmile: 0.7, shL: 0.3, elL: -0.2, shR: 0.6, elR: -1.6, sq: 1.04 }, "back"),
    ...osc("elR", -1.6, -1.35, 74, 94, 5, -1.6),
    k(100, { lid: 0.4 }),
  ] },

  // H14: Koch's men: one holds the weak tube, both shrug.
  h14_kA: { look: KOCHMAN_A, frames: 72, seed: 28, blinks: [20], keys: [
    k(0, { holdL: 1, shL: 0.55, elL: 1.55, turn: 0.3, lookX: 0.5, lid: 0.45, mSkew: 0.4, mSmile: 0.2 }),
    k(28, { sq: 0.97, shR: 0.6, elR: -0.6 }),
    k(36, { sq: 1.03, shR: 1.9, elR: -1.6, headTilt: 0.26, browLY: 0.7, browRY: 0.7, lid: 0.55, lookX: 0 }, "back"),
    ...talk(36, 58),
    k(66, { headTilt: 0.18 }),
  ] },
  h14_kB: { look: KOCHMAN_B, frames: 72, seed: 29, blinks: [50], keys: [
    k(0, { turn: -0.3, lookX: -0.5, lid: 0.45, mSkew: -0.3 }),
    k(30, { sq: 0.96 }),
    k(39, { sq: 1.04, shR: 1.9, elR: -1.6, shL: 1.9, elL: -1.6, headTilt: 0.02, browLY: 0.7, browRY: 0.7, mSkew: -0.6, mSmile: 0.3, lookX: 0 }, "back"),
    k(66, { headTilt: 0.06 }),
  ] },

  // H19: raises the clear glass to the camera with a smug look.
  h19_pett: { look: PETTENKOFER, frames: 78, seed: 30, blinks: [64], keys: [
    k(0, { glassOn: 1, glassKind: 1, shR: 1.2, elR: 1.3, lookX: 0.6, lookY: -0.3, lid: 0.35, mSmile: 0.2 }),
    k(16, { sq: 0.97, shR: 1.1, elR: 1.2 }),
    k(26, { sq: 1.04, shR: 1.8, elR: 1.0, lookX: 0, lookY: 0, ...SMUG, browRY: 0.9, mSmile: 0.5 }, "back"),
    k(32, { sq: 1.0, drink: 0 }, "out"),
    k(42, { drink: 0.5, lookX: 0.5, lookY: -0.2 }, "back"),   // v6: on "в стакане" (f38) the glass comes up beside his face, into frame
    k(76, { drink: 0.5 }),
  ] },
};
