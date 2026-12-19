// Photographie les pages écrites par build.py : PNG à la taille exacte (sans transparence) et planches de relecture.
//   node render.js <dossier de sortie de build.py>
// Sort en erreur si un bloc marqué `must-safe` déborde de la zone sûre de sa ressource.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const out = path.resolve(process.argv[2] || '.');
const manifest = JSON.parse(fs.readFileSync(path.join(out, 'manifest.json'), 'utf8'));
const png = path.join(out, 'png');
const sheets = path.join(out, 'planches');
fs.mkdirSync(png, { recursive: true });
fs.mkdirSync(sheets, { recursive: true });

(async () => {
  const browser = await chromium.launch();
  let failed = false;
  for (const entry of manifest) {
    const page = await browser.newPage({ viewport: { width: entry.w, height: entry.h }, deviceScaleFactor: 1 });
    await page.goto('file://' + entry.html);
    await page.evaluate(() => document.fonts.ready);
    await page.waitForLoadState('networkidle');
    const broken = await page.evaluate(() =>
      Array.from(document.images).filter((i) => !i.complete || i.naturalWidth === 0).map((i) => i.src));
    if (broken.length) { console.error(`${entry.id}: image(s) not loaded: ${broken.join(', ')}`); failed = true; }

    for (const c of entry.clips) {
      await page.screenshot({ path: path.join(png, c.name + '.png'), clip: { x: c.x, y: c.y, width: c.w, height: c.h } });
    }

    if (entry.safe) {
      const [sx, sy, sw, sh] = entry.safe;
      const outside = await page.evaluate(([x, y, w, h]) =>
        Array.from(document.querySelectorAll('.must-safe > *')).map((el) => el.getBoundingClientRect())
          .filter((r) => r.left < x || r.top < y || r.right > x + w || r.bottom > y + h)
          .map((r) => `${Math.round(r.left)},${Math.round(r.top)} ${Math.round(r.width)}x${Math.round(r.height)}`),
      entry.safe);
      if (outside.length) { console.error(`${entry.id}: outside the safe area: ${outside.join(' | ')}`); failed = true; }
      await page.evaluate(([x, y, w, h]) => {
        const g = document.createElement('div');
        g.className = 'safe';
        g.style.cssText = `left:${x}px;top:${y}px;width:${w}px;height:${h}px`;
        document.body.appendChild(g);
      }, [sx, sy, sw, sh]);
      await page.screenshot({ path: path.join(sheets, entry.id + '.png') });
    } else if (entry.clips.length > 1) {
      // Planche de la série : les images côte à côte, séparées, au quart de leur taille.
      const [tw, th, gap] = [Math.round(entry.clips[0].w / 4), Math.round(entry.clips[0].h / 4), 16];
      const imgs = entry.clips.map((c) =>
        `<img src="file://${path.join(png, c.name + '.png')}" style="width:${tw}px;height:${th}px;border-radius:14px">`).join('');
      const html = path.join(sheets, entry.id + '.html');
      fs.writeFileSync(html, `<body style="margin:0;background:#fff;padding:${gap}px;display:flex;gap:${gap}px">${imgs}</body>`);
      const sheet = await browser.newPage({
        viewport: { width: entry.clips.length * (tw + gap) + gap, height: th + 2 * gap }, deviceScaleFactor: 2 });
      await sheet.goto('file://' + html);
      await sheet.waitForLoadState('networkidle');
      await sheet.screenshot({ path: path.join(sheets, entry.id + '.png') });
      await sheet.close();
      fs.unlinkSync(html);
    }
    await page.close();
    console.log(`rendered ${entry.id}: ${entry.clips.length} image(s)`);
  }
  await browser.close();
  process.exit(failed ? 1 : 0);
})();
