// Render shots to JPEG frames with headless Chromium + PixiJS.
// Usage: node render.mjs [shotId ...]   (no ids = all shots). Reads out/plan.json.
import { createServer } from 'node:http';
import { readFile, mkdir, rm, writeFile } from 'node:fs/promises';
import { extname, join, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

// require() also finds a globally installed Playwright (ESM import does not).
const { chromium } = createRequire(import.meta.url)('playwright');

const ROOT = fileURLToPath(new URL('.', import.meta.url));
const plan = JSON.parse(await readFile(join(ROOT, 'out', 'plan.json'), 'utf8'));
const wanted = process.argv.slice(2).map(Number);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.png': 'image/png', '.json': 'application/json' };

const server = createServer(async (req, res) => {
  const path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (path.includes('..')) { res.writeHead(403).end(); return; }
  try {
    const file = path === '/' ? 'player/index.html' : path;
    const body = await readFile(join(ROOT, file));
    res.writeHead(200, { 'content-type': types[extname(file)] || 'application/octet-stream' }).end(body);
  } catch { res.writeHead(404).end(); }
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${server.address().port}/`;

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: plan.width, height: plan.height } });
page.on('pageerror', (e) => console.error('page error:', e.message));
await page.goto(url);
await page.waitForFunction(() => window.playerReady === true);

try {
  for (let i = 0; i < plan.shots.length; i++) {
    const shot = plan.shots[i];
    if (wanted.length && !wanted.includes(shot.id)) continue;
    const dir = join(ROOT, 'out', 'frames', `shot_${String(shot.id).padStart(2, '0')}`);
    await rm(dir, { recursive: true, force: true });
    await mkdir(dir, { recursive: true });
    await page.evaluate(([p, idx]) => window.setupShot(p, idx), [plan, i]);
    const frames = Math.round(shot.duration * plan.fps);
    const started = Date.now();
    for (let f = 0; f < frames; f++) {
      const data = await page.evaluate((t) => window.renderFrame(t), f / plan.fps);
      await writeFile(join(dir, `${String(f).padStart(5, '0')}.jpg`), Buffer.from(data.split(',')[1], 'base64'));
    }
    console.log(`render: shot ${shot.id} (${shot.label}) - ${frames} frames in ${((Date.now() - started) / 1000).toFixed(1)}s`);
  }
} finally {
  await browser.close();
  server.close();
}
