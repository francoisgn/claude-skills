// Renders an image from its HTML source (Playwright + Chromium):
//   node render.js "$PWD/docs/assets/src/<name>.html" docs/assets/<name>.png [scale] [WIDTHxHEIGHT]
// Banner: scale 2, 1280x360 (-> 2560x720). Social preview: scale 1, 1280x640 (exactly, under 1 MB).
const { chromium } = require('playwright');
const [w, h] = (process.argv[5] || '1280x640').split('x').map(Number);
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: Number(process.argv[4] || 2) });
await p.goto('file://' + process.argv[2]); await p.screenshot({ path: process.argv[3] }); await b.close(); })();
