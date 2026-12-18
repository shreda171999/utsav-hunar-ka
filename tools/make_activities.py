"""Printable black-and-white A4 activity sheets for the Utsav Hunar Ka CSR stall.

Usage:  python3 make_activities.py <output folder> <fonts folder> <logo.png> [seed]
Writes one PNG per sheet (A4 portrait, 300 dpi), an answer sheet, and all of them in one PDF.
The kantha theme follows tools/make_qr_bw.py: running-stitch borders, french knots, lazy-daisy flowers.
A different seed gives new mazes, word grid and tangled threads.
"""
import math, os, random, sys
from collections import deque
from PIL import Image, ImageDraw, ImageFont, ImageOps

out_dir, fonts, logo_path = sys.argv[1:4]
SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 2026
os.makedirs(out_dir, exist_ok=True)
W, H = 2480, 3508
K, G = 0, 150
F = lambda name, size: ImageFont.truetype(f'{fonts}/{name}', size)
LOGO = Image.open(logo_path).convert('RGBA')


class Page:
    def __init__(self):
        self.img = Image.new('L', (W, H), 255)
        self.d = ImageDraw.Draw(self.img)

    # ---------- stitch helpers (same look as the QR poster) ----------
    def run(self, points, dash=44, gap=26, width=12, fill=K, closed=False):
        d = self.d
        pts = points + ([points[0]] if closed else [])
        carry, on = 0.0, True
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            seg = math.hypot(x1 - x0, y1 - y0)
            if seg == 0:
                continue
            t = 0.0
            while t < seg - 1e-9:
                step = (dash if on else gap) - carry
                ends_here = t + step >= seg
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

    def line(self, pts, width=12, fill=K):
        """solid polyline with round ends and joints"""
        self.d.line(pts, fill=fill, width=width, joint='curve')
        for p in (pts[0], pts[-1]):
            self.knot(p[0], p[1], width / 2, fill)

    def knot(self, x, y, r=13, fill=K):
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def lazy_daisy(self, cx, cy, r, petals=6, rot=0.0, w=9):
        for k in range(petals):
            a = rot + 2 * math.pi * k / petals
            px, py = cx + math.cos(a) * r * 0.55, cy + math.sin(a) * r * 0.55
            self.d.line(ellipse_pts(px, py, r * 0.46, r * 0.2, a), fill=K, width=w, joint='curve')
            self.knot(cx + math.cos(a) * r * 1.04, cy + math.sin(a) * r * 1.04, r=w * 0.6)
        for i in range(5):
            a = 2 * math.pi * i / 5 + rot
            self.knot(cx + math.cos(a) * r * 0.13, cy + math.sin(a) * r * 0.13, r=w * 0.9)

    def satin_leaf(self, x, y, ang, L, wd, w=6):
        ax, ay, px, py = math.cos(ang), math.sin(ang), -math.sin(ang), math.cos(ang)
        outline = []
        for side in (1, -1):
            seq = range(0, 21) if side == 1 else range(20, -1, -1)
            for i in seq:
                t = i / 20
                hw = wd / 2 * math.sin(math.pi * t) * side
                outline.append((x + ax * L * t + px * hw, y + ay * L * t + py * hw))
        self.d.line(outline, fill=K, width=w, joint='curve')
        for i in range(2, 18, 2):
            t = i / 20
            hw = wd / 2 * math.sin(math.pi * t) * 0.8
            c = (x + ax * L * (t + 0.06), y + ay * L * (t + 0.06))
            for side in (1, -1):
                self.d.line([(x + ax * L * t + px * hw * side, y + ay * L * t + py * hw * side), c], fill=K, width=w - 1)

    def lotus(self, cx, cy, s, w=10):
        """outline lotus, the favourite kantha motif"""
        for ang, L, wd in [(-90, 1.0, 0.42), (-125, 0.85, 0.36), (-55, 0.85, 0.36), (-160, 0.62, 0.3), (-20, 0.62, 0.3)]:
            a = math.radians(ang)
            # petal = two arcs from base to tip
            tipx, tipy = cx + math.cos(a) * L * s, cy + math.sin(a) * L * s
            px, py = -math.sin(a), math.cos(a)
            left, right = [], []
            for i in range(31):
                t = i / 30
                hw = wd * s * math.sin(math.pi * t) * (1 - 0.35 * t)
                bx, by = cx + (tipx - cx) * t, cy + (tipy - cy) * t
                left.append((bx + px * hw, by + py * hw))
                right.append((bx - px * hw, by - py * hw))
            self.d.polygon(left + right[::-1], fill=255)
            self.d.line(left + right[::-1] + [left[0]], fill=K, width=w, joint='curve')
        self.d.chord([cx - s * 0.55, cy - s * 0.25, cx + s * 0.55, cy + s * 0.25], 0, 180, fill=255, outline=K, width=w)
        for i in range(5):
            self.knot(cx - s * 0.32 + i * s * 0.16, cy + s * 0.08, w * 0.6)

    def spray(self, x, y, size, flip=1):
        mx, my = x + flip * size * 0.2, y
        x0, y0 = x, y + size * 1.3
        bx, by = (x0 + mx) / 2 + (my - y0) * 0.15 * flip, (y0 + my) / 2 - (mx - x0) * 0.15 * flip
        s = [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * bx + t * t * mx, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * by + t * t * my)
             for t in [i / 40 for i in range(41)]]
        self.run(s, dash=26, gap=14, width=8)
        self.lazy_daisy(mx, my, size * 0.55, 6, random.random())
        self.satin_leaf(*s[22], math.radians(-150 if flip > 0 else -30), size * 0.55, size * 0.24)
        self.satin_leaf(*s[32], math.radians(-25 if flip > 0 else -155), size * 0.5, size * 0.22)

    # ---------- text ----------
    def centre(self, y, text, font, fill=K, x=W / 2):
        w = self.d.textlength(text, font=font)
        self.d.text((x - w / 2, y), text, font=font, fill=fill)

    def tilted(self, text, font, cx, cy, deg, fill=K):
        bbox = self.d.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0] + 40, bbox[3] - bbox[1] + 60
        layer = Image.new('L', (tw, th), 0)
        ImageDraw.Draw(layer).text((20 - bbox[0], 30 - bbox[1]), text, font=font, fill=255)
        layer = layer.rotate(deg, resample=Image.BICUBIC, expand=True)
        self.img.paste(Image.new('L', layer.size, fill), (int(cx - layer.width / 2), int(cy - layer.height / 2)), layer)

    # ---------- page furniture ----------
    def frame(self, hindi, english, how_hi, how_en, name_line=True):
        self.run(rrect_pts(80, 80, W - 80, H - 80, 70), dash=54, gap=30, width=14, closed=True)
        self.run(rrect_pts(122, 122, W - 122, H - 122, 50), dash=24, gap=22, width=8, closed=True)
        for (x, y) in [(150, 150), (W - 150, 150), (150, H - 150), (W - 150, H - 150)]:
            self.knot(x, y, 16)
        lw = 260
        logo = LOGO.resize((lw, round(LOGO.height * lw / LOGO.width)), Image.LANCZOS)
        self.img.paste(ImageOps.grayscale(logo.convert('RGB')), (200, 190), logo.split()[3])
        if name_line:
            self.d.text((W - 760, 215), 'Name / नाम', font=F('Mukta-SemiBold.ttf', 48), fill=K)
            self.run([(W - 760, 340), (W - 220, 340)], dash=20, gap=14, width=6)
        self.centre(400, hindi, F('TiroDevanagariHindi-Regular.ttf', 170))
        self.centre(640, english.upper(), F('Mukta-ExtraBold.ttf', 96))
        self.tilted(how_hi, F('Kalam-Bold.ttf', 74), W / 2, 830, 1.0)
        self.centre(895, how_en, F('Mukta-SemiBold.ttf', 60), fill=60)
        self.centre(H - 280, 'उत्सव हुनर का  ·  बसंत मेला 2026  ·  NTPC Farakka CSR', F('Mukta-Bold.ttf', 60))

    def save(self, name):
        path = os.path.join(out_dir, name)
        self.img.save(path, dpi=(300, 300))
        return path


