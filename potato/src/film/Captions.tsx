import React from "react";
import { useCurrentFrame, useVideoConfig, staticFile, delayRender, continueRender } from "remotion";

// Ricks Clips caption spec (measured): Montserrat Black/ExtraBold, ~72 px at 1080 wide, white #fdfdfd,
// black stroke ~7 px @1080, hard drop shadow 4 px down-right with soft tail, baseline y = 1376 (917 @720),
// 1-2 words per card (function words paired), hard cut, shown ~1 frame before the word.
export type Word = [number, number, string];

const SHORT = new Set(["в", "и", "а", "но", "на", "не", "из", "от", "по", "за", "что", "как", "он", "я", "ни", "их", "то,", "ту", "под", "через", "ему", "его", "это", "та", "наш", "уже", "сам"]);

export const groupWords = (words: Word[]) => {
  const cards: { t0: number; t1: number; text: string }[] = [];
  let i = 0;
  while (i < words.length) {
    const w = words[i];
    let text = w[2];
    let end = w[1];
    const clean = text.toLowerCase().replace(/[.,!?:—]/g, "");
    const endsSentence = /[.!?,:]$/.test(text);
    if (!endsSentence && i + 1 < words.length && (SHORT.has(clean) || clean.length <= 2) && words[i + 1][2].length <= 9) {
      text += " " + words[i + 1][2];
      end = words[i + 1][1];
      i++;
    }
    cards.push({ t0: w[0], t1: end, text });
    i++;
  }
  for (let k = 0; k < cards.length - 1; k++) cards[k].t1 = cards[k + 1].t0;
  // a card must stay on screen for at least 4 frames (0.13 s): merge a flash into the next card
  for (let k = 0; k < cards.length - 1; ) {
    if (cards[k].t1 - cards[k].t0 < 0.13 && (cards[k].text + " " + cards[k + 1].text).length <= 20) {
      cards[k + 1] = { t0: cards[k].t0, t1: cards[k + 1].t1, text: cards[k].text + " " + cards[k + 1].text };
      cards.splice(k, 1);
    } else k++;
  }
  return cards;
};

let fontLoaded = false;
const ensureFont = () => {
  if (fontLoaded) return;
  fontLoaded = true;
  const h = delayRender("font");
  const f = new FontFace("RCMontserrat", `url(${staticFile("fonts/Montserrat.ttf")})`, { weight: "100 900" });
  f.load().then((ff) => { (document as any).fonts.add(ff); continueRender(h); }).catch(() => continueRender(h));
};

export const Captions: React.FC<{ cards: { t0: number; t1: number; text: string }[]; offset?: number }> = ({ cards, offset = 0 }) => {
  ensureFont();
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps + 1 / fps - offset;
  let c: { t0: number; t1: number; text: string } | undefined;
  for (const k of cards) if (t >= k.t0 && t < k.t1) c = k;
  if (!c) return null;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: 1376 - 72, textAlign: "center", fontFamily: "RCMontserrat, Montserrat, Arial Black, sans-serif", fontWeight: 800, fontSize: 72, color: "#fdfdfd", WebkitTextStroke: "10px #050505", paintOrder: "stroke fill", textShadow: "5px 6px 0 #000, 7px 9px 6px rgba(0,0,0,0.4)", letterSpacing: -1.5, lineHeight: "90px" }}>
      {c.text}
    </div>
  );
};
