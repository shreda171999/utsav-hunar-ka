"""Black-and-white A4 QR poster for the stall (prints cleanly on any B&W printer).

Usage:  python3 make_qr_bw.py <web address> <output.png> <fonts folder> <logo.png>
A4 portrait at 300 dpi (2480 x 3508). QR uses the highest error correction (H).
"""
import math, random, sys
import qrcode
from PIL import Image, ImageDraw, ImageFont, ImageOps

url, out, fonts, logo_path = sys.argv[1:5]
W, H = 2480, 3508
K = 0          # black
G = 150        # mid grey for soft details
random.seed(7)

img = Image.new('L', (W, H), 255)
d = ImageDraw.Draw(img)
F = lambda name, size: ImageFont.truetype(f'{fonts}/{name}', size)

# ---------- stitch helpers ----------
def run(points, dash=44, gap=26, width=12, fill=K, closed=False):
    """kantha running stitch along a polyline"""
    pts = points + ([points[0]] if closed else [])
    carry, on = 0.0, True
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg == 0:
            continue
        t = 0.0
        while t < seg - 1e-9:
            step = (dash if on else gap) - carry
            ends_here = t + step >= seg          # the segment runs out before this stitch/gap is finished
            t1 = seg if ends_here else t + step
            if on:
                a = (x0 + (x1 - x0) * t / seg, y0 + (y1 - y0) * t / seg)
                b = (x0 + (x1 - x0) * t1 / seg, y0 + (y1 - y0) * t1 / seg)
                d.line([a, b], fill=fill, width=width)
                for p in (a, b):
                    d.ellipse([p[0] - width / 2, p[1] - width / 2, p[0] + width / 2, p[1] + width / 2], fill=fill)
            if ends_here:
                carry += t1 - t
            else:
                carry, on = 0.0, not on
            t = t1

def circle_pts(cx, cy, r, n=360, a0=0, a1=2 * math.pi):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]

def ellipse_pts(cx, cy, a, b, rot, n=60):
    c, s = math.cos(rot), math.sin(rot)
    return [(cx + a * math.cos(t) * c - b * math.sin(t) * s, cy + a * math.cos(t) * s + b * math.sin(t) * c)
            for t in [2 * math.pi * i / n for i in range(n + 1)]]

def rrect_pts(x0, y0, x1, y1, r, n=12):
    pts = []
    for cx, cy, a in [(x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)]:
        pts += [(cx + r * math.cos(a + math.pi / 2 * i / n), cy + r * math.sin(a + math.pi / 2 * i / n)) for i in range(n + 1)]
    return pts

def knot(x, y, r=13, fill=K):
    d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

def lazy_daisy(cx, cy, r, petals=6, rot=0.0, w=9):
    for k in range(petals):
        a = rot + 2 * math.pi * k / petals
        px, py = cx + math.cos(a) * r * 0.55, cy + math.sin(a) * r * 0.55
        d.line(ellipse_pts(px, py, r * 0.46, r * 0.2, a), fill=K, width=w, joint='curve')
        tip = (cx + math.cos(a) * r * 1.04, cy + math.sin(a) * r * 1.04)
        knot(*tip, r=w * 0.6)
    for i in range(5):
        a = 2 * math.pi * i / 5 + rot
        knot(cx + math.cos(a) * r * 0.13, cy + math.sin(a) * r * 0.13, r=w * 0.9)

def satin_leaf(x, y, ang, L, wd, w=6):
    ax, ay, px, py = math.cos(ang), math.sin(ang), -math.sin(ang), math.cos(ang)
    outline = []
    for side in (1, -1):
        seq = range(0, 21) if side == 1 else range(20, -1, -1)
        for i in seq:
            t = i / 20
            hw = wd / 2 * math.sin(math.pi * t) * side
            outline.append((x + ax * L * t + px * hw, y + ay * L * t + py * hw))
    d.line(outline, fill=K, width=w, joint='curve')
    for i in range(2, 18, 2):            # fishbone stitches
        t = i / 20
        hw = wd / 2 * math.sin(math.pi * t) * 0.8
        c = (x + ax * L * (t + 0.06), y + ay * L * (t + 0.06))
        for side in (1, -1):
            d.line([(x + ax * L * t + px * hw * side, y + ay * L * t + py * hw * side), c], fill=K, width=w - 1)