def rrect_pts(x0, y0, x1, y1, r, n=12):
    pts = []
    for cx, cy, a in [(x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)]:
        pts += [(cx + r * math.cos(a + math.pi / 2 * i / n), cy + r * math.sin(a + math.pi / 2 * i / n)) for i in range(n + 1)]
    return pts

def circle_pts(cx, cy, r, n=360, a0=0, a1=2 * math.pi):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]

def ellipse_pts(cx, cy, a, b, rot, n=60):
    c, s = math.cos(rot), math.sin(rot)
    return [(cx + a * math.cos(t) * c - b * math.sin(t) * s, cy + a * math.cos(t) * s + b * math.sin(t) * c)
            for t in [2 * math.pi * i / n for i in range(n + 1)]]

def smooth(pts, n=16):
    """Catmull-Rom curve through pts"""
    P = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    out.append(pts[-1])
    return out

def bfs(adj, start, goal):
    prev = {start: None}
    q = deque([start])
    while q:
        u = q.popleft()
        if u == goal:
            break
        for v in adj[u]:
            if v not in prev:
                prev[v] = u
                q.append(v)
    path, u = [], goal
    while u is not None:
        path.append(u)
        u = prev[u]
    return path[::-1]

def carve(cells, nbrs, start):
    """recursive-backtracker maze; returns adjacency of open passages"""
    adj = {c: set() for c in cells}
    seen, stack = {start}, [start]
    while stack:
        u = stack[-1]
        opts = [v for v in nbrs(u) if v not in seen]
        if not opts:
            stack.pop()
            continue
        v = random.choice(opts)
        adj[u].add(v); adj[v].add(u)
        seen.add(v); stack.append(v)
    return adj


# =====================================================================
# 1. Circular maze in an embroidery hoop: thread the needle to the lotus
# =====================================================================
def hoop(p, CX, CY, R):
    d = p.d
    d.ellipse([CX - R - 64, CY - R - 64, CX + R + 64, CY + R + 64], outline=K, width=16)
    d.ellipse([CX - R - 30, CY - R - 30, CX + R + 30, CY + R + 30], outline=K, width=8)
    for i in range(70):
        a = random.random() * 360
        rr = R + 38 + random.random() * 18
        d.arc([CX - rr, CY - rr, CX + rr, CY + rr], a, a + 6 + random.random() * 18, fill=G, width=3)
    cy = CY - R - 64
    d.rounded_rectangle([CX - 80, cy - 60, CX + 80, cy + 6], radius=12, fill=255, outline=K, width=10)
    d.rectangle([CX - 26, cy - 140, CX + 26, cy - 60], fill=255, outline=K, width=10)
    for y in range(int(cy - 128), int(cy - 66), 16):
        d.line([(CX - 26, y), (CX + 26, y + 8)], fill=K, width=5)
    d.rounded_rectangle([CX - 140, cy - 38, CX - 80, cy - 10], radius=8, fill=255, outline=K, width=8)
    d.rounded_rectangle([CX + 80, cy - 38, CX + 140, cy - 10], radius=8, fill=255, outline=K, width=8)

