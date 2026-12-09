// Final assembly of the Blender cut: 19 rendered shots back to back (hard cuts), word captions, the sound mix.
// Shots live in public/shots/<name>.mp4 (rendered by rshot.sh); mix in public/audio/mix_v5_final.wav.
import React from "react";
import { AbsoluteFill, Sequence, OffthreadVideo, Audio, staticFile } from "remotion";
import { Captions, groupWords } from "./Captions";
import { WORDS } from "./words";

export const CUT: [string, number][] = [
  ["h01_hook", 129], ["h02_hamburg", 105], ["h03_koch", 63], ["h04_micro", 69], ["h05_munich", 141], ["h06_train", 108],
  ["h07_soda", 69], ["h08_chart", 72], ["h09_cake", 135], ["h10_helmet", 44], ["h11_drink", 82], ["h12_week", 159],
  ["h13_portrait", 105], ["h14_kochmen", 72], ["h15_border", 135], ["h16_filter", 39], ["h17_street", 99], ["h18_jars", 66], ["h19_final", 78],
];
export const FINAL_FRAMES = CUT.reduce((a, [, n]) => a + n, 0);
const CARDS = groupWords(WORDS);

export const FinalCut: React.FC = () => {
  let at = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      {CUT.map(([name, n]) => {
        const from = at; at += n;
        return (
          <Sequence key={name} from={from} durationInFrames={n}>
            <OffthreadVideo src={staticFile(`shots/${name}.mp4`)} muted />
          </Sequence>
        );
      })}
      <Captions cards={CARDS} />
      <Audio src={staticFile("audio/mix_v5_final.wav")} />
    </AbsoluteFill>
  );
};

// v6: the picture is pre-edited by edl.py (pauses cut, dissolves) into shots/edit_v6.mp4; captions and mix re-timed to match.
import { WORDS_V6 } from "./words_v6";
export const FINAL6_FRAMES = 1705;
const CARDS6 = groupWords(WORDS_V6);
export const FinalCut6: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: "#000" }}>
    <OffthreadVideo src={staticFile("shots/edit_v6.mp4")} muted />
    <Captions cards={CARDS6} />
    <Audio src={staticFile("audio/mix_v6_final.wav")} />
  </AbsoluteFill>
);
