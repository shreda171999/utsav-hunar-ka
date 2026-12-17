# Utsav Hunar Ka: embroidered selfie

Mobile web page for the NTPC Farakka CSR stall "उत्सव हुनर का". Visitors scan the QR code, take a selfie, and get it back as hand embroidery in a wooden hoop (Bagicha: photo in a flower garden; Dhaga: portrait made of thread).

- Everything runs on the visitor's phone. No photo is uploaded, and there is no server or analytics.
- Plain static files: `index.html`, `logo.png`, `sw.js` (offline support) and `mp/` (MediaPipe Selfie Segmentation, used to cut the person out of the photo).
- `tools/make_qr.py` makes the printable A4 QR poster: `python3 tools/make_qr.py <web address> qr.png <folder with Mukta fonts>`.
- `samples/` holds sample outputs.
