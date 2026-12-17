// Renders the picture layers of every slide:
//   build/bg-NN.jpg      photo, colour grade and shading (A and B slides)
//   build/doodle-NN.png  chalk drawings on a transparent background
// Text is not drawn here: build.js adds it as editable PowerPoint text.
// Canvas is 540 x 960 CSS px rendered at 2x = 1080 x 1920.
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');
const { slides } = require('./slides');

const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'build');
fs.mkdirSync(OUT, { recursive: true });
const TMP = path.join(OUT, '_layer.html');

const CHALK_DEFS = `
<filter id="chalk" x="-5%" y="-5%" width="110%" height="110%">
  <feTurbulence type="fractalNoise" baseFrequency="1.4" numOctaves="2" seed="3" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="2.6" result="d"/>
  <feTurbulence type="fractalNoise" baseFrequency="2.2" numOctaves="1" seed="9" result="g"/>
  <feColorMatrix in="g" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -2.2 1.6" result="gm"/>
  <feComposite in="d" in2="gm" operator="in"/>
</filter>
<g id="star"><path d="M0,-22 L6,-7 L22,-7 L9,3 L14,19 L0,9 L-14,19 L-9,3 L-22,-7 L-6,-7 Z"/></g>
<g id="spark"><path d="M0,-16 L0,16 M-16,0 L16,0 M-8,-8 L8,8 M8,-8 L-8,8"/></g>
<g id="tick"><path d="M-14,-4 L-6,-12 M-2,-16 L2,-26 M8,-12 L16,-20"/></g>
<g id="flower"><circle r="6"/><path d="M0,-6 C-10,-26 10,-26 0,-6 M6,0 C26,-10 26,10 6,0 M0,6 C10,26 -10,26 0,6 M-6,0 C-26,10 -26,-10 -6,0"/></g>
`;

function img(file) {
  return 'file://' + path.join(ROOT, file);
}

function bgHtml(s) {
  const p = s.photo;
  let body = '';
  if (s.style === 'A') {
    const shade = p.shade || 'linear-gradient(180deg,rgba(10,20,40,.55) 0%,rgba(10,20,40,0) 26%,rgba(10,20,40,0) 50%,rgba(8,14,30,.93) 80%)';
    body = `<img src="${img(p.file)}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:${p.pos};filter:${p.grade || 'brightness(.62) contrast(1.15) saturate(.9)'}">
            <div style="position:absolute;inset:0;background:${shade}"></div>`;
  } else {
    const st = `position:absolute;left:0;top:0;width:540px;height:${p.h}px;object-fit:cover;object-position:${p.pos}`;
    body = `<div style="position:absolute;inset:0;background:#fff"></div>
            <img src="${img(p.file)}" style="${st};filter:grayscale(1) brightness(.92) contrast(1.1)">
            <img src="${img(p.file)}" style="${st};filter:saturate(1.35) contrast(1.05);clip-path:path('${p.swath}')">
            <div style="position:absolute;left:0;top:0;width:540px;height:140px;background:linear-gradient(180deg,rgba(10,20,40,.6),rgba(10,20,40,0))"></div>
            <div style="position:absolute;left:0;top:556px;width:540px;height:404px;background:#fff;border-radius:34px 34px 0 0"></div>`;
  }
  return `<!DOCTYPE html><html><body style="margin:0;width:540px;height:960px;position:relative;overflow:hidden">${body}</body></html>`;
}

function doodleHtml(s) {
  return `<!DOCTYPE html><html><body style="margin:0;width:540px;height:960px;background:transparent">
  <svg width="540" height="960" viewBox="0 0 540 960" fill="none" stroke="#fff" stroke-width="3.2"
       stroke-linecap="round" stroke-linejoin="round"><defs>${CHALK_DEFS}</defs>
    <g filter="url(#chalk)">${s.doodle}</g></svg></body></html>`;
}

(async () => {
  const only = process.argv[2];
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 });
  for (const s of slides) {
    if (only && only !== s.n) continue;
    if (s.photo) {
      fs.writeFileSync(TMP, bgHtml(s)); await page.goto('file://' + TMP, { waitUntil: 'load' });
      await page.screenshot({ path: path.join(OUT, `bg-${s.n}.jpg`), type: 'jpeg', quality: 90 });
    }
    // square crops for round photos: crop = ['x% y%' focal point, zoom]
    for (const [i, im] of (s.images || []).entries()) {
      if (!im.crop) continue;
      const [pos, zoom] = im.crop;
      const html = `<!DOCTYPE html><html><body style="margin:0;width:540px;height:540px;overflow:hidden;position:relative">
        <img src="${img(im.img)}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:${pos};transform:scale(${zoom});transform-origin:${pos}"></body></html>`;
      fs.writeFileSync(TMP, html); await page.goto('file://' + TMP, { waitUntil: 'load' });
      await page.screenshot({ path: path.join(OUT, `img-${s.n}-${i}.jpg`), type: 'jpeg', quality: 92, clip: { x: 0, y: 0, width: 540, height: 540 } });
    }
    if (s.doodle) {
      fs.writeFileSync(TMP, doodleHtml(s)); await page.goto('file://' + TMP, { waitUntil: 'load' });
      await page.screenshot({ path: path.join(OUT, `doodle-${s.n}.png`), omitBackground: true });
    }
  }
  await browser.close();
  fs.rmSync(TMP, { force: true });
})();
