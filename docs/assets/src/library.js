// Shared motif of the banner (1280×360) and the social preview (1280×640): Clawd in front of a large library.
// drawLibrary(ctx, {h, cx, px, shade, stack}): h = canvas height, cx = Clawd's centre x, px = sprite pixel size,
// shade = darkened area behind the text, stack = books at its feet.
function drawLibrary(x, o = {}) {
  const H = o.h ?? 640, B = H - 40, cx = o.cx ?? 760, px = o.px ?? 16, shade = o.shade ?? { x: 220, y: 60, r: 560 };
  let s = 7; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
  x.fillStyle = '#2a1a10'; x.fillRect(0, 0, 1280, H);
  const P = ['#8c2f2f','#2f4f8c','#3f6b3a','#8c6a2f','#5a3a7a','#2f6f73','#a0522d','#6b2f4f','#c08a3e','#40506b','#7a3324','#2d5e4e'];
  const shelfH = 96;
  for (let row = 0; row * shelfH < H; row++) {
    const y = row * shelfH;
    x.fillStyle = row % 2 ? '#24160d' : '#21140c'; x.fillRect(0, y, 1280, shelfH);
    let bx = 0;
    while (bx < 1280) {
      const w = 10 + Math.floor(r() * 14), h = 56 + Math.floor(r() * 28);
      if (r() < 0.06) { bx += 18 + r() * 20; continue; }
      x.fillStyle = P[Math.floor(r() * P.length)]; x.fillRect(bx, y + shelfH - 14 - h, w - 2, h);
      x.fillStyle = 'rgba(255,255,255,0.10)'; x.fillRect(bx + 2, y + shelfH - 14 - h + 6, w - 6, 3);
      x.fillStyle = 'rgba(255,230,160,0.35)'; x.fillRect(bx + 2, y + shelfH - 14 - h + h * 0.55, w - 6, 2);
      x.fillStyle = 'rgba(0,0,0,0.25)'; x.fillRect(bx + w - 4, y + shelfH - 14 - h, 2, h);
      bx += w;
    }
    x.fillStyle = '#5b3a22'; x.fillRect(0, y + shelfH - 14, 1280, 14);
    x.fillStyle = '#7a5132'; x.fillRect(0, y + shelfH - 14, 1280, 3);
  }
  for (let ux = 0; ux <= 1280; ux += 320) { x.fillStyle = '#4a2f1b'; x.fillRect(ux - 9, 0, 18, H); x.fillStyle = '#6b4528'; x.fillRect(ux - 9, 0, 4, H); }
  let g = x.createRadialGradient(cx, B - 180, 40, cx, B - 180, 760); g.addColorStop(0, 'rgba(255,190,120,0.20)'); g.addColorStop(1, 'rgba(0,0,0,0.70)'); x.fillStyle = g; x.fillRect(0, 0, 1280, H);
  g = x.createRadialGradient(shade.x, shade.y, 20, shade.x, shade.y, shade.r); g.addColorStop(0, 'rgba(10,6,4,0.88)'); g.addColorStop(0.55, 'rgba(10,6,4,0.60)'); g.addColorStop(1, 'rgba(10,6,4,0)'); x.fillStyle = g; x.fillRect(0, 0, 1280, H);
  g = x.createLinearGradient(0, B - 60, 0, H); g.addColorStop(0, '#3a2414'); g.addColorStop(1, '#1c110a'); x.fillStyle = g; x.fillRect(0, B - 52, 1280, 92);
  x.fillStyle = 'rgba(0,0,0,0.35)'; x.beginPath(); x.ellipse(cx, B, 10.6 * px, 22 * px / 16, 0, 0, 7); x.fill();
  const ox = cx - 8 * px, oy = B - 15 * px, O = '#d97757', D = '#b85e40', K = '#1b1b1b';
  ['....OOOOOOOO....','...OOOOOOOOOO...','..OOOOOOOOOOOO..','..OOOKKOOKKOOO..','..OOOKKOOKKOOO..','OOOOOKKOOKKOOOOO',
   'OOOOOOOOOOOOOOOO','..OOOOOOOOOOOO..','..OOOOOOOOOOOO..','..DDDDDDDDDDDD..','..O.O......O.O..','..O.O......O.O..',
   '..O.O......O.O..','..D.D......D.D..'].forEach((line, j) => [...line].forEach((ch, i) => {
    if (ch === '.') return; x.fillStyle = ch === 'O' ? O : ch === 'D' ? D : K; x.fillRect(ox + i * px, oy + j * px, px, px); }));
  x.fillStyle = '#2f4f8c'; x.fillRect(ox - px * 1.5, oy + 5 * px - 8, px * 2.2, px * 2.6); x.fillStyle = '#e9d8c2'; x.fillRect(ox - px * 1.5 + 4, oy + 5 * px - 4, px * 2.2 - 8, 3);
  x.fillStyle = '#3f6b3a'; x.fillRect(ox + 15.3 * px, oy + 5 * px - 10, px * 2.2, px * 2.8); x.fillStyle = '#e9d8c2'; x.fillRect(ox + 15.3 * px + 4, oy + 5 * px - 6, px * 2.2 - 8, 3);
  if (o.stack !== false) [['#8c6a2f',150],['#5a3a7a',130],['#8c2f2f',140]].forEach(([col, w], k) => {
    const sx = cx + 10.6 * px + 0 - k * 6; x.fillStyle = col; x.fillRect(sx, B - 12 - k * 18, w, 18); x.fillStyle = 'rgba(255,255,255,0.12)'; x.fillRect(sx, B - 12 - k * 18, w, 3); });
}
