"""Make the printable A4 QR poster for the stall.

Usage:  python3 make_qr.py <web address> <output.png> <fonts folder>
The QR uses the highest error correction (H), so it still scans if part of it
gets dirty or creased. The poster is A4 at 300 dpi (2480 x 3508 pixels).
"""
import sys
import qrcode
from PIL import Image, ImageDraw, ImageFont

url, out, fonts = sys.argv[1], sys.argv[2], sys.argv[3]
W, H = 2480, 3508                      # A4 portrait at 300 dpi
MAG, MAR, CREAM, DARK = '#a8204f', '#e9a23b', '#fff4e6', '#3a0a1c'

qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, border=0, box_size=1)
qr.add_data(url)
qr.make(fit=True)
mods = qr.get_matrix()
n = len(mods)

img = Image.new('RGB', (W, H), MAG)
d = ImageDraw.Draw(img)
f_title = ImageFont.truetype(f'{fonts}/Mukta-ExtraBold.ttf', 250)
f_sub = ImageFont.truetype(f'{fonts}/Mukta-Bold.ttf', 128)
f_foot = ImageFont.truetype(f'{fonts}/Mukta-ExtraBold.ttf', 150)
f_url = ImageFont.truetype(f'{fonts}/Mukta-SemiBold.ttf', 70)

def centre(y, text, font, fill):
    w = d.textlength(text, font=font)
    d.text(((W - w) / 2, y), text, font=font, fill=fill)

def dashes(y, colour, x0=260, x1=W - 260, dash=60, gap=36, th=16):
    """a row of running stitches, like kantha"""
    x = x0
    while x < x1:
        d.rounded_rectangle([x, y, min(x + dash, x1), y + th], radius=th // 2, fill=colour)
        x += dash + gap

centre(170, 'Utsav Hunar Ka', f_title, MAR)
centre(500, 'Scan & get your embroidered selfie!', f_sub, '#ffffff')
dashes(720, MAR)

# white card with the QR code
card = 1840
cx0, cy0 = (W - card) // 2, 840
d.rounded_rectangle([cx0, cy0, cx0 + card, cy0 + card], radius=70, fill='#ffffff')
quiet = 4                                   # standard quiet zone of 4 modules
box = (card - 2 * 90) // (n + 2 * quiet)
side = box * (n + 2 * quiet)
qx0 = cx0 + (card - side) // 2 + quiet * box
qy0 = cy0 + (card - side) // 2 + quiet * box
for r, row in enumerate(mods):
    for c, on in enumerate(row):
        if on:
            d.rectangle([qx0 + c * box, qy0 + r * box, qx0 + (c + 1) * box - 1, qy0 + (r + 1) * box - 1], fill=DARK)

# stitched border round the card
y_card_end = cy0 + card
for (x0, y0, x1, y1) in [(cx0 - 50, cy0 - 50, cx0 + card + 50, cy0 - 50), (cx0 - 50, y_card_end + 50, cx0 + card + 50, y_card_end + 50)]:
    dashes(y0 - 8, CREAM, x0, x1, 50, 30, 14)
x = cy0 - 50
while x < y_card_end + 50:
    for xx in (cx0 - 58, cx0 + card + 44):
        d.rounded_rectangle([xx, x, xx + 14, min(x + 50, y_card_end + 50)], radius=7, fill=CREAM)
    x += 80

dashes(y_card_end + 170, MAR)
centre(y_card_end + 280, 'NTPC Farakka CSR', f_foot, '#ffffff')
centre(y_card_end + 520, url.replace('https://', ''), f_url, CREAM)

img.save(out, dpi=(300, 300))
print('saved', out, img.size, 'QR modules:', n, 'module size px:', box)
