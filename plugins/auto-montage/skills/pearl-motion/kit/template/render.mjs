#!/usr/bin/env node
/* Pearl Motion renderer: opens index.html in the installed Chrome/Edge, seeks frame by frame, pipes frames to ffmpeg.
   node render.mjs                     -> out/film.mp4 (with audio if P.film({audio}) is set)
   node render.mjs --sheet 16          -> out/sheet.jpg, 16 evenly spaced frames on one sheet
   node render.mjs --stills 1.2,4,7.5  -> out/stills/t_*.png at these seconds
   node render.mjs --range 3-6         -> out/film.mp4 for a part only
   options: --out path, --crf 16, --cols 4 */
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const require = createRequire(import.meta.url);
const dir = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const opt = (name, def) => { const i = argv.indexOf('--' + name); return i < 0 ? def : (argv[i + 1] ?? true); };

let chromium;
try { ({ chromium } = require('playwright-core')); }
catch { console.error('playwright-core not found. Run once in this folder: npm i playwright-core  (no browser download, the installed Chrome/Edge is used)'); process.exit(2); }

async function launch() {
  const args = ['--force-color-profile=srgb', '--hide-scrollbars', '--disable-lcd-text', '--autoplay-policy=no-user-gesture-required'];
  if (process.env.PEARL_CHROME) return chromium.launch({ executablePath: process.env.PEARL_CHROME, args });
  for (const channel of ['chrome', 'msedge']) { try { return await chromium.launch({ channel, args }); } catch { /* try next */ } }
  console.error('No Chrome or Edge found. Set PEARL_CHROME to a browser executable.'); process.exit(2);
}
function ffmpeg(args) {
  const p = spawn('ffmpeg', args, { stdio: ['pipe', 'ignore', 'pipe'] });
  let err = ''; p.stderr.on('data', d => { err = (err + d).slice(-3000); });
  const done = new Promise((res, rej) => p.on('close', c => c === 0 ? res() : rej(new Error('ffmpeg failed:\n' + err))));
  return { p, done };
}
const write = (stream, buf) => new Promise(res => stream.write(buf) ? res() : stream.once('drain', res));

const browser = await launch();
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', e => errors.push(String(e.message || e)));
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
await page.goto(pathToFileURL(path.join(dir, 'index.html')).href + '?render');
try { await page.waitForFunction(() => window.__pearl || window.__pearlError, null, { timeout: 30000 }); }
catch { console.error('Film did not start (P.start() missing?)\n' + errors.join('\n')); await browser.close(); process.exit(1); }
const fatal = await page.evaluate(() => window.__pearlError || null);
if (fatal) { console.error('Film error: ' + fatal); await browser.close(); process.exit(1); }
const info = await page.evaluate(() => { const p = window.__pearl; return { duration: p.duration, fps: p.fps, W: p.W, H: p.H, audio: p.audio }; });
await page.setViewportSize({ width: info.W, height: info.H });
const seek = t => page.evaluate(t => { window.__pearl.seek(t); if (window.__pearlError) throw new Error(window.__pearlError); }, t);
const shot = type => page.screenshot(type === 'png' ? { type: 'png' } : { type: 'jpeg', quality: 93 });
const outDir = path.join(dir, 'out'); fs.mkdirSync(outDir, { recursive: true });
console.log(`film ${info.W}x${info.H} @${info.fps} fps, ${info.duration.toFixed(2)} s`);

if (opt('stills')) {
  const sd = path.join(outDir, 'stills'); fs.mkdirSync(sd, { recursive: true });
  for (const t of String(opt('stills')).split(',').map(Number)) {
    await seek(t); fs.writeFileSync(path.join(sd, `t_${t.toFixed(2).padStart(6, '0')}.png`), await shot('png'));
  }
  console.log('stills -> ' + sd);
} else if (opt('sheet')) {
  /* --sheet N = N evenly spaced frames; --sheet at --at 1.2,4,7 = exact seconds. --w = thumbnail width */
  const [a, b] = opt('range') ? String(opt('range')).split('-').map(Number) : [0, info.duration];
  const list = opt('at') ? String(opt('at')).split(',').map(Number) : null;
  const n = list ? list.length : (parseInt(opt('sheet')) || 16), cols = parseInt(opt('cols', list ? 2 : 4)), rows = Math.ceil(n / cols);
  const tw = parseInt(opt('w', list ? 960 : (info.W >= info.H ? 480 : 270)));
  const out = path.resolve(dir, opt('out', 'out/sheet.jpg'));
  const ff = ffmpeg(['-y', '-f', 'image2pipe', '-framerate', '1', '-c:v', 'mjpeg', '-i', '-', '-frames:v', '1',
    '-vf', `scale=${tw}:-2,tile=${cols}x${rows}:padding=6:color=0xff2a2a`, '-q:v', '3', out]);
  const times = [];
  for (let i = 0; i < n; i++) { const t = list ? list[i] : a + (b - a) * (i + 0.5) / n; times.push(t.toFixed(2)); await seek(t); await write(ff.p.stdin, await shot('jpeg')); }
  ff.p.stdin.end(); await ff.done;
  console.log('sheet -> ' + out + '\ntimes: ' + times.join(' '));
} else {
  const [a, b] = opt('range') ? String(opt('range')).split('-').map(Number) : [0, info.duration];
  const f0 = Math.round(a * info.fps), f1 = Math.round(b * info.fps), out = path.resolve(dir, opt('out', 'out/film.mp4'));
  const audio = info.audio ? path.join(dir, info.audio) : null;
  const args = ['-y', '-f', 'image2pipe', '-framerate', String(info.fps), '-c:v', 'mjpeg', '-i', '-'];
  if (audio && fs.existsSync(audio)) args.push('-ss', String(a), '-i', audio);
  args.push('-vf', 'scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', String(opt('crf', 16)), '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart');
  if (audio && fs.existsSync(audio)) args.push('-c:a', 'aac', '-b:a', '192k');
  args.push('-t', String((f1 - f0) / info.fps), out);
  const ff = ffmpeg(args), t0 = Date.now();
  for (let f = f0; f < f1; f++) {
    await seek(f / info.fps); await write(ff.p.stdin, await shot('jpeg'));
    if ((f - f0) % 150 === 149) console.log(`  ${f - f0 + 1}/${f1 - f0} frames`);
  }
  ff.p.stdin.end(); await ff.done;
  console.log(`video -> ${out} (${((Date.now() - t0) / 1000).toFixed(0)} s render)`);
}
if (errors.length) console.log('page errors:\n' + [...new Set(errors)].join('\n'));
await browser.close();
