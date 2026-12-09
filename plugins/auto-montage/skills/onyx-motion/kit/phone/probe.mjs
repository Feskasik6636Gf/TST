/* Debug: where an element really sits on screen at a film second.  usage: node phone/probe.mjs "<selector>" t1,t2,...
   Prints the centre of its bounding box as a share of the frame (0.5 0.5 = frame centre) and its width share. */
import { createRequire } from 'node:module';
import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright-core');
const dir = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const browser = await chromium.launch({ channel: 'chrome', args: ['--force-color-profile=srgb', '--hide-scrollbars'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
await page.goto(pathToFileURL(path.join(dir, 'index.html')).href + '?render');
await page.waitForFunction(() => window.__pearl || window.__pearlError, null, { timeout: 60000 });
for (const t of process.argv[3].split(',').map(Number)) {
  const r = await page.evaluate(([sel, t]) => { window.__pearl.seek(t); const e = [...document.querySelectorAll(sel)].find(e => e.getClientRects().length); if (!e) return null;
    const b = e.getBoundingClientRect(); return [((b.left + b.right) / 2 / innerWidth).toFixed(3), ((b.top + b.bottom) / 2 / innerHeight).toFixed(3), (b.width / innerWidth).toFixed(3)]; }, [process.argv[2], t]);
  console.log(t, r && r.join(' '));
}
await browser.close();
