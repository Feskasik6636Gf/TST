// Painted textures for the Blender sets (calendars, chart, portrait, labels, counter board), rendered as PNG (sequences).
// remotion render TexSeq public/tex/<kind> --sequence --image-format=png --props='{"kind":"year"}'
import React, { useLayoutEffect, useRef } from "react";
import { useCurrentFrame } from "remotion";
import { drawPerson, PETTENKOFER as P_LOOK } from "./person";
import { setToonStyle, FILM_TOON } from "../engine/toon2d";

type G = CanvasRenderingContext2D;
const INK = "#141017", PAPER = "#f4ecd8";
const clamp = (x: number) => Math.max(0, Math.min(1, x));
const ease = (x: number) => { x = clamp(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const font = (px: number, w = "bold") => `${w} ${px}px Georgia`;

const flipCal = (g: G, W: number, H: number, head: string, val: string, prev: string, k: number) => {
  // wall calendar: red header, big number; page flip = old page rotates up (squash) revealing the new one
  g.fillStyle = "#c9b48a"; g.fillRect(0, 0, W, H);
  const page = (txt: string) => { g.fillStyle = PAPER; g.fillRect(16, 60, W - 32, H - 76); g.fillStyle = INK; g.font = `900 ${Math.round(H * 0.4)}px "Arial Black", Arial, sans-serif`; g.textAlign = "center"; g.fillText(txt, W / 2, H * 0.8); };
  page(val);
  if (k < 1) { g.save(); g.translate(0, 60); g.scale(1, 1 - ease(k)); g.translate(0, -60); page(prev); g.restore(); }
  g.fillStyle = "#b8352f"; g.fillRect(8, 8, W - 16, 64); g.fillStyle = "#fff"; g.font = font(40); g.textAlign = "center"; g.fillText(head, W / 2, 54);
  g.strokeStyle = INK; g.lineWidth = 10; g.strokeRect(5, 5, W - 10, H - 10);
  g.fillStyle = "#555"; for (const x of [W * 0.3, W * 0.7]) { g.beginPath(); g.arc(x, 14, 9, 0, 7); g.fill(); }
};

const chart = (g: G, W: number, H: number, t: number) => {
  g.fillStyle = PAPER; g.fillRect(0, 0, W, H); g.strokeStyle = INK; g.lineWidth = 12; g.strokeRect(6, 6, W - 12, H - 12);
  g.fillStyle = INK; g.font = font(64); g.textAlign = "center"; g.fillText("ЖЕЛУДОК", W / 2, 90);
  g.fillStyle = "#f0a8a8"; g.beginPath(); g.moveTo(260, 160); g.bezierCurveTo(560, 120, 700, 420, 620, 700); g.bezierCurveTo(560, 930, 220, 940, 150, 760); g.bezierCurveTo(100, 620, 260, 560, 300, 420); g.bezierCurveTo(320, 320, 220, 260, 260, 160); g.closePath(); g.fill(); g.lineWidth = 14; g.stroke();
  const dous = clamp((t - 0.25) / 1.4);
  for (let i = 0; i < 7; i++) {
    const x = 230 + i * 55, base = 830 - Math.abs(i - 3) * 18, hgt = (150 + (i % 3) * 40) * (1 - 0.85 * dous) * (0.85 + 0.15 * Math.sin(t * 14 + i));
    g.fillStyle = "#ff7a2a"; g.beginPath(); g.moveTo(x - 34, base); g.quadraticCurveTo(x - 30, base - hgt * 0.6, x, base - hgt); g.quadraticCurveTo(x + 30, base - hgt * 0.6, x + 34, base); g.closePath(); g.fill(); g.lineWidth = 6; g.stroke();
    g.fillStyle = "#ffd84a"; g.beginPath(); g.moveTo(x - 16, base); g.quadraticCurveTo(x, base - hgt * 0.55, x + 16, base); g.fill();
  }
  g.fillStyle = INK; g.font = font(46); g.fillText("КИСЛОТА", W / 2, 900);
  for (let i = 0; i < 4; i++) { const x = 270 + i * 80, y = 660 - (i % 2) * 40; g.strokeStyle = "#2f9ca2"; g.lineWidth = 14; g.lineCap = "round"; g.beginPath(); g.arc(x, y, 22, 0.4, 2.6); g.stroke(); g.strokeStyle = INK; g.lineWidth = 4; g.beginPath(); g.moveTo(x - 10, y - 8); g.lineTo(x - 2, y); g.moveTo(x - 2, y - 8); g.lineTo(x - 10, y); g.stroke(); }
  g.fillStyle = "#ffffff"; g.strokeStyle = INK; g.lineWidth = 5;
  for (let i = 0; i < 26; i++) { const kk = ((t * 0.9 + i * 0.37) % 1); if (t < 0.25 + (i % 5) * 0.08) continue; const x = 220 + ((i * 97) % 340), y = 180 + kk * 640; g.beginPath(); g.arc(x, y, 12 + (i % 3) * 5, 0, 7); g.fill(); g.stroke(); }
  g.fillStyle = "#2a5aa0"; g.font = font(46); g.fillText("+ СОДА", W / 2, 990);
};

const portrait = (g: G, W: number, H: number) => {
  setToonStyle(FILM_TOON);
  const pc = document.createElement("canvas"); pc.width = 700; pc.height = 1280;
  drawPerson(pc.getContext("2d")!, { ...P_LOOK, hair: "side", hairColor: "#3a2a22", sideburns: "#3a2a22" }, { face: { eyes: "squint", brows: "worried", mouth: "frown", sweat: true } });
  g.fillStyle = "#c9a24a"; g.fillRect(0, 0, W, H); g.fillStyle = "#e8dcc0"; g.fillRect(34, 34, W - 68, H - 68);
  g.fillStyle = "#8a5a32"; g.fillRect(70, 300, 460, 260); g.fillStyle = "#6a4224"; g.fillRect(70, 250, 40, 330);
  g.save(); g.translate(330, 420); g.rotate(-Math.PI / 2); g.drawImage(pc, -170, -300, 350, 640); g.restore();
  g.fillStyle = "#7a9ab8"; g.fillRect(150, 430, 380, 130); g.strokeStyle = INK; g.lineWidth = 8; g.strokeRect(150, 430, 380, 130);
  g.fillStyle = INK; g.fillRect(200, 620, 200, 70); g.fillStyle = "#f0dca0"; g.font = font(56); g.textAlign = "center"; g.fillText("1854", 300, 672);
  g.strokeStyle = INK; g.lineWidth = 14; g.strokeRect(7, 7, W - 14, H - 14);
};

const label = (g: G, W: number, H: number, txt: string, col = INK, size = 0.55) => {
  g.fillStyle = PAPER; g.fillRect(0, 0, W, H); g.strokeStyle = INK; g.lineWidth = Math.round(H * 0.07); g.strokeRect(g.lineWidth / 2, g.lineWidth / 2, W - g.lineWidth, H - g.lineWidth);
  g.fillStyle = col; g.font = font(Math.round(H * size)); g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(txt, W / 2, H * 0.54);
};

const dish = (g: G, W: number) => {
  g.fillStyle = "#e6e2b0"; g.beginPath(); g.arc(W / 2, W / 2, W / 2 - 4, 0, 7); g.fill();
  g.strokeStyle = "#2f9ca2"; g.lineCap = "round";
  for (let i = 0; i < 90; i++) { const a = i * 2.39996, r = 30 + (i * 37) % (W / 2 - 50); g.lineWidth = 9; g.beginPath(); g.arc(W / 2 + Math.cos(a) * r, W / 2 + Math.sin(a) * r, 13, a, a + 2.4); g.stroke(); }
};

const board = (g: G, W: number, H: number, f: number) => {
  // Hamburg 1892 notice board: the count of the sick runs up to 17 000, then "УМЕР КАЖДЫЙ ВТОРОЙ"
  g.fillStyle = "#3a2a1c"; g.fillRect(0, 0, W, H); g.fillStyle = PAPER; g.fillRect(24, 24, W - 48, H - 48);
  g.fillStyle = "#b8352f"; g.fillRect(24, 24, W - 48, 110); g.fillStyle = "#fff"; g.font = font(64); g.textAlign = "center"; g.fillText("ГАМБУРГ · 1892", W / 2, 102);
  g.fillStyle = INK; g.font = font(56); g.fillText("ЗАБОЛЕЛИ", W / 2, 230);
  const kk = ease((f - 4) / 46); const n = Math.round(17000 * kk / 10) * 10;
  g.font = `900 140px "Arial Black", Arial, sans-serif`; g.fillText(n.toLocaleString("ru-RU").replace(/ /g, " "), W / 2, 390);
  const d = ease((f - 64) / 8);
  if (d > 0) { g.globalAlpha = d; g.fillStyle = "#b8352f"; g.font = font(44); g.fillText("УМЕР КАЖДЫЙ ВТОРОЙ", W / 2, 495); g.globalAlpha = 1; }
  g.strokeStyle = INK; g.lineWidth = 12; g.strokeRect(24, 24, W - 48, H - 48);
};

export const TEX: Record<string, { w: number; h: number; frames: number; draw: (g: G, W: number, H: number, f: number) => void }> = {
  year: { w: 320, h: 260, frames: 141, draw: (g, W, H, f) => { const t = (f - 40) / 34 * 8; const y = Math.max(0, Math.min(8, Math.floor(t))); flipCal(g, W, H, "ГОД", String(1884 + y), String(1883 + y), y >= 8 || t < 1 ? 1 : (t - Math.floor(t)) * 1.6); } },
  days: { w: 320, h: 260, frames: 159, draw: (g, W, H, f) => { const t = f / 12; const d = Math.max(1, Math.min(7, 1 + Math.floor(t))); flipCal(g, W, H, "ДЕНЬ", String(d), String(d - 1), d >= 7 || f < 12 ? 1 : (t - Math.floor(t)) * 2.5); } },
  chart: { w: 768, h: 1024, frames: 72, draw: (g, W, H, f) => chart(g, W, H, Math.floor(f / 2) / 15) },
  portrait: { w: 600, h: 760, frames: 1, draw: (g, W, H) => portrait(g, W, H) },
  soil: { w: 320, h: 120, frames: 1, draw: (g, W, H) => label(g, W, H, "ЗЕМЛЯ") },
  hamburg: { w: 420, h: 130, frames: 1, draw: (g, W, H) => label(g, W, H, "ГАМБУРГ", "#b71c1c") },
  altona: { w: 420, h: 130, frames: 1, draw: (g, W, H) => label(g, W, H, "АЛЬТОНА", "#1e6b8a") },
  post: { w: 640, h: 200, frames: 1, draw: (g, W, H) => { label(g, W, H, "", INK); g.fillStyle = INK; g.font = font(70); g.textAlign = "center"; g.fillText("ПОЧТА", W / 2, 88); g.font = font(48); g.fillText("ГАМБУРГ → МЮНХЕН", W / 2, 160); } },
  dish: { w: 512, h: 512, frames: 1, draw: (g, W) => dish(g, W) },
  board: { w: 800, h: 560, frames: 105, draw: (g, W, H, f) => board(g, W, H, f) },
  weak: { w: 360, h: 110, frames: 1, draw: (g, W, H) => label(g, W, H, "СЛАБАЯ") },
};

export const TexSeq: React.FC<{ kind: string }> = ({ kind }) => {
  const f = useCurrentFrame(); const ref = useRef<HTMLCanvasElement>(null); const T = TEX[kind];
  useLayoutEffect(() => { const g = ref.current!.getContext("2d")!; g.clearRect(0, 0, T.w, T.h); T.draw(g, T.w, T.h, f); }, [f, kind]);
  return <canvas ref={ref} width={T.w} height={T.h} style={{ width: T.w, height: T.h }} />;
};
