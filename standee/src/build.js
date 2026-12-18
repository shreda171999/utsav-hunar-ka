// Builds the editable PowerPoint from slides.js and the layers made by render.js.
// Slide size 7.5" x 13.333" (9:16 portrait). Grid unit = 1 pt (540 x 960).
const path = require('path');
const fs = require('fs');
const pptxgen = require('pptxgenjs');
const { slides, C } = require('./slides');

const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'build');
const FILE = path.join(OUT, 'NTPC-Farakka-CSR-Stories-of-Change-Standee.pptx');
const u = (v) => v / 72; // grid unit -> inches

const FONTS = { K: ['Kalam', true], KR: ['Kalam', false], M: ['Mukta', false], MS: ['Mukta SemiBold', false], MX: ['Mukta ExtraBold', false] };

const pres = new pptxgen();
pres.defineLayout({ name: 'STANDEE_9x16', width: 7.5, height: 13.333 });
pres.layout = 'STANDEE_9x16';
pres.author = 'NTPC Farakka CSR';
pres.title = 'Stories of Change: NTPC Farakka CSR, Basant Mela 2026';
pres.theme = { headFontFace: 'Kalam', bodyFontFace: 'Mukta' };

// Two layouts: dark (photo and navy slides) and light (white slides). Footer and logo live on the layout; the logo sits on a white card on dark and photo slides.
function footer(dark, card = dark) {
  return [
    { text: { text: 'NTPC FARAKKA CSR\nBASANT MELA 2026', options: { x: u(30), y: u(884), w: u(260), h: u(40), margin: 0, fontFace: 'Mukta', bold: true, fontSize: 13, charSpacing: 1.5, color: dark ? C.white : C.blue, lineSpacingMultiple: 1.0, valign: 'top' } } },
    // Big NTPC logo, top left. On dark and photo slides it sits on a white card so it stays visible over any picture.
    card
      ? { image: { path: path.join(ROOT, 'src', 'logo-card.png'), x: u(12), y: u(10), w: u(164), h: u(117) } }
      : { image: { path: path.join(ROOT, 'src', 'logo.png'), x: u(18), y: u(14), w: u(152), h: u(103) } },
  ];
}
pres.defineSlideMaster({ title: 'Story dark', background: { color: C.ink }, objects: footer(true) });
pres.defineSlideMaster({ title: 'Story light', background: { color: C.white }, objects: footer(false) });
pres.defineSlideMaster({ title: 'Story photo', background: { color: C.white }, objects: footer(false, true) });

function addText(slide, t, i) {
  const common = { x: u(t.x), y: u(t.y), w: u(t.w), h: u(t.h), margin: 0, isTextBox: true, valign: t.v || 'top', align: t.a || 'left', lineSpacingMultiple: t.lh || 1.0, fit: 'none', objectName: `Text ${i + 1}` };
  if (Array.isArray(t.t)) {
    const runs = t.t.map((r) => {
      const [face, bold] = FONTS[r.o.f];
      return { text: r.text, options: { fontFace: face, bold, fontSize: r.o.s, color: r.o.c, breakLine: !!r.o.br, charSpacing: r.o.cs || 0 } };
    });
    slide.addText(runs, common);
  } else {
    const [face, bold] = FONTS[t.f];
    slide.addText(t.t, { ...common, fontFace: face, bold, fontSize: t.s, color: t.c, charSpacing: t.cs || 0 });
  }
}

let section = null;
for (const s of slides) {
  const dark = s.style === 'A' || s.style === 'N';
  if (s.section !== section) { pres.addSection({ title: s.section }); section = s.section; }
  const slide = pres.addSlide({ masterName: dark ? 'Story dark' : s.style === 'B' ? 'Story photo' : 'Story light', sectionTitle: s.section });
  if (s.hidden) slide.hidden = true;

  // photo layer as the slide background (Format Background > Picture to swap it)
  if (s.photo) slide.background = { path: path.join(OUT, `bg-${s.n}.jpg`) };

  for (const sh of s.shapes || []) {
    const type = { roundRect: pres.shapes.ROUNDED_RECTANGLE, rect: pres.shapes.RECTANGLE, ellipse: pres.shapes.OVAL }[sh.shape];
    const opt = { x: u(sh.x), y: u(sh.y), w: u(sh.w), h: u(sh.h), fill: { color: sh.fill }, line: { type: 'none' }, objectName: 'Panel' };
    if (sh.shape === 'roundRect') opt.rectRadius = u(sh.r);
    slide.addShape(type, opt);
  }

  (s.images || []).forEach((im, i) => {
    const file = im.crop ? path.join(OUT, `img-${s.n}-${i}.jpg`) : path.join(ROOT, im.img);
    if (im.frame) {
      slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: u(im.x - 8), y: u(im.y - 8), w: u(im.w + 16), h: u(im.h + 16), fill: { color: C.white }, line: { type: 'none' }, rectRadius: u(12), objectName: 'QR frame' });
    }
    slide.addImage({ path: file, x: u(im.x), y: u(im.y), w: u(im.w), h: u(im.h), rounding: !!im.round, objectName: `Photo ${i + 1}`, altText: im.img.replace(/^.*\//, '') });
  });

  if (s.doodle) {
    slide.addImage({ path: path.join(OUT, `doodle-${s.n}.png`), x: 0, y: 0, w: 7.5, h: 13.333, objectName: 'Chalk drawings', altText: 'Hand-drawn chalk illustrations' });
  }

  s.text.forEach((t, i) => addText(slide, t, i));
  slide.addNotes(`${s.notes}\n\nOn screen for ${s.secs} seconds.`);
}

pres.writeFile({ fileName: FILE }).then(() => {
  fs.writeFileSync(path.join(OUT, 'timings.json'), JSON.stringify(slides.map((s) => s.secs)));
  console.log('Wrote', FILE);
});
