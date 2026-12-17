# Stories of Change: NTPC Farakka CSR standee, Basant Mela 2026

A vertical (9:16) PowerPoint for an unattended LED/LCD standee. It loops by itself (about 2 min 40 s) with slow fades.

## Files

- `build/NTPC-Farakka-CSR-Stories-of-Change-Standee.pptx`: the editable deck (13 slides shown, plus 1 hidden quote template)
- `build/NTPC-Farakka-CSR-Stories-of-Change-Standee.pdf`: a PDF copy for review
- `fonts/`: Kalam and Mukta (free Google fonts, SIL Open Font License). **Install these on the PC that plays the deck before the event.** Without them, PowerPoint falls back to other fonts and the hand-lettered look is lost.

## Playing it on the standee

1. Install the fonts in `fonts/` (right-click each .ttf, then Install for all users).
2. Open the deck and press F5. It is set to *Browsed at a kiosk*: it advances on its own and loops until Esc.
3. Set the display to portrait. The slide size is 7.5 x 13.333 in (9:16), so it fills a 1080 x 1920 or 2160 x 3840 screen.

## Editing

- All text is real PowerPoint text. Photos are the slide backgrounds (*Format Background > Picture*), and the chalk drawings are one picture per slide named "Chalk drawings".
- How long each slide stays on screen: *Transitions > After*.
- Sources and anything still to confirm are in each slide's speaker notes.

## Rebuilding from source

```
npm install
npm run build
```

`src/slides.js` holds the copy and layout, `src/render.js` draws the photo and chalk layers (Playwright), `src/build.js` writes the PPTX (pptxgenjs), and `src/kiosk.py` adds the loop, fades and theme. The photos are read from `photos/`.

Note: `src/slides.js`, `photos/` and `build/` are not in this repository on purpose. It is public and publishes to GitHub Pages, and those files hold beneficiary photos, names, quotes and phone numbers. Keep them in a private place.
