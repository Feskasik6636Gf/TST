/* Smoothness probe: seeks the film frame by frame and tracks where the words really are on screen — BEFORE any render.
   Run it from the project folder (it needs playwright-core like render.mjs):
     node "<skill>/kit/tools/probe.mjs" [from] [to] [--html index.html] [--group .dr-word] [--item .dr-ch] [--w 1080] [--h 1920] [--dump 3]
   Per word: top speed, the biggest frame-to-frame speed change (a "jerk") and where it happens.
   Norm: WORST up to 7-8 px/frame2 at 60 fps. 100+ = a teleport: the eye reads it as "the words twitch". */
import { createRequire } from 'node:module';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const { chromium } = createRequire(path.join(process.cwd(), 'x.js'))('playwright-core');
const argv = process.argv.slice(2), pos = [];
const opts = {};
for (let i = 0; i < argv.length; i++) { if (argv[i].startsWith('--')) opts[argv[i].slice(2)] = argv[++i]; else pos.push(argv[i]); }
const from = parseFloat(pos[0] || '0'), to = parseFloat(pos[1] || '8'), fps = 60;
const group = opts.group || '.dr-word', item = opts.item || '.dr-ch';
let browser;
for (const channel of ['chrome', 'msedge']) { try { browser = await chromium.launch({ channel }); break; } catch { /* next */ } }
const page = await browser.newPage({ viewport: { width: +(opts.w || 1080), height: +(opts.h || 1920) }, deviceScaleFactor: 1 });
await page.goto(pathToFileURL(path.join(process.cwd(), opts.html || 'index.html')).href + '?render');
await page.waitForFunction(() => window.__pearl);
const rows = [];
for (let f = Math.round(from * fps); f <= Math.round(to * fps); f++) {
  const t = f / fps;
  const r = await page.evaluate(([t, group, item]) => {
    window.__pearl.seek(t);
    const out = [];
    document.querySelectorAll(group).forEach((bk, i) => {
      const sc = bk.closest('.scene') || bk.parentElement.parentElement;
      if (getComputedStyle(sc).display === 'none' || parseFloat(getComputedStyle(sc).opacity) < 0.5) return;
      const e = bk.querySelector(item); if (!e || parseFloat(e.style.opacity || '1') < 0.9) return;
      const b = e.getBoundingClientRect();
      out.push([i, +(b.left + b.width / 2).toFixed(2), +(b.top + b.height / 2).toFixed(2), +b.height.toFixed(2)]);
    });
    return out;
  }, [t, group, item]);
  rows.push([t, r]);
}
await browser.close();
const tr = {};
rows.forEach(([t, r]) => r.forEach(([i, x, y, h]) => { (tr[i] = tr[i] || []).push([t, x, y, h]); }));
let worst = 0;
for (const i of Object.keys(tr)) {
  const a = tr[i].slice(6); if (a.length < 3) continue; let vmax = 0, jmax = 0, jt = 0, big = 0, hj = 0;   /* the first 6 frames = the letter landing, a jerk there is wanted */
  for (let k = 2; k < a.length; k++) {
    if (a[k][0] - a[k - 2][0] > 2.5 / fps) continue;
    const v1 = [a[k - 1][1] - a[k - 2][1], a[k - 1][2] - a[k - 2][2]], v2 = [a[k][1] - a[k - 1][1], a[k][2] - a[k - 1][2]];
    const sp = Math.hypot(v2[0], v2[1]), j = Math.hypot(v2[0] - v1[0], v2[1] - v1[1]);
    vmax = Math.max(vmax, sp); if (j > jmax) { jmax = j; jt = a[k][0]; } if (j > 3) big++;
    hj = Math.max(hj, Math.abs((a[k][3] - a[k - 1][3]) - (a[k - 1][3] - a[k - 2][3])));
  }
  worst = Math.max(worst, jmax);
  console.log('word ' + i + ': seen ' + a[0][0].toFixed(2) + '-' + a[a.length - 1][0].toFixed(2) + ' s, top speed ' + vmax.toFixed(1) + ' px/frame, worst jerk ' + jmax.toFixed(1) + ' px/frame2 at ' + jt.toFixed(2) + ' s, frames with jerk>3: ' + big + ', size jerk ' + hj.toFixed(2));
}
console.log('WORST ' + worst.toFixed(1) + (worst > 8 ? '  <- too jerky, widen the camera smoothing' : '  OK'));
if (opts.dump) (tr[opts.dump] || []).forEach((p, k, a) => { if (k) console.log(p[0].toFixed(3), (p[1] - a[k - 1][1]).toFixed(1), (p[2] - a[k - 1][2]).toFixed(1), p[3].toFixed(1)); });