def needle(p, x, y, ang, L=300, w=10):
    """sewing needle pointing along ang (radians) with its tip at (x, y), thread trailing from the eye"""
    ax, ay, px, py = math.cos(ang), math.sin(ang), -math.sin(ang), math.cos(ang)
    ex, ey = x - ax * L, y - ay * L
    body = [(x, y)]
    for i in range(1, 21):
        t = i / 20
        hw = 15 * min(1, t * 3.5)
        body.append((x - ax * L * t + px * hw, y - ay * L * t + py * hw))
    for i in range(20, 0, -1):
        t = i / 20
        hw = 15 * min(1, t * 3.5)
        body.append((x - ax * L * t - px * hw, y - ay * L * t - py * hw))
    body.append((x, y))
    p.d.polygon(body, fill=255)
    p.d.line(body, fill=K, width=w, joint='curve')
    p.d.polygon(ellipse_pts(ex + ax * 40, ey + ay * 40, 26, 6, ang), fill=K)
    return ex + ax * 40, ey + ay * 40

def circle_maze(rings=9):
    counts = [1, 8, 8, 16, 16, 16, 32, 32, 32, 32][:rings]   # double the cells as the rings grow wider
    cells = [(i, j) for i in range(rings) for j in range(counts[i])]

    def nbrs(c):
        i, j = c
        out = []
        if i == 0:
            return [(1, k) for k in range(counts[1])]
        out += [(i, (j + 1) % counts[i]), (i, (j - 1) % counts[i])]
        out.append(parent(c))
        if i + 1 < rings:
            f = counts[i + 1] // counts[i]
            out += [(i + 1, j * f + k) for k in range(f)]
        return out

    def parent(c):
        i, j = c
        if i == 1:
            return (0, 0)
        return (i - 1, j // (counts[i] // counts[i - 1]))

    entry = (rings - 1, 0)
    adj = carve(cells, nbrs, entry)
    return counts, adj, parent, entry

def draw_circle_maze(p, CX, CY, R, counts, adj, parent, entry, solution=None, wall=12, entry_angle=-math.pi / 4):
    rings = len(counts)
    rc = R * 0.2                               # centre radius
    w = (R - rc) / (rings - 1)
    rad = lambda i: rc + (i - 1) * w           # inner radius of ring i (i >= 1)
    off = entry_angle - math.pi / counts[-1]   # entry gap centred on entry_angle (top right, clear of the hoop clasp)

    def ang(i, j):
        return off + 2 * math.pi * j / counts[i]
    for i in range(1, rings):
        n = counts[i]
        for j in range(n):
            a0, a1 = ang(i, j), ang(i, j + 1)
            if parent((i, j)) not in adj[(i, j)]:
                p.line(circle_pts(CX, CY, rad(i), 24, a0, a1), width=wall)
            if (i, (j - 1) % n) not in adj[(i, j)]:
                p.line([(CX + math.cos(a0) * rad(i), CY + math.sin(a0) * rad(i)),
                        (CX + math.cos(a0) * rad(i + 1), CY + math.sin(a0) * rad(i + 1))], width=wall)
    # outer wall, open at the entry cell
    ei, ej = entry
    p.line(circle_pts(CX, CY, rad(rings), 300, ang(ei, ej + 1), ang(ei, ej) + 2 * math.pi), width=wall)
    p.lotus(CX, CY + rc * 0.3, rc * 0.75, w=max(5, wall - 4))
    if solution:
        path = bfs(adj, entry, (0, 0))
        mid = lambda c: (CX, CY) if c[0] == 0 else (CX + math.cos((ang(*c) + ang(c[0], c[1] + 1)) / 2) * (rad(c[0]) + w / 2),
                                                   CY + math.sin((ang(*c) + ang(c[0], c[1] + 1)) / 2) * (rad(c[0]) + w / 2))
        pts = [(CX + math.cos(entry_angle) * (rad(rings) + w * 0.6), CY + math.sin(entry_angle) * (rad(rings) + w * 0.6))]
        for a, b in zip(path, path[1:]):
            pts.append(mid(a))
            if a[0] == b[0]:  # walk round the ring
                r_ = rad(a[0]) + w / 2
                a0 = (ang(*a) + ang(a[0], a[1] + 1)) / 2
                a1 = (ang(*b) + ang(b[0], b[1] + 1)) / 2
                da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
                pts += [(CX + math.cos(a0 + da * t / 8) * r_, CY + math.sin(a0 + da * t / 8) * r_) for t in range(1, 8)]
        pts.append((CX, CY - rc * 0.5))
        p.run(pts, dash=solution, gap=solution * 0.6, width=max(5, wall - 2), fill=110)
    return rad(rings), ang(ei, ej) + math.pi / counts[ei]

def sheet_hoop_maze(M):
    p = Page()
    p.frame('सुई-धागे की राह', 'Thread the Needle', 'सुई को धागे के साथ बीच वाले कमल तक पहुँचाओ!',
            'Guide the needle through the hoop to the lotus in the middle.')
    CX, CY, R = W / 2, 2170, 790
    hoop(p, CX, CY, R + 40)
    rout, a = draw_circle_maze(p, CX, CY, R, *M)
    tx, ty = CX + math.cos(a) * (rout + 120), CY + math.sin(a) * (rout + 120)
    ex, ey = needle(p, tx, ty, a + math.pi, L=300)
    p.run(smooth([(ex, ey), (ex + 60, ey - 90), (ex + 10, ey - 170), (ex + 110, ey - 230)]), dash=22, gap=14, width=7)
    p.tilted('Start!', F('Kalam-Bold.ttf', 86), ex - 220, ey - 120, 6)
    p.spray(330, 1180, 170, 1)
    p.spray(330, 2700, 170, 1)
    p.spray(W - 330, 2700, 170, -1)
    return p


# =====================================================================
# 2. Rectangular maze: carry the jute to the Basant Mela stall
# =====================================================================
def jute_plant(p, x, y, h):
    for k, dx in enumerate((-40, 0, 40)):
        top = y - h * (0.85 + 0.15 * (k == 1))
        p.line([(x + dx, y), (x + dx * 1.3, top)], width=9)
        for t in (0.35, 0.6, 0.85):
            sy = y - (y - top) * t
            sx = x + dx + dx * 0.3 * t
            side = 1 if (k + int(t * 10)) % 2 else -1
            p.satin_leaf(sx, sy, math.radians(-90 + side * 55), h * 0.28, h * 0.11, w=5)
    p.run([(x - 110, y + 8), (x + 110, y + 8)], dash=22, gap=12, width=8)

def stall(p, x, y, w, h):
    """little mela stall: striped scalloped awning, bunting, counter with a jute bag"""
    d = p.d
    top = y - h
    d.rectangle([x - w / 2, top + h * 0.3, x + w / 2, y], fill=255, outline=K, width=10)
    d.polygon([(x - w / 2 - 30, top + h * 0.3), (x - w / 2 + 20, top), (x + w / 2 - 20, top), (x + w / 2 + 30, top + h * 0.3)], fill=255, outline=K)
    d.line([(x - w / 2 - 30, top + h * 0.3), (x - w / 2 + 20, top), (x + w / 2 - 20, top), (x + w / 2 + 30, top + h * 0.3)], fill=K, width=10, joint='curve')
    n = 6
    for i in range(n):
        x0 = x - w / 2 - 30 + (w + 60) * i / n
        x1 = x - w / 2 - 30 + (w + 60) * (i + 1) / n
        d.chord([x0, top + h * 0.3 - 30, x1, top + h * 0.3 + 30], 0, 180, fill=K if i % 2 == 0 else 255, outline=K, width=8)
        if i % 2 == 0:
            tx0 = x - w / 2 + 20 + (w - 40) * i / n
            tx1 = x - w / 2 + 20 + (w - 40) * (i + 1) / n
            d.polygon([(tx0, top), (tx1, top), (x1, top + h * 0.3), (x0, top + h * 0.3)], fill=K)
    d.rectangle([x - w / 2, y - h * 0.28, x + w / 2, y], fill=255, outline=K, width=10)
    # jute bag on the counter
    bx, by = x + w * 0.3, y - h * 0.28
    d.polygon([(bx - 60, by), (bx + 60, by), (bx + 50, by - 110), (bx - 50, by - 110)], fill=255, outline=K)
    d.line([(bx - 60, by), (bx + 60, by), (bx + 50, by - 110), (bx - 50, by - 110), (bx - 60, by)], fill=K, width=8)
    d.arc([bx - 35, by - 170, bx + 35, by - 60], 180, 360, fill=K, width=8)
    for yy in range(int(by - 95), int(by - 5), 22):
        d.line([(bx - 45, yy), (bx + 45, yy)], fill=G, width=4)
    p.lotus(x - w * 0.2, y - h * 0.12, 60, w=6)
    p.centre(y - h * 0.6, 'मेला', F('Mukta-ExtraBold.ttf', 70), x=x - w * 0.18)

def rect_maze(cols=15, rows=12):
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    nb = lambda u: [(u[0] + dr, u[1] + dc) for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if 0 <= u[0] + dr < rows and 0 <= u[1] + dc < cols]
    return rows, cols, carve(cells, nb, (0, 0))

def draw_rect_maze(p, x0, y0, s, rows, cols, adj, solution=None, wall=12):
    for r in range(rows):
        for c in range(cols):
            x, y = x0 + c * s, y0 + r * s
            if r == 0 and c != 0:
                p.line([(x, y), (x + s, y)], width=wall)
            if c == 0:
                p.line([(x, y), (x, y + s)], width=wall)
            if (r, c + 1) not in adj[(r, c)]:
                p.line([(x + s, y), (x + s, y + s)], width=wall)
            if (r + 1, c) not in adj[(r, c)] and not (r == rows - 1 and c == cols - 1):
                p.line([(x, y + s), (x + s, y + s)], width=wall)
    if solution:
        path = bfs(adj, (0, 0), (rows - 1, cols - 1))
        pts = [(x0 + s / 2, y0 - s * 0.6)] + [(x0 + c * s + s / 2, y0 + r * s + s / 2) for r, c in path] + [(x0 + cols * s - s / 2, y0 + rows * s + s * 0.6)]
        p.run(pts, dash=solution, gap=solution * 0.6, width=max(5, wall - 2), fill=110)

def sheet_jute_maze(M):
    p = Page()
    p.frame('जूट से झोला', 'Jute to the Mela', 'जूट को खेत से बसंत मेला के स्टॉल तक पहुँचाओ!',
            'Help the jute travel from the field to the Basant Mela stall.')
    rows, cols, adj = M
    s = 112
    x0 = (W - cols * s) / 2
    y0 = 1230
    draw_rect_maze(p, x0, y0, s, rows, cols, adj)
    jute_plant(p, x0 - 130, y0 - 40, 210)
    p.tilted('Start', F('Kalam-Bold.ttf', 74), x0 + 230, y0 - 120, 5)
    p.run([(x0 + s / 2, y0 - 150), (x0 + s / 2, y0 - 40)], dash=20, gap=12, width=8)
    p.d.polygon([(x0 + s / 2, y0 - 15), (x0 + s / 2 - 20, y0 - 50), (x0 + s / 2 + 20, y0 - 50)], fill=K)
    ex = x0 + cols * s - s / 2
    p.run([(ex, y0 + rows * s + 20), (ex, y0 + rows * s + 90)], dash=20, gap=12, width=8)
    stall(p, ex - 120, y0 + rows * s + 500, 400, 360)
    p.tilted('बसंत मेला!', F('Kalam-Bold.ttf', 80), ex - 620, y0 + rows * s + 260, 4)
    p.spray(x0 + 200, y0 + rows * s + 120, 150, 1)
    return p


# =====================================================================
# 3. Word hunt
# =====================================================================
WORDS = ['KANTHA', 'JUTE', 'NEEDLE', 'THREAD', 'STITCH', 'HOOP', 'BASANT', 'MELA', 'HUNAR', 'UTSAV',
         'ARTISAN', 'FLOWER', 'SKILL', 'FARAKKA', 'MOTIF', 'LOTUS']

def word_grid(n=14):
    dirs = [(0, 1), (1, 0), (1, 1), (-1, 1)]   # right, down, diagonal down, diagonal up: easy for children
    for _ in range(2000):
        g = [[None] * n for _ in range(n)]
        placed = {}
        ok = True
        for w in sorted(WORDS, key=len, reverse=True):
            for _ in range(400):
                dr, dc = random.choice(dirs)
                r, c = random.randrange(n), random.randrange(n)
                cells = [(r + dr * i, c + dc * i) for i in range(len(w))]
                if all(0 <= a < n and 0 <= b < n and g[a][b] in (None, w[i]) for i, (a, b) in enumerate(cells)):
                    for i, (a, b) in enumerate(cells):
                        g[a][b] = w[i]
                    placed[w] = cells
                    break
            else:
                ok = False
                break
        if ok:
            for a in range(n):
                for b in range(n):
                    if g[a][b] is None:
                        g[a][b] = random.choice('ABCDEFGHIJKLMNOPRSTUVWY')
            return g, placed
    raise SystemExit('could not place all words')

def draw_word_grid(p, x0, y0, s, g, placed, solution=False, size=None):
    n = len(g)
    font = F('Mukta-Bold.ttf', size or int(s * 0.62))
    p.d.rounded_rectangle([x0 - s * 0.3, y0 - s * 0.3, x0 + n * s + s * 0.3, y0 + n * s + s * 0.3], radius=s * 0.4, outline=K, width=max(4, int(s / 14)))
    for r in range(n):
        for c in range(n):
            cx, cy = x0 + c * s + s / 2, y0 + r * s + s / 2
            bb = p.d.textbbox((0, 0), g[r][c], font=font, anchor='mm')
            p.d.text((cx, cy), g[r][c], font=font, fill=K, anchor='mm')
    if solution:
        for w, cells in placed.items():
            (r0, c0), (r1, c1) = cells[0], cells[-1]
            a = (x0 + c0 * s + s / 2, y0 + r0 * s + s / 2)
            b = (x0 + c1 * s + s / 2, y0 + r1 * s + s / 2)
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            hw = s * 0.4
            th = math.atan2(uy, ux)
            pts = [(b[0] + hw * math.cos(th - math.pi / 2 + math.pi * k / 16), b[1] + hw * math.sin(th - math.pi / 2 + math.pi * k / 16)) for k in range(17)]
            pts += [(a[0] + hw * math.cos(th + math.pi / 2 + math.pi * k / 16), a[1] + hw * math.sin(th + math.pi / 2 + math.pi * k / 16)) for k in range(17)]
            p.d.line(pts + [pts[0]], fill=90, width=max(3, int(s / 16)), joint='curve')

def sheet_word_hunt(G_):
    p = Page()
    p.frame('शब्द खोजो', 'Word Hunt', 'हुनर के ये शब्द खोजो और घेरा बनाओ!',
            'Find the craft words. They go across, down or slanting.')
    g, placed = G_
    n = len(g)
    s = 112
    x0, y0 = (W - n * s) / 2, 1080
    draw_word_grid(p, x0, y0, s, g, placed)
    ytop = y0 + n * s + 100
    font = F('Mukta-Bold.ttf', 58)
    words = WORDS
    per = 4
    colw = (W - 440) / per
    for i, w in enumerate(words):
        cx = 250 + (i % per) * colw
        cy = ytop + (i // per) * 92
        p.run(rrect_pts(cx, cy + 14, cx + 52, cy + 66, 10, 4), dash=12, gap=8, width=5, closed=True)
        p.d.text((cx + 80, cy), w, font=font, fill=K)
    return p


# =====================================================================
# 4. Mini crossword
# =====================================================================
CLUES = {
    'KANTHA': ('Bengal\'s running-stitch embroidery, often on old saris', 'पुरानी साड़ियों पर बंगाल की कढ़ाई'),
    'JUTE': ('The "golden fibre" used for bags and mats', 'सुनहरा रेशा: इससे झोले बनते हैं'),
    'NEEDLE': ('It has an eye but cannot see', 'इसकी आँख है, पर देख नहीं सकती'),
    'THREAD': ('Pass it through the needle\'s eye', 'सुई में इसे पिरोते हैं'),
    'HOOP': ('Wooden ring that holds the cloth tight', 'कपड़ा कसकर पकड़ने वाला गोल फ्रेम'),
    'MELA': ('A fair, like Basant ___', 'बसंत ___'),
    'LOTUS': ('Favourite flower motif, India\'s national flower', 'राष्ट्रीय फूल, कढ़ाई का प्रिय डिज़ाइन'),
    'STITCH': ('One pass of needle and thread through cloth', 'सुई-धागे का एक टाँका'),
    'SPRING': ('Basant is this season', 'बसंत ऋतु, अंग्रेज़ी में'),
}

def make_crossword():
    best = None
    for attempt in range(400):
        words = list(CLUES)
        random.shuffle(words)
        words.sort(key=len, reverse=True) if attempt % 2 == 0 else None
        grid = {}
        place = {}

        def fits(w, r, c, dr, dc):
            cross = 0
            for i, ch in enumerate(w):
                rr, cc = r + dr * i, c + dc * i
                cur = grid.get((rr, cc))
                if cur is not None:
                    if cur != ch:
                        return -1
                    cross += 1
                else:
                    # no side neighbours for new letters
                    if grid.get((rr + dc, cc + dr)) or grid.get((rr - dc, cc - dr)):
                        return -1
            if grid.get((r - dr, c - dc)) or grid.get((r + dr * len(w), c + dc * len(w))):
                return -1
            return cross

        w0 = words[0]
        for i, ch in enumerate(w0):
            grid[(0, i)] = ch
        place[w0] = (0, 0, 0, 1)
        left = words[1:]
        progress = True
        while left and progress:
            progress = False
            for w in list(left):
                opts = []
                for (r, c), ch in list(grid.items()):
                    for i, wc in enumerate(w):
                        if wc != ch:
                            continue
                        for dr, dc in ((0, 1), (1, 0)):
                            r0, c0 = r - dr * i, c - dc * i
                            x = fits(w, r0, c0, dr, dc)
                            if x > 0:
                                opts.append((x, r0, c0, dr, dc))
                if opts:
                    x, r0, c0, dr, dc = random.choice(opts)
                    for i, ch in enumerate(w):
                        grid[(r0 + dr * i, c0 + dc * i)] = ch
                    place[w] = (r0, c0, dr, dc)
                    left.remove(w)
                    progress = True
        rs = [k[0] for k in grid]; cs = [k[1] for k in grid]
        h, wd = max(rs) - min(rs) + 1, max(cs) - min(cs) + 1
        score = len(place) * 1000 - h * wd
        if h <= 10 and wd <= 11 and (best is None or score > best[0]):
            best = (score, {(r - min(rs), c - min(cs)): ch for (r, c), ch in grid.items()},
                    {w: (r - min(rs), c - min(cs), dr, dc) for w, (r, c, dr, dc) in place.items()}, h, wd)
    _, grid, place, h, wd = best
    starts = sorted({(r, c) for (r, c, dr, dc) in place.values()})
    num = {rc: i + 1 for i, rc in enumerate(starts)}
    return grid, place, num, h, wd

def draw_crossword(p, x0, y0, s, cw, solution=False):
    grid, place, num, h, wd = cw
    nf = F('Mukta-Bold.ttf', int(s * 0.27))
    lf = F('Mukta-Bold.ttf', int(s * 0.6))
    for (r, c), ch in grid.items():
        x, y = x0 + c * s, y0 + r * s
        p.d.rectangle([x, y, x + s, y + s], fill=255, outline=K, width=max(3, int(s / 20)))
        if (r, c) in num:
            p.d.text((x + s * 0.08, y + s * 0.02), str(num[(r, c)]), font=nf, fill=K)
        if solution:
            p.d.text((x + s / 2, y + s * 0.58), ch, font=lf, fill=60, anchor='mm')

def sheet_crossword(cw):
    p = Page()
    p.frame('हुनर पहेली', 'Craft Crossword', 'संकेत पढ़ो और खाने भरो!', 'Read the clues and fill in the boxes.')
    grid, place, num, h, wd = cw
    s = min(140, int(1700 / max(wd, 1)), int(1120 / max(h, 1)))
    x0, y0 = (W - wd * s) / 2, 1030
    draw_crossword(p, x0, y0, s, cw)
    y = y0 + h * s + 70
    fe, fh, fhd = F('Mukta-SemiBold.ttf', 46), F('Mukta-Regular.ttf', 42), F('Mukta-ExtraBold.ttf', 60)
    across = sorted(((num[(r, c)], w) for w, (r, c, dr, dc) in place.items() if dc), key=lambda t: t[0])
    down = sorted(((num[(r, c)], w) for w, (r, c, dr, dc) in place.items() if dr), key=lambda t: t[0])
    colx = [230, W / 2 + 40]
    for col, (title, items) in enumerate([('Across · बाएँ से दाएँ', across), ('Down · ऊपर से नीचे', down)]):
        yy = y
        p.d.text((colx[col], yy), title, font=fhd, fill=K)
        yy += 85
        for n_, w in items:
            en, hi = CLUES[w]
            text = f'{n_}.  {en}  ({len(w)})'
            for line in wrap(p, text, fe, W / 2 - 300):
                p.d.text((colx[col], yy), line, font=fe, fill=K); yy += 54
            p.d.text((colx[col] + 50, yy), hi, font=fh, fill=70); yy += 72
    return p

def wrap(p, text, font, width):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if p.d.textlength(t, font=font) <= width:
            cur = t
        else:
            lines.append(cur); cur = w
    lines.append(cur)
    return lines


# =====================================================================
# 5. Tangled threads: which spool made which craft?
# =====================================================================
def spool(p, x, y, label):
    d = p.d
    d.rounded_rectangle([x - 90, y - 150, x + 90, y - 120], radius=10, fill=255, outline=K, width=9)
    d.rounded_rectangle([x - 90, y + 120, x + 90, y + 150], radius=10, fill=255, outline=K, width=9)
    d.rectangle([x - 70, y - 120, x + 70, y + 120], fill=255, outline=K, width=9)
    for yy in range(int(y - 108), int(y + 112), 20):
        d.line([(x - 70, yy), (x + 70, yy + 8)], fill=G, width=5)
    p.centre(y - 280, label, F('Mukta-ExtraBold.ttf', 90), x=x)

def craft_icon(p, kind, x, y):
    d = p.d
    if kind == 'bag':
        d.polygon([(x - 120, y + 120), (x + 120, y + 120), (x + 95, y - 90), (x - 95, y - 90)], fill=255)
        d.line([(x - 120, y + 120), (x + 120, y + 120), (x + 95, y - 90), (x - 95, y - 90), (x - 120, y + 120)], fill=K, width=10)
        d.arc([x - 60, y - 200, x + 60, y - 30], 180, 360, fill=K, width=12)
        for yy in range(int(y - 70), int(y + 110), 26):
            d.line([(x - 100, yy), (x + 100, yy)], fill=G, width=5)
        return 'Jute bag', 'जूट का झोला'
    if kind == 'hoop':
        d.ellipse([x - 130, y - 130, x + 130, y + 130], outline=K, width=14)
        d.ellipse([x - 110, y - 110, x + 110, y + 110], outline=K, width=6)
        d.rectangle([x - 22, y - 175, x + 22, y - 128], fill=255, outline=K, width=8)
        p.lazy_daisy(x, y, 70, 6, 0.3, w=7)
        return 'Embroidery hoop', 'कढ़ाई का फ्रेम'
    if kind == 'saree':
        for i in range(3):
            yy = y + 80 - i * 70
            d.rounded_rectangle([x - 140 + i * 10, yy - 60, x + 140 - i * 10, yy + 10], radius=14, fill=255, outline=K, width=9)
            p.run([(x - 120 + i * 10, yy - 25), (x + 120 - i * 10, yy - 25)], dash=14, gap=10, width=5)
        p.lazy_daisy(x, y - 150, 34, 6, 0, w=6)
        return 'Kantha saree', 'काँथा साड़ी'
    if kind == 'cushion':
        pts = [(x - 130, y - 110), (x, y - 95), (x + 130, y - 110), (x + 115, y), (x + 130, y + 110), (x, y + 95), (x - 130, y + 110), (x - 115, y)]
        d.polygon(pts, fill=255)
        d.line(pts + [pts[0]], fill=K, width=10, joint='curve')
        p.run(rrect_pts(x - 85, y - 65, x + 85, y + 65, 20), dash=16, gap=10, width=5, closed=True)
        p.lotus(x, y + 25, 55, w=5)
        return 'Kantha cushion', 'काँथा कुशन'

def tangle(n=4):
    perm = list(range(n))
    while any(i == perm[i] for i in range(n)):
        random.shuffle(perm)
    return perm

def draw_tangle(p, x_tops, y_top, x_bots, y_bot, perm, labels=False):
    rnd = random.Random(SEED * 7 + 1)
    for _ in range(3000):
        paths = []
        for i, j in enumerate(perm):
            a, b = (x_tops[i], y_top), (x_bots[j], y_bot)
            way = [a, (a[0], a[1] + 140)]
            for k in range(1, 4):
                t = k / 4
                way.append((rnd.uniform(380, W - 380), a[1] + 140 + (b[1] - a[1] - 330) * t + rnd.uniform(-110, 110)))
            way += [(b[0], b[1] - 190), b]
            paths.append(smooth(way, 24))
        if all(close_run(paths[u], paths[v]) < 6 for u in range(len(paths)) for v in range(u + 1, len(paths))):
            return paths
    raise SystemExit('could not untangle the threads')

def close_run(P, Q, gap=70):
    """longest stretch of P that keeps within gap px of Q: crossings are short, parallel runs are long"""
    best = cur = 0
    for x, y in P[::3]:
        if min((x - u) ** 2 + (y - v) ** 2 for u, v in Q[::2]) < gap * gap:
            cur += 1; best = max(best, cur)
        else:
            cur = 0
    return best

def sheet_threads(perm, kinds):
    p = Page()
    p.frame('उलझे धागे', 'Tangled Threads', 'हर धागे को उँगली से चलाओ: किस रील से कौन-सी चीज़ बनी?',
            'Follow each thread: which spool made which craft?')
    xs = [W * (k + 0.5) / 4 * 0.84 + W * 0.08 for k in range(4)]
    y_top, y_bot = 1420, 2500
    for i, lab in enumerate('ABCD'):
        spool(p, xs[i], 1300, lab)
    paths = draw_tangle(p, xs, y_top, xs, y_bot, perm)
    for path in paths:          # white halo so crossings read clearly
        p.d.line(path, fill=255, width=34, joint='curve')
        p.line(path, width=12)
    for j, kind in enumerate(kinds):
        p.run([(xs[j], y_bot), (xs[j], y_bot + 120)], dash=18, gap=12, width=8)
        en, hi = craft_icon(p, kind, xs[j], y_bot + 330)
        p.centre(y_bot + 500, en, F('Mukta-Bold.ttf', 54), x=xs[j])
        p.centre(y_bot + 565, hi, F('Mukta-SemiBold.ttf', 48), x=xs[j])
    return p


# =====================================================================
# 6. Mirror the motif: complete the kantha lotus on the dot grid
# =====================================================================
# half of a symmetric motif on a 0..14 dot grid; mirror axis at x = 7
MOTIF = [
    [(7, 2), (6, 3), (5, 5), (5, 7), (6, 9), (7, 10)],                   # centre petal
    [(6, 9), (4, 9), (2, 7), (2, 4), (5, 7)],                             # side petal
    [(7, 11), (4, 11), (2, 10), (0, 8), (3, 9), (4, 9)],                  # outer petal
    [(7, 10), (7, 13)],                                                   # stem
    [(7, 13), (5, 12), (3, 12), (1, 13), (4, 13), (7, 13)],               # leaf
    [(0, 14), (7, 14)],                                                   # ground line
    [(1, 2), (2, 1), (3, 2), (2, 3), (1, 2)],                             # small diamond in the corner
]
KNOTS = [(7, 6), (2, 2), (3, 7)]

def draw_motif(p, x0, y0, s, full=False, dots=True):
    n = 14
    if dots:
        for r in range(n + 1):
            for c in range(n + 1):
                p.knot(x0 + c * s, y0 + r * s, 6, fill=120)
    p.run([(x0 + 7 * s, y0 - s * 0.6), (x0 + 7 * s, y0 + n * s + s * 0.6)], dash=24, gap=16, width=5, fill=120)
    sides = [1, -1] if full else [1]
    for sd in sides:
        for poly in MOTIF:
            pts = [(x0 + (7 + (x - 7) * sd) * s, y0 + y * s) for x, y in poly]
            p.run(pts, dash=s * 0.42, gap=s * 0.2, width=max(6, int(s / 11)))
        for x, y in KNOTS:
            p.knot(x0 + (7 + (x - 7) * sd) * s, y0 + y * s, max(9, s * 0.14))

def sheet_mirror():
    p = Page()
    p.frame('आधा कमल', 'Finish the Kantha', 'बिंदुओं को जोड़कर कमल का दूसरा आधा भाग बनाओ!',
            'Join the dots to stitch the other half of the lotus. Then colour it in!')
    s = 138
    n = 14
    x0, y0 = (W - n * s) / 2, 1130
    draw_motif(p, x0, y0, s)
    p.tilted('आईने की तरह बनाओ', F('Kalam-Bold.ttf', 56), x0 + 7 * s + 330, y0 - 85, 3)
    return p


# =====================================================================
# Answer sheet
# =====================================================================
def sheet_answers(CM, RM, WG, CW, perm, kinds):
    p = Page()
    p.frame('उत्तर', 'Answers', 'स्टॉल टीम के लिए: यह पन्ना काउंटर पर रखें', 'For the stall team: keep this one at the counter.', name_line=False)
    title = F('Mukta-ExtraBold.ttf', 54)
    # hoop maze
    p.d.text((230, 990), '1. Thread the Needle', font=title, fill=K)
    draw_circle_maze(p, 660, 1560, 430, *CM, solution=16, wall=6)
    # jute maze
    p.d.text((W / 2 + 40, 990), '2. Jute to the Mela', font=title, fill=K)
    rows, cols, adj = RM
    s = 60
    draw_rect_maze(p, W / 2 + 90, 1150, s, rows, cols, adj, solution=14, wall=6)
    # word hunt
    p.d.text((230, 2060), '3. Word Hunt', font=title, fill=K)
    g, placed = WG
    draw_word_grid(p, 270, 2170, 56, g, placed, solution=True, size=34)
    # crossword
    p.d.text((W / 2 + 40, 2060), '4. Crossword', font=title, fill=K)
    grid, place, num, h, wd = CW
    cs = int(min(940 / wd, 780 / h))
    draw_crossword(p, W / 2 + 80, 2170, cs, CW, solution=True)
    # threads
    names = {'bag': 'Jute bag', 'hoop': 'Embroidery hoop', 'saree': 'Kantha saree', 'cushion': 'Kantha cushion'}
    p.d.text((230, 3010), '5. Tangled Threads', font=title, fill=K)
    txt = '     '.join(f'{lab}: {names[kinds[perm[i]]]}' for i, lab in enumerate('ABCD'))
    p.d.text((230, 3090), txt, font=F('Mukta-SemiBold.ttf', 46), fill=K)
    p.d.text((W / 2 + 40, 3010), '6. Finish the Kantha: any neat mirror copy is right!', font=F('Mukta-Bold.ttf', 40), fill=K)
    return p


if __name__ == '__main__':
    random.seed(SEED)
    CM = circle_maze()
    RM = rect_maze()
    WG = word_grid()
    CW = make_crossword()
    perm = tangle()
    kinds = ['bag', 'saree', 'hoop', 'cushion']
    sheets = [
        ('1-thread-the-needle-maze.png', sheet_hoop_maze(CM)),
        ('2-jute-to-the-mela-maze.png', sheet_jute_maze(RM)),
        ('3-word-hunt.png', sheet_word_hunt(WG)),
        ('4-craft-crossword.png', sheet_crossword(CW)),
        ('5-tangled-threads.png', sheet_threads(perm, kinds)),
        ('6-finish-the-kantha.png', sheet_mirror()),
        ('answers.png', sheet_answers(CM, RM, WG, CW, perm, kinds)),
    ]
    imgs = []
    for name, pg in sheets:
        print('saved', pg.save(name))
        imgs.append(pg.img.convert('RGB'))
    pdf = os.path.join(out_dir, 'Utsav Hunar Ka activity sheets.pdf')
    imgs[0].save(pdf, save_all=True, append_images=imgs[1:], resolution=300)
    print('saved', pdf)