def stem(x0, y0, x1, y1, bend=0.2):
    mx, my = (x0 + x1) / 2 + (y1 - y0) * bend, (y0 + y1) / 2 - (x1 - x0) * bend
    pts = [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * mx + t * t * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * my + t * t * y1) for t in [i / 40 for i in range(41)]]
    run(pts, dash=26, gap=14, width=8)
    return pts

def spray(x, y, size, flip=1):
    """a little hand-embroidered flower spray"""
    s = stem(x, y + size * 1.3, x + flip * size * 0.2, y, 0.15 * flip)
    lazy_daisy(x + flip * size * 0.2, y, size * 0.55, 6, random.random())
    mid = s[22]
    satin_leaf(mid[0], mid[1], math.radians(-150 if flip > 0 else -30), size * 0.55, size * 0.24)
    low = s[32]
    satin_leaf(low[0], low[1], math.radians(-25 if flip > 0 else -155), size * 0.5, size * 0.22)

def centre(y, text, font, fill=K, x=W / 2):
    w = d.textlength(text, font=font)
    d.text((x - w / 2, y), text, font=font, fill=fill)

def tilted_text(text, font, cx, cy, deg, fill=K):
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0] + 40, bbox[3] - bbox[1] + 60
    layer = Image.new('L', (tw, th), 0)
    ImageDraw.Draw(layer).text((20 - bbox[0], 30 - bbox[1]), text, font=font, fill=255)
    layer = layer.rotate(deg, resample=Image.BICUBIC, expand=True)
    ink = Image.new('L', layer.size, fill)
    img.paste(ink, (int(cx - layer.width / 2), int(cy - layer.height / 2)), layer)

# ---------- page border: two rows of kantha running stitch ----------
run(rrect_pts(80, 80, W - 80, H - 80, 70), dash=54, gap=30, width=14, closed=True)
run(rrect_pts(122, 122, W - 122, H - 122, 50), dash=24, gap=22, width=8, closed=True)
for (x, y) in [(150, 150), (W - 150, 150), (150, H - 150), (W - 150, H - 150)]:
    knot(x, y, 16)

# ---------- logo, top left, title ----------
logo = Image.open(logo_path).convert('RGBA')
lw = 340
logo = logo.resize((lw, round(logo.height * lw / logo.width)), Image.LANCZOS)
gray = ImageOps.grayscale(logo.convert('RGB'))
img.paste(gray, (200, 196), logo.split()[3])

centre(500, 'उत्सव हुनर का', F('TiroDevanagariHindi-Regular.ttf', 250))
centre(836, 'UTSAV HUNAR KA', F('Mukta-ExtraBold.ttf', 92))
tilted_text('काँथा के संग, उत्सव की उमंग', F('Kalam-Bold.ttf', 118), W / 2, 1040, 1.5)

# ---------- embroidery hoop with the QR inside ----------
CX, CY, R = W / 2, 1985, 640
d.ellipse([CX - R - 64, CY - R - 64, CX + R + 64, CY + R + 64], outline=K, width=16)        # outer ring
d.ellipse([CX - R - 30, CY - R - 30, CX + R + 30, CY + R + 30], outline=K, width=8)         # inner ring
for i in range(70):                                                                         # wood grain
    a = random.random() * 2 * math.pi
    rr = R + 38 + random.random() * 18
    d.arc([CX - rr, CY - rr, CX + rr, CY + rr], math.degrees(a), math.degrees(a) + 6 + random.random() * 18, fill=G, width=3)
