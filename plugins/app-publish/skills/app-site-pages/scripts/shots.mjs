#!/usr/bin/env node
// Screenshots of an app's three pages (presentation, assistance, confidentialite) at 360 px (2×) and 1280 px, light
// and dark, plus its card on the home page; fails on horizontal overflow. The full pages go to <work>/shots/ (PNG);
// the PR set goes to docs/screenshots/<slug>-*.jpg, cut to a readable height and compressed like the existing ones.
//
// Usage (from the site's root, francoisgn/francois-g.com, after `npm run build`, with `npx astro preview --port 4329` running):
//   PLAYWRIGHT=<dir>/node_modules/playwright node "${CLAUDE_PLUGIN_ROOT}/skills/app-site-pages/scripts/shots.mjs" <slug> "<app name>" <work dir>
// Playwright is not a dependency of the site: install it in the work folder (see SKILL.md). The browser is the
// installed Google Chrome (channel 'chrome'); set CHROME_CHANNEL='' to use Playwright's own Chromium.
// Needs: node, the site's node_modules (sharp). Output in English, ok/warn/ko coloured on a TTY.
import { createRequire } from 'node:module';
import { mkdirSync } from 'node:fs';
import path from 'node:path';

const tty = process.stdout.isTTY && !process.env.NO_COLOR;
const paint = (code, s) => (tty ? `\x1b[${code}m${s}\x1b[0m` : s);
const ok = (m) => console.log(`${paint(32, 'ok')}   ${m}`);
const warn = (m) => console.log(`${paint(33, 'warn')} ${m}`);
const ko = (m) => { console.error(`${paint(31, 'ko')}   ${m}`); process.exit(1); };

const [slug, appName, work] = process.argv.slice(2);
if (!slug || !appName || !work) ko('usage: shots.mjs <slug> "<app name>" <work dir>');
const require = createRequire(path.join(process.cwd(), 'package.json'));
if (process.env.PLAYWRIGHT && !path.isAbsolute(process.env.PLAYWRIGHT)) ko('PLAYWRIGHT must be an absolute path');
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright');
const sharp = require('sharp');
const base = process.env.BASE_URL || 'http://localhost:4329';
const shots = path.join(work, 'shots');
mkdirSync(shots, { recursive: true });
mkdirSync('docs/screenshots', { recursive: true });

// Spinner on a TTY while the pages render.
const frames = '|/-\\';
let tick = 0;
const spinner = tty ? setInterval(() => process.stdout.write(`\r${frames[tick++ % 4]} rendering…`), 100) : null;
const stopSpinner = () => { if (spinner) { clearInterval(spinner); process.stdout.write('\r\x1b[K'); } };

const channel = process.env.CHROME_CHANNEL ?? 'chrome';
const browser = await chromium.launch(channel ? { channel } : {});
const pages = [['', slug], ['assistance/', `${slug}-support`], ['confidentialite/', `${slug}-privacy`]];
let overflow = false;
try {
  for (const [sub, name] of pages) {
    for (const [width, label] of [[360, 'mobile'], [1280, 'desktop']]) {
      for (const scheme of ['light', 'dark']) {
        const page = await browser.newPage({ viewport: { width, height: 900 }, colorScheme: scheme, deviceScaleFactor: width < 500 ? 2 : 1 });
        const res = await page.goto(`${base}/${slug}/${sub}`, { waitUntil: 'networkidle' });
        if (!res || res.status() !== 200) throw new Error(`/${slug}/${sub} answered ${res?.status()}`);
        const scroll = await page.evaluate(() => document.documentElement.scrollWidth);
        if (scroll > width) { overflow = true; stopSpinner(); warn(`${name} ${label} ${scheme}: ${scroll} px wide for a ${width} px viewport`); }
        await page.screenshot({ path: path.join(shots, `${name}-${label}-${scheme}.png`), fullPage: true });
        await page.close();
      }
    }
  }
  const home = await browser.newPage({ viewport: { width: 1280, height: 900 }, colorScheme: 'light' });
  const homeRes = await home.goto(`${base}/`, { waitUntil: 'networkidle' });
  if (!homeRes || homeRes.status() !== 200) throw new Error(`/ answered ${homeRes?.status()}`);
  // The app card is the article whose heading is exactly the app's name.
  const card = home.locator('article').filter({ has: home.getByRole('heading', { name: appName, exact: true }) });
  if ((await card.count()) !== 1) throw new Error(`${await card.count()} home cards titled "${appName}"`);
  await card.screenshot({ path: path.join(shots, 'home-card-light.png') });
  await home.close();
} catch (e) {
  stopSpinner();
  await browser.close();
  ko(e.message);
} finally {
  stopSpinner();
}
await browser.close();
if (overflow) ko(`horizontal overflow at one width at least (see warnings above); no JPEG written, full pages in ${shots}`);

// The PR set, as for Crédit Immo: [file, max height in px]; mobile files are 720 px wide (360 px at 2×).
const set = [
  [`${slug}-desktop-light`, 2400], [`${slug}-mobile-dark`, 3200],
  [`${slug}-support-desktop-dark`, 2000], [`${slug}-support-mobile-light`, 3200],
  [`${slug}-privacy-desktop-dark`, 1800], [`${slug}-privacy-mobile-light`, 2600],
];
for (const [name, maxHeight] of set) {
  const src = path.join(shots, `${name}.png`);
  const meta = await sharp(src).metadata();
  await sharp(src)
    .extract({ left: 0, top: 0, width: meta.width, height: Math.min(meta.height, maxHeight) })
    .jpeg({ quality: 68, mozjpeg: true })
    .toFile(`docs/screenshots/${name}.jpg`);
  ok(`docs/screenshots/${name}.jpg`);
}
await sharp(path.join(shots, 'home-card-light.png')).jpeg({ quality: 75, mozjpeg: true }).toFile(`docs/screenshots/${slug}-home-card-light.jpg`);
ok(`docs/screenshots/${slug}-home-card-light.jpg`);
ok(`full pages in ${shots}: look at every one (light and dark, 360 px and desktop) before the PR`);
