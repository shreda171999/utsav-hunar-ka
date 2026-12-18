# Utsav Hunar Ka: embroidered selfie

Mobile web page for the NTPC Farakka CSR stall "उत्सव हुनर का". Visitors scan the QR code, take a selfie, and get it back as hand embroidery in a wooden hoop (Bagicha: photo in a flower garden; Dhaga: portrait made of thread).

- Everything runs on the visitor's phone. No photo is uploaded, and there is no server or analytics.
- Plain static files: `index.html`, `logo.png`, `sw.js` (offline support) and `mp/` (MediaPipe Selfie Segmentation, used to cut the person out of the photo).
- `tools/make_qr.py` makes the printable A4 QR poster: `python3 tools/make_qr.py <web address> qr.png <folder with Mukta fonts>`.
- `samples/` holds sample outputs.
- `activities/` holds printable black-and-white A4 activity sheets for the stall, as PNGs and PDFs (all sheets, set 1 only, set 2 only). Set 1 is about the kantha and jute crafts: hoop maze, jute maze, word hunt, crossword, tangled threads, mirror-the-lotus. Set 2 covers NTPC Farakka's other CSR work: health and eye camp maze, wet/dry waste sorting (Swachhata), a Girl Empowerment Mission careers word hunt, a light-bulb dot-to-dot (saving power), a village map walk, and picture sudoku. Each set has an answer sheet. Remake them with `python3 tools/make_activities.py activities <folder with Mukta, Kalam and Tiro Devanagari Hindi fonts> logo.png [seed]`; a new seed gives new puzzles.