run(circle_pts(CX, CY, R - 18), dash=30, gap=18, width=7)                                   # stitched edge of the cloth
cy = CY - R - 64                                                                            # brass clasp
d.rounded_rectangle([CX - 80, cy - 60, CX + 80, cy + 6], radius=12, fill=255, outline=K, width=10)
d.rectangle([CX - 26, cy - 140, CX + 26, cy - 60], fill=255, outline=K, width=10)
for y in range(int(cy - 128), int(cy - 66), 16):
    d.line([(CX - 26, y), (CX + 26, y + 8)], fill=K, width=5)
d.rounded_rectangle([CX - 140, cy - 38, CX - 80, cy - 10], radius=8, fill=255, outline=K, width=8)
d.rounded_rectangle([CX + 80, cy - 38, CX + 140, cy - 10], radius=8, fill=255, outline=K, width=8)

qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, border=0, box_size=1)
qr.add_data(url)
qr.make(fit=True)
m = qr.get_matrix()
n = len(m)
box = int((R - 30) * math.sqrt(2) // (n + 4))            # 2-module white margin inside the round cloth edge
side = box * n
qx0, qy0 = int(CX - side / 2), int(CY - side / 2)
d.rectangle([qx0 - 2 * box, qy0 - 2 * box, qx0 + side + 2 * box, qy0 + side + 2 * box], fill=255)
for r_, row in enumerate(m):
    for c_, on in enumerate(row):
        if on:
            d.rectangle([qx0 + c_ * box, qy0 + r_ * box, qx0 + (c_ + 1) * box - 1, qy0 + (r_ + 1) * box - 1], fill=K)

# french knots scattered on the cloth between the QR and the hoop
for i in range(26):
    a = 2 * math.pi * i / 26 + 0.12
    rr = R - 52
    x, y = CX + math.cos(a) * rr, CY + math.sin(a) * rr
    if abs(x - CX) > side / 2 + 2 * box + 14 or abs(y - CY) > side / 2 + 2 * box + 14:
        knot(x, y, 10)

# ---------- flower sprays either side of the hoop ----------
spray(300, 1560, 210, 1)
spray(W - 300, 1640, 210, -1)
spray(320, 2260, 180, 1)
spray(W - 320, 2260, 180, -1)

# ---------- "scan me" with a stitched arrow ----------
tilted_text('Scan me!', F('Kalam-Bold.ttf', 100), W - 400, 1210, 8)
arrow = [(W - 450 - 130 * t - 40 * math.sin(math.pi * t), 1290 + 200 * t) for t in [i / 30 for i in range(31)]]
run(arrow, dash=22, gap=14, width=9)
ex, ey = arrow[-1]
d.line([(ex, ey), (ex + 6, ey - 52)], fill=K, width=10)
d.line([(ex, ey), (ex + 50, ey - 22)], fill=K, width=10)

# ---------- message and three steps ----------
centre(2745, 'Scan & get your embroidered selfie!', F('Mukta-ExtraBold.ttf', 118))
steps = [('1', 'Scan'), ('2', 'Take a selfie'), ('3', 'Save & share')]
f_num, f_step = F('Mukta-ExtraBold.ttf', 84), F('Mukta-Bold.ttf', 66)
for i, (num, label) in enumerate(steps):
    x = W / 2 + (i - 1) * 640
    run(circle_pts(x, 2990, 70, 80), dash=18, gap=12, width=8)
    centre(2935, num, f_num, x=x)
    centre(3075, label, f_step, x=x)
    if i < 2:
        run([(x + 130, 2990), (x + 510, 2990)], dash=26, gap=16, width=7)
        d.polygon([(x + 530, 2990), (x + 496, 2972), (x + 496, 3008)], fill=K)

# ---------- footer ----------
centre(3190, 'बसंत मेला 2026  ·  NTPC Farakka CSR', F('Mukta-Bold.ttf', 74))
centre(3292, url.replace('https://', ''), F('Mukta-SemiBold.ttf', 50), fill=90)

img.save(out, dpi=(300, 300))
print('saved', out, img.size, '| QR modules', n, '| module size px', box)
