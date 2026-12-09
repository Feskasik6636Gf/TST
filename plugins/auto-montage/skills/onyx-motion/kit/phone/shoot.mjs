/* Shoots phone/screen.html into textures for Blender: tex/screen.png (whole screen) + tex/<piece>.png and tex/layout.json (boxes in css px).
   run in the project folder:  node phone/shoot.mjs  (needs playwright-core) */
import { createRequire } from 'node:module';
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright-core');
const dir = path.dirname(fileURLToPath(import.meta.url)), tex = path.join(dir, 'tex');
fs.mkdirSync(tex, { recursive: true });
let browser; for (const channel of ['chrome', 'msedge']) { try { browser = await chromium.launch({ channel, args: ['--force-color-profile=srgb', '--hide-scrollbars', '--disable-lcd-text'] }); break; } catch { /* next */ } }
const page = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3 });
await page.goto(pathToFileURL(path.join(dir, 'screen.html')).href);
await page.evaluate(() => document.fonts.ready); await page.waitForLoadState('networkidle');
await page.screenshot({ path: path.join(tex, 'screen.png') });
const pieces = await page.evaluate(() => [...document.querySelectorAll('[data-piece]')].map(e => { const r = e.getBoundingClientRect(); return { name: e.dataset.piece, r: e.dataset.r, x: r.x, y: r.y, w: r.width, h: r.height }; }));
for (const p of pieces) await page.screenshot({ path: path.join(tex, p.name + '.png'), clip: { x: p.x, y: p.y, width: p.w, height: p.h } });
/* the screen without the pieces: in Blender every piece is its own plate, so a lifted piece leaves no double behind */
await page.evaluate(() => document.querySelectorAll('[data-piece]').forEach(e => { e.style.visibility = 'hidden'; }));
await page.screenshot({ path: path.join(tex, 'screen_base.png') });
fs.writeFileSync(path.join(tex, 'layout.json'), JSON.stringify({ W: 390, H: 844, pieces }, null, 1));
await browser.close(); console.log('pieces', pieces.length);
