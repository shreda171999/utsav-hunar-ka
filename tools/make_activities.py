"""Printable black-and-white A4 activity sheets for the Utsav Hunar Ka CSR stall.

Usage:  python3 make_activities.py <output folder> <fonts folder> <logo.png> [seed]
Writes one PNG per sheet (A4 portrait, 300 dpi), an answer sheet, and all of them in one PDF.
The kantha theme follows tools/make_qr_bw.py: running-stitch borders, french knots, lazy-daisy flowers.
A different seed gives new mazes, word grids, threads and sudokus.
Set 1 is the kantha and jute crafts; set 2 is NTPC Farakka's other CSR work (health and eye camps,
Swachhata, the Girl Empowerment Mission, saving power, village roads) plus a picture sudoku.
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

def word_grid(n=14, words=None):
    words = words or WORDS
    dirs = [(0, 1), (1, 0), (1, 1), (-1, 1)]   # right, down, diagonal down, diagonal up: easy for children
    for _ in range(2000):
        g = [[None] * n for _ in range(n)]
        placed = {}
        ok = True
        for w in sorted(words, key=len, reverse=True):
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
    word_list(p, WORDS, y0 + n * s + 100)
    return p

def word_list(p, words, ytop, per=4, step=92):
    """tick-box list of the words to find"""
    font = F('Mukta-Bold.ttf', 58)
    colw = (W - 440) / per
    for i, w in enumerate(words):
        cx = 250 + (i % per) * colw
        cy = ytop + (i // per) * step
        p.run(rrect_pts(cx, cy + 14, cx + 52, cy + 66, 10, 4), dash=12, gap=8, width=5, closed=True)
        p.d.text((cx + 80, cy), w, font=font, fill=K)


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


# =====================================================================
# SET 2: NTPC Farakka's other CSR work
# =====================================================================

def heart(p, x, y, s, fill=255, w=8):
    pts = [(x + s * 16 * math.sin(t) ** 3 / 17, y - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17)
           for t in [2 * math.pi * i / 80 for i in range(81)]]
    p.d.polygon(pts, fill=fill)
    p.d.line(pts, fill=K, width=w, joint='curve')

def glasses(p, x, y, s, w=7):
    for dx in (-1, 1):
        p.d.ellipse([x + dx * s * 0.55 - s * 0.4, y - s * 0.32, x + dx * s * 0.55 + s * 0.4, y + s * 0.32], fill=255, outline=K, width=w)
    p.d.arc([x - s * 0.2, y - s * 0.25, x + s * 0.2, y + s * 0.1], 200, 340, fill=K, width=w)

# ---------------- 7. Health camp maze ----------------
def van(p, x, y, s):
    """mobile health van facing right; (x, y) = ground under the middle"""
    d = p.d
    d.rounded_rectangle([x - s, y - s * 0.75, x + s * 0.45, y - s * 0.12], radius=s * 0.08, fill=255, outline=K, width=9)
    cab = [(x + s * 0.45, y - s * 0.6), (x + s * 0.72, y - s * 0.6), (x + s * 0.95, y - s * 0.35), (x + s * 0.95, y - s * 0.12), (x + s * 0.45, y - s * 0.12)]
    d.polygon(cab, fill=255)
    d.line(cab + [cab[0]], fill=K, width=9, joint='curve')
    d.polygon([(x + s * 0.55, y - s * 0.52), (x + s * 0.7, y - s * 0.52), (x + s * 0.85, y - s * 0.35), (x + s * 0.55, y - s * 0.35)], outline=K, width=6)
    heart(p, x - s * 0.28, y - s * 0.46, s * 0.2, fill=K, w=4)
    for wx in (x - s * 0.62, x + s * 0.6):
        d.ellipse([wx - s * 0.17, y - s * 0.3, wx + s * 0.17, y + s * 0.04], fill=K)
        d.ellipse([wx - s * 0.07, y - s * 0.2, wx + s * 0.07, y - s * 0.06], fill=255)
    p.run([(x - s * 1.2, y + s * 0.06), (x + s * 1.15, y + s * 0.06)], dash=22, gap=12, width=6)

def tent(p, x, y, w, h):
    """village health and eye camp tent; (x, y) = ground under the middle"""
    d = p.d
    top = (x, y - h)
    d.polygon([top, (x - w / 2, y), (x + w / 2, y)], fill=255)
    d.line([top, (x - w / 2, y), (x + w / 2, y), top], fill=K, width=10, joint='curve')
    d.polygon([(x, y - h * 0.5), (x - w * 0.13, y), (x + w * 0.13, y)], fill=K)
    d.line([top, (x, y - h - 90)], fill=K, width=8)
    d.polygon([(x, y - h - 90), (x + 80, y - h - 68), (x, y - h - 46)], fill=255, outline=K)
    d.line([(x, y - h - 90), (x + 80, y - h - 68), (x, y - h - 46)], fill=K, width=6)
    heart(p, x - w * 0.24, y - h * 0.32, 52, fill=255, w=6)
    glasses(p, x + w * 0.25, y - h * 0.3, 52, w=6)
    # sign board
    sx, sy = x - w / 2 - 330, y - 300
    d.rectangle([sx, sy, sx + 300, sy + 150], fill=255, outline=K, width=8)
    d.line([(sx + 150, sy + 150), (sx + 150, y)], fill=K, width=10)
    p.centre(sy + 12, 'स्वास्थ्य एवं', F('Mukta-ExtraBold.ttf', 46), x=sx + 150)
    p.centre(sy + 72, 'नेत्र शिविर', F('Mukta-ExtraBold.ttf', 46), x=sx + 150)

def sheet_health_maze(M):
    p = Page()
    p.frame('स्वास्थ्य शिविर', 'To the Health Camp', 'मोबाइल हेल्थ वैन को गाँव के स्वास्थ्य शिविर तक पहुँचाओ!',
            'Drive the mobile health van to the village health and eye camp.')
    rows, cols, adj = M
    s = 120
    x0, y0 = (W - cols * s) / 2, 1290
    draw_rect_maze(p, x0, y0, s, rows, cols, adj)
    van(p, x0 + 160, y0 - 110, 150)
    p.tilted('Start', F('Kalam-Bold.ttf', 74), x0 + 480, y0 - 190, 5)
    ex = x0 + cols * s - s / 2
    p.run([(ex, y0 + rows * s + 20), (ex, y0 + rows * s + 90)], dash=20, gap=12, width=8)
    tent(p, ex - 260, y0 + rows * s + 560, 480, 360)
    return p

# ---------------- 8. Sort the waste (Swachhata) ----------------
def item_banana(p, x, y):
    top, bot = [], []
    for i in range(31):
        t = i / 30
        a = math.radians(150 - 120 * t)
        cx_, cy_ = x + 250 * math.cos(a), y - 190 + 250 * math.sin(a)
        th = 48 * math.sin(math.pi * t) ** 0.7 + 5
        top.append((cx_ - math.cos(a) * th, cy_ - math.sin(a) * th))
        bot.append((cx_ + math.cos(a) * th, cy_ + math.sin(a) * th))
    poly = top + bot[::-1]
    p.d.polygon(poly, fill=255)
    p.d.line(poly + [poly[0]], fill=K, width=9, joint='curve')
    mid = [((u[0] + v[0]) / 2, (u[1] + v[1]) / 2) for u, v in zip(top, bot)][5:26]
    p.run(mid, dash=18, gap=12, width=5)
    ex, ey = top[-1]
    p.d.line([(ex, ey), (ex + 22, ey - 30)], fill=K, width=14)
    return 'Banana peel', 'केले का छिलका', 'wet'

def item_apple(p, x, y):
    pts = smooth([(x - 75, y - 95), (x - 40, y - 60), (x - 28, y), (x - 40, y + 60), (x - 75, y + 95), (x, y + 105),
                  (x + 75, y + 95), (x + 40, y + 60), (x + 28, y), (x + 40, y - 60), (x + 75, y - 95), (x, y - 105), (x - 75, y - 95)], 8)
    p.d.polygon(pts, fill=255)
    p.d.line(pts, fill=K, width=9, joint='curve')
    p.d.line([(x, y - 105), (x + 10, y - 160)], fill=K, width=9)
    p.satin_leaf(x + 10, y - 150, math.radians(-30), 70, 32, w=5)
    for dy in (-14, 14):
        p.d.polygon(ellipse_pts(x, y + dy, 9, 15, 0), fill=K)
    return 'Apple core', 'सेब का बचा भाग', 'wet'

def item_flowers(p, x, y):
    for dx, r in ((-50, 55), (55, 48)):
        p.run([(x + dx, y + 110), (x + dx * 0.6, y + 20)], dash=18, gap=10, width=7)
        p.lazy_daisy(x + dx, y - 20 + abs(dx) * 0.2, r, 6, dx * 0.01, w=7)
    p.satin_leaf(x, y + 90, math.radians(-120), 70, 30, w=5)
    return 'Old flowers', 'बासी फूल', 'wet'

def item_leaves(p, x, y):
    for ang, L in ((-150, 130), (-95, 150), (-40, 130)):
        p.satin_leaf(x, y + 90, math.radians(ang), L, 60, w=6)
    return 'Fallen leaves', 'सूखे पत्ते', 'wet'

def item_bottle(p, x, y):
    d = p.d
    d.rectangle([x - 22, y - 150, x + 22, y - 125], fill=K)
    body = smooth([(x - 22, y - 125), (x - 22, y - 95), (x - 60, y - 55), (x - 60, y + 110), (x + 60, y + 110), (x + 60, y - 55), (x + 22, y - 95), (x + 22, y - 125)], 6)
    d.polygon(body, fill=255)
    d.line(body, fill=K, width=9, joint='curve')
    d.rectangle([x - 60, y - 10, x + 60, y + 45], outline=K, width=7)
    return 'Plastic bottle', 'प्लास्टिक की बोतल', 'dry'

def item_paper(p, x, y):
    d = p.d
    d.polygon([(x - 95, y - 105), (x + 80, y - 115), (x + 100, y + 95), (x - 80, y + 105)], fill=255, outline=K)
    d.line([(x - 95, y - 105), (x + 80, y - 115), (x + 100, y + 95), (x - 80, y + 105), (x - 95, y - 105)], fill=K, width=8)
    d.rectangle([x - 115, y - 125, x + 70, y + 85], fill=255, outline=K, width=9)
    d.text((x - 95, y - 120), 'NEWS', font=F('Mukta-ExtraBold.ttf', 52), fill=K)
    for yy in range(int(y - 30), int(y + 75), 22):
        d.line([(x - 95, yy), (x + 50, yy)], fill=G, width=6)
    return 'Newspaper', 'अख़बार', 'dry'

def item_can(p, x, y):
    d = p.d
    d.rectangle([x - 65, y - 95, x + 65, y + 95], fill=255)
    d.line([(x - 65, y - 95), (x - 65, y + 95)], fill=K, width=9)
    d.line([(x + 65, y - 95), (x + 65, y + 95)], fill=K, width=9)
    d.arc([x - 65, y + 70, x + 65, y + 120], 0, 180, fill=K, width=9)
    d.ellipse([x - 65, y - 120, x + 65, y - 70], fill=255, outline=K, width=9)
    d.ellipse([x - 20, y - 103, x + 20, y - 87], outline=K, width=5)
    for yy in (y - 50, y + 50):
        d.arc([x - 65, yy - 20, x + 65, yy + 20], 0, 180, fill=G, width=6)
    return 'Tin can', 'टिन का डिब्बा', 'dry'

def item_box(p, x, y):
    d = p.d
    f = [(x - 100, y - 40), (x + 50, y - 40), (x + 50, y + 105), (x - 100, y + 105)]
    t = [(x - 100, y - 40), (x - 45, y - 100), (x + 105, y - 100), (x + 50, y - 40)]
    sd = [(x + 50, y - 40), (x + 105, y - 100), (x + 105, y + 45), (x + 50, y + 105)]
    for poly in (f, t, sd):
        d.polygon(poly, fill=255)
        d.line(poly + [poly[0]], fill=K, width=9, joint='curve')
    d.line([(x - 72, y - 70), (x + 78, y - 70)], fill=G, width=12)
    return 'Cardboard box', 'गत्ते का डिब्बा', 'dry'

WASTE = [item_banana, item_bottle, item_flowers, item_paper, item_can, item_apple, item_box, item_leaves]

def bin_(p, x, y, hi, en, sub, kind):
    d = p.d
    w, h = 560, 420
    body = [(x - w / 2, y - h), (x + w / 2, y - h), (x + w / 2 - 50, y), (x - w / 2 + 50, y)]
    d.polygon(body, fill=255)
    d.line(body + [body[0]], fill=K, width=12, joint='curve')
    d.rounded_rectangle([x - w / 2 - 30, y - h - 60, x + w / 2 + 30, y - h], radius=16, fill=255, outline=K, width=12)
    d.rounded_rectangle([x - 70, y - h - 100, x + 70, y - h - 60], radius=14, outline=K, width=10)
    p.centre(y - h + 30, hi, F('Mukta-ExtraBold.ttf', 74), x=x)
    p.centre(y - h + 125, en, F('Mukta-ExtraBold.ttf', 64), x=x)
    p.centre(y - h + 205, sub, F('Mukta-SemiBold.ttf', 42), x=x)
    if kind == 'wet':
        p.satin_leaf(x - 70, y - 70, math.radians(-25), 140, 60, w=6)
    else:
        p.d.rectangle([x - 14, y - 160, x + 14, y - 145], fill=K)
        p.d.rounded_rectangle([x - 34, y - 145, x + 34, y - 40], radius=14, outline=K, width=7)

def sheet_waste():
    p = Page()
    p.frame('कचरा कहाँ जाए?', 'Sort the Waste', 'हर चीज़ से सही डिब्बे तक लाइन खींचो: गीला या सूखा?',
            'Swachhata! Draw a line from each item to the right bin: wet or dry?')
    xs = [W * (k + 0.5) / 4 * 0.84 + W * 0.08 for k in range(4)]
    f1, f2 = F('Mukta-Bold.ttf', 46), F('Mukta-SemiBold.ttf', 42)
    for i, fn in enumerate(WASTE):
        x, y = xs[i % 4], 1260 + (i // 4) * 600
        en, hi, _ = fn(p, x, y)
        p.centre(y + 150, en, f1, x=x)
        p.centre(y + 205, hi, f2, x=x)
        p.knot(x, y + 285, 14)
    bin_(p, W * 0.29, 3060, 'गीला कचरा', 'WET', 'हरा डिब्बा · Green bin', 'wet')
    bin_(p, W * 0.71, 3060, 'सूखा कचरा', 'DRY', 'नीला डिब्बा · Blue bin', 'dry')
    for x in (W * 0.29, W * 0.71):
        p.knot(x, 2560, 14)
    return p

# ---------------- 9. Dream big (Girl Empowerment Mission) ----------------
CAREERS = ['DOCTOR', 'PILOT', 'TEACHER', 'ENGINEER', 'SCIENTIST', 'ARTIST', 'NURSE', 'POLICE',
           'FARMER', 'ATHLETE', 'LAWYER', 'LEADER']

def sheet_dream(G_):
    p = Page()
    p.frame('सपनों की उड़ान', 'Dream Big', 'लड़कियाँ कुछ भी बन सकती हैं! ये पेशे खोजो।',
            'Girl Empowerment Mission: girls can be anything! Find these careers.')
    g, placed = G_
    n = len(g)
    s = 100
    x0, y0 = (W - n * s) / 2, 1060
    draw_word_grid(p, x0, y0, s, g, placed)
    word_list(p, CAREERS, y0 + n * s + 80, step=86)
    by = y0 + n * s + 80 + 3 * 86 + 50
    p.run(rrect_pts(230, by, W - 230, 3150, 40), dash=30, gap=18, width=8, closed=True)
    p.d.text((280, by + 30), 'मेरा सपना: बड़े होकर ____________ बनना!', font=F('Kalam-Bold.ttf', 64), fill=K)
    p.d.text((280, by + 120), 'My dream: when I grow up I will be a ____________. Draw it here!', font=F('Mukta-SemiBold.ttf', 46), fill=60)
    p.lazy_daisy(W - 340, 3030, 60, 6, 0.2, w=7)
    return p

# ---------------- 10. Light it up (dot to dot, save power) ----------------
def bulb_points(cx, cy, r):
    pts = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(120, 421, 12)]   # glass, left to right over the top
    pts += [(cx + r * 0.38, cy + r * 1.1), (cx + r * 0.33, cy + r * 1.3)]                                           # neck, right
    pts += [(cx + r * 0.33, cy + r * 1.75), (cx + r * 0.13, cy + r * 1.92), (cx - r * 0.13, cy + r * 1.92), (cx - r * 0.33, cy + r * 1.75)]  # cap
    pts += [(cx - r * 0.33, cy + r * 1.3), (cx - r * 0.38, cy + r * 1.1)]                                           # neck, left
    return pts

def sheet_bulb():
    p = Page()
    p.frame('बत्ती जलाओ', 'Light It Up', 'बिंदुओं को गिनती के क्रम से जोड़ो!',
            'Join the dots in order from 1, then back to 1. What did you make?')
    cx, cy, r = W / 2, 1700, 470
    pts = bulb_points(cx, cy, r)
    # hints already stitched: filament and the screw threads
    p.run([(cx - r * 0.2, cy + r * 1.1), (cx - r * 0.2, cy + r * 0.3)], dash=18, gap=12, width=6)
    p.run([(cx + r * 0.2, cy + r * 1.1), (cx + r * 0.2, cy + r * 0.3)], dash=18, gap=12, width=6)
    zz = [(cx - r * 0.2 + r * 0.4 * i / 8, cy + r * 0.3 - (r * 0.12 if i % 2 else 0)) for i in range(9)]
    p.line(zz, width=7)
    for k in range(3):
        yy = cy + r * (1.42 + 0.11 * k)
        p.run([(cx - r * 0.3, yy), (cx + r * 0.3, yy + r * 0.05)], dash=20, gap=12, width=6)
    f = F('Mukta-Bold.ttf', 44)
    ox, oy = cx, cy + r * 0.55
    for i, (x, y) in enumerate(pts):
        p.knot(x, y, 13)
        dx, dy = x - ox, y - oy
        L = math.hypot(dx, dy) or 1
        tx, ty = x + dx / L * 58, y + dy / L * 50
        p.d.text((tx, ty), str(i + 1), font=f, fill=K, anchor='mm')
    # rays to colour once it is lit
    for a in range(195, 346, 30):
        a = math.radians(a)
        p.run([(cx + math.cos(a) * (r + 120), cy + math.sin(a) * (r + 120)), (cx + math.cos(a) * (r + 200), cy + math.sin(a) * (r + 200))], dash=20, gap=12, width=8)
    by = 2780
    p.run(rrect_pts(300, by, W - 300, by + 330, 40), dash=30, gap=18, width=8, closed=True)
    p.centre(by + 40, 'बिजली बचाओ!', F('Kalam-Bold.ttf', 84))
    p.centre(by + 160, 'कमरे से निकलते समय बत्ती और पंखा बंद करो।', F('Mukta-Bold.ttf', 56))
    p.centre(by + 240, 'Save power: switch off lights and fans when you leave the room.', F('Mukta-SemiBold.ttf', 46), fill=60)
    return p

# ---------------- 11. Village walk (map and directions) ----------------
MX0, MY0, MDX, MDY, MC, MR = 300, 1120, 330, 280, 6, 5
PLACES = {  # intersection: (English, Hindi, where the label sits)
    (0, 0): ('Bus stop', 'बस स्टॉप', 'dr'),
    (2, 0): ('Panchayat', 'पंचायत भवन', 'dr'),
    (1, 1): ('School', 'विद्यालय', 'ur'),
    (5, 1): ('Ganga ghat', 'गंगा घाट', 'ul'),
    (3, 2): ('Health camp', 'स्वास्थ्य शिविर', 'ur'),
    (0, 3): ('Kantha centre', 'काँथा केंद्र', 'ur'),
    (2, 3): ('Market', 'बाज़ार', 'ur'),
    (5, 3): ('Water tank', 'पानी की टंकी', 'ul'),
    (4, 4): ('Playground', 'खेल मैदान', 'ur'),
}
START = (0, 4)
DIRS = {'E': (1, 0, 'East', 'पूर्व'), 'W': (-1, 0, 'West', 'पश्चिम'), 'N': (0, -1, 'North', 'उत्तर'), 'S': (0, 1, 'South', 'दक्षिण')}
TRIPS = [[(2, 'E'), (1, 'N')], [(3, 'N'), (1, 'E')], [(4, 'E'), (2, 'N'), (1, 'W')], [(4, 'N'), (2, 'E')]]

def trip_end(trip):
    c, r = START
    for n, k in trip:
        c, r = c + DIRS[k][0] * n, r + DIRS[k][1] * n
        assert 0 <= c < MC and 0 <= r < MR
    assert (c, r) in PLACES, (trip, (c, r))
    return (c, r)

def mpos(c, r, x0=MX0, y0=MY0, dx=MDX, dy=MDY):
    return x0 + c * dx, y0 + r * dy

def pin(p, x, y, s=1.0):
    pts = [(x, y)] + [(x + math.cos(a) * 34 * s, y - 62 * s + math.sin(a) * 34 * s) for a in [math.radians(t) for t in range(150, 391, 10)]] + [(x, y)]
    p.d.polygon(pts, fill=K)
    p.d.ellipse([x - 13 * s, y - 75 * s, x + 13 * s, y - 49 * s], fill=255)

def star(p, x, y, R_, fill=K):
    pts = [(x + math.cos(math.radians(-90 + 36 * i)) * (R_ if i % 2 == 0 else R_ * 0.42),
            y + math.sin(math.radians(-90 + 36 * i)) * (R_ if i % 2 == 0 else R_ * 0.42)) for i in range(10)]
    p.d.polygon(pts, fill=fill, outline=K)

def house(p, x, y, s=1.0):
    p.d.rectangle([x - 40 * s, y - 40 * s, x + 40 * s, y + 30 * s], fill=255, outline=K, width=6)
    p.d.polygon([(x - 55 * s, y - 38 * s), (x, y - 85 * s), (x + 55 * s, y - 38 * s)], fill=K)
    p.d.rectangle([x - 12 * s, y - 5 * s, x + 12 * s, y + 30 * s], fill=K)

def tree(p, x, y, s=1.0):
    p.d.line([(x, y + 40 * s), (x, y)], fill=K, width=8)
    p.d.ellipse([x - 38 * s, y - 70 * s, x + 38 * s, y + 6 * s], fill=255, outline=K, width=7)

def draw_map(p, labels=True, route=None, x0=MX0, y0=MY0, dx=MDX, dy=MDY, sc=1.0):
    d = p.d
    xr = x0 + (MC - 1) * dx
    # river Ganga down the right side
    gx = xr + 120 * sc
    for k in range(6):
        pts = [(gx + k * 30 * sc + 14 * sc * math.sin(t / 40), t) for t in range(int(y0 - 120 * sc), int(y0 + (MR - 1) * dy + 120 * sc), 6)]
        d.line(pts, fill=K if k in (0, 5) else G, width=int(7 * sc) if k in (0, 5) else int(4 * sc))
    if labels:
        p.tilted('गंगा', F('Kalam-Bold.ttf', 60), gx + 80 * sc, y0 + 2 * dy, 90)
    # roads: black band with a white middle gives two kerb lines and clean crossings
    rw = 70 * sc
    for pass_, (col, wd) in enumerate([(K, rw + 12 * sc), (255, rw - 6 * sc)]):
        for r in range(MR):
            y = y0 + r * dy
            d.line([(x0 - 90 * sc, y), (xr + 60 * sc, y)], fill=col, width=int(wd))
        for c in range(MC):
            x = x0 + c * dx
            d.line([(x, y0 - 90 * sc), (x, y0 + (MR - 1) * dy + 90 * sc)], fill=col, width=int(wd))
    if not labels:
        return
    used = set()
    for (c, r), (en, hi, where) in PLACES.items():
        bx = c if 'r' in where else c - 1
        by = r if 'd' in where else r - 1
        used.add((bx, by))
    for bx in range(-1, MC - 1):
        for by in range(-1, MR):
            if (bx, by) in used or bx < 0 or by < 0 or by >= MR - 1:
                continue
            cx, cy = x0 + bx * dx + dx / 2, y0 + by * dy + dy / 2
            if (bx * 3 + by) % 2:
                house(p, cx - 50, cy + 30, 0.9); tree(p, cx + 70, cy + 20, 0.9)
            else:
                tree(p, cx - 60, cy + 25, 0.9); house(p, cx + 55, cy + 35, 0.9)
    f1, f2 = F('Mukta-ExtraBold.ttf', 38), F('Mukta-Bold.ttf', 36)
    for (c, r), (en, hi, where) in PLACES.items():
        x, y = mpos(c, r)
        bx0 = x + 48 if 'r' in where else x - dx + 48
        by0 = y + 48 if 'd' in where else y - dy + 52
        cxl = bx0 if 'r' in where else bx0 + dx - 96          # label corner nearest the pin
        cyl = by0 if 'd' in where else by0 + dy - 104
        p.run([(x, y), (cxl, cyl)], dash=12, gap=8, width=6)
        d.rounded_rectangle([bx0, by0, bx0 + dx - 96, by0 + dy - 104], radius=12, fill=255, outline=K, width=5)
        p.centre(by0 + 10, en, f1, x=bx0 + (dx - 96) / 2)
        p.centre(by0 + 66, hi, f2, x=bx0 + (dx - 96) / 2)
        pin(p, x, y)
    sx, sy = mpos(*START)
    star(p, sx, sy, 62)
    p.d.text((sx - 40, sy + 100), 'You are here · आप यहाँ हैं', font=F('Mukta-ExtraBold.ttf', 44), fill=K)

def compass(p, x, y, R_=110):
    f = F('Mukta-ExtraBold.ttf', 44)
    for ang, lab in ((-90, 'N उ'), (0, 'E पू'), (90, 'S द'), (180, 'W प')):
        a = math.radians(ang)
        tip = (x + math.cos(a) * R_, y + math.sin(a) * R_)
        side1 = (x + math.cos(a + 1.57) * 22, y + math.sin(a + 1.57) * 22)
        side2 = (x + math.cos(a - 1.57) * 22, y + math.sin(a - 1.57) * 22)
        p.d.polygon([tip, side1, side2], fill=K if ang == -90 else 255, outline=K)
        p.d.line([tip, side1, side2, tip], fill=K, width=5)
        p.d.text((x + math.cos(a) * (R_ + 62), y + math.sin(a) * (R_ + 50)), lab, font=f, fill=K, anchor='mm')

def sheet_village():
    p = Page()
    p.frame('गाँव की सैर', 'Village Walk', 'तारे से शुरू करो, रास्ता पढ़ो और लिखो कहाँ पहुँचे!',
            'Start at the star each time. Walk the blocks and write where you reach.')
    draw_map(p)
    y = 2470
    fe, fh = F('Mukta-Bold.ttf', 50), F('Mukta-SemiBold.ttf', 44)
    for i, trip in enumerate(TRIPS):
        trip_end(trip)
        en = ', then '.join(f'{n} {"block" if n == 1 else "blocks"} {DIRS[k][2]}' for n, k in trip)
        hi = ', फिर '.join(f'{DIRS[k][3]} में {n}' for n, k in trip)
        yy = y + i * 160
        p.d.text((250, yy), f'{i + 1}. {en}', font=fe, fill=K)
        p.d.text((300, yy + 62), hi, font=fh, fill=70)
        p.run([(1560, yy + 70), (1880, yy + 70)], dash=18, gap=12, width=6)
    compass(p, W - 330, 2720, 90)
    return p

# ---------------- 12. Picture sudoku ----------------
def sudoku_solution(rnd):
    base = [[0, 1, 2, 3], [2, 3, 0, 1], [1, 0, 3, 2], [3, 2, 1, 0]]
    sym = list(range(4)); rnd.shuffle(sym)
    bands = [0, 1]; rnd.shuffle(bands)
    rows = [b * 2 + i for b in bands for i in rnd.sample([0, 1], 2)]
    stacks = [0, 1]; rnd.shuffle(stacks)
    cols = [b * 2 + i for b in stacks for i in rnd.sample([0, 1], 2)]
    g = [[sym[base[r][c]] for c in cols] for r in rows]
    if rnd.random() < 0.5:
        g = [list(x) for x in zip(*g)]
    return g

def sudoku_count(g, limit=2):
    for i in range(16):
        r, c = divmod(i, 4)
        if g[r][c] is None:
            n = 0
            for v in range(4):
                if all(g[r][k] != v for k in range(4)) and all(g[k][c] != v for k in range(4)) and \
                   all(g[rr][cc] != v for rr in range(r // 2 * 2, r // 2 * 2 + 2) for cc in range(c // 2 * 2, c // 2 * 2 + 2)):
                    g[r][c] = v
                    n += sudoku_count(g, limit - n)
                    g[r][c] = None
                    if n >= limit:
                        break
            return n
    return 1

def sudoku(rnd, givens):
    while True:
        sol = sudoku_solution(rnd)
        puz = [row[:] for row in sol]
        cells = list(range(16)); rnd.shuffle(cells)
        for i in cells:
            if sum(v is not None for row in puz for v in row) <= givens:
                break
            r, c = divmod(i, 4)
            keep = puz[r][c]
            puz[r][c] = None
            if sudoku_count([row[:] for row in puz]) != 1:
                puz[r][c] = keep
        if sum(v is not None for row in puz for v in row) == givens:
            return puz, sol

def symbol(p, k, x, y, s):
    """the four sudoku pictures, s = cell size"""
    if k == 0:
        p.lotus(x, y + s * 0.2, s * 0.5, w=max(4, int(s / 28)))
    elif k == 1:
        p.lazy_daisy(x, y, s * 0.3, 6, 0.3, w=max(4, int(s / 30)))
    elif k == 2:
        p.satin_leaf(x - s * 0.28, y + s * 0.22, math.radians(-40), s * 0.65, s * 0.3, w=max(3, int(s / 34)))
    else:
        u = s / 300
        p.d.rounded_rectangle([x - 70 * u, y - 115 * u, x + 70 * u, y - 85 * u], radius=6, fill=255, outline=K, width=max(3, int(8 * u)))
        p.d.rounded_rectangle([x - 70 * u, y + 85 * u, x + 70 * u, y + 115 * u], radius=6, fill=255, outline=K, width=max(3, int(8 * u)))
        p.d.rectangle([x - 52 * u, y - 85 * u, x + 52 * u, y + 85 * u], fill=255, outline=K, width=max(3, int(8 * u)))
        for yy in range(int(y - 75 * u), int(y + 80 * u), max(4, int(17 * u))):
            p.d.line([(x - 52 * u, yy), (x + 52 * u, yy + 6 * u)], fill=G, width=max(2, int(5 * u)))

SYM_NAMES = [('Lotus', 'कमल'), ('Flower', 'फूल'), ('Leaf', 'पत्ता'), ('Spool', 'रील')]

def draw_sudoku(p, x0, y0, s, grid):
    d = p.d
    for r in range(4):
        for c in range(4):
            d.rectangle([x0 + c * s, y0 + r * s, x0 + (c + 1) * s, y0 + (r + 1) * s], outline=K, width=max(3, int(s / 50)))
            if grid[r][c] is not None:
                symbol(p, grid[r][c], x0 + c * s + s / 2, y0 + r * s + s / 2, s)
    d.rectangle([x0, y0, x0 + 4 * s, y0 + 4 * s], outline=K, width=max(6, int(s / 18)))
    d.line([(x0 + 2 * s, y0), (x0 + 2 * s, y0 + 4 * s)], fill=K, width=max(6, int(s / 18)))
    d.line([(x0, y0 + 2 * s), (x0 + 4 * s, y0 + 2 * s)], fill=K, width=max(6, int(s / 18)))

def sheet_sudoku(SD):
    p = Page()
    p.frame('चित्र सुडोकू', 'Picture Sudoku', 'हर लाइन, हर कॉलम और हर मोटे डिब्बे में चारों चित्र एक-एक बार!',
            'Draw the missing pictures: each row, column and thick box has all four once.')
    f1, f2 = F('Mukta-Bold.ttf', 44), F('Mukta-SemiBold.ttf', 40)
    for k in range(4):
        x = W / 2 + (k - 1.5) * 420
        symbol(p, k, x, 1110, 170)
        p.centre(1205, f'{SYM_NAMES[k][0]} · {SYM_NAMES[k][1]}', f1, x=x)
    s = 190
    labels = ['Easy · आसान', 'Medium · थोड़ा मुश्किल', 'Tricky · सबसे मुश्किल']
    spots = [(W / 2 - 4 * s - 90, 1400), (W / 2 + 90, 1400), (W / 2 - 2 * s, 2300)]
    for (puz, sol), (x0, y0), lab in zip(SD, spots, labels):
        p.centre(y0 - 75, lab, F('Mukta-ExtraBold.ttf', 50), x=x0 + 2 * s)
        draw_sudoku(p, x0, y0, s, puz)
    return p

# ---------------- answers for set 2 ----------------
def sheet_answers_2(HM, DG, SD):
    p = Page()
    p.frame('उत्तर (भाग 2)', 'Answers, set 2', 'स्टॉल टीम के लिए: यह पन्ना काउंटर पर रखें', 'For the stall team: keep this one at the counter.', name_line=False)
    title, body, bodyh = F('Mukta-ExtraBold.ttf', 50), F('Mukta-SemiBold.ttf', 42), F('Mukta-Regular.ttf', 40)
    p.d.text((230, 990), '7. To the Health Camp', font=title, fill=K)
    rows, cols, adj = HM
    draw_rect_maze(p, 260, 1110, 60, rows, cols, adj, solution=14, wall=6)
    # waste
    x = W / 2 + 80
    p.d.text((x, 990), '8. Sort the Waste', font=title, fill=K)
    yy = 1070
    for kind, head in (('wet', 'Wet · गीला (green bin)'), ('dry', 'Dry · सूखा (blue bin)')):
        p.d.text((x, yy), head, font=F('Mukta-Bold.ttf', 44), fill=K); yy += 60
        scratch = Page()
        for fn in WASTE:
            en, hi, k = fn(scratch, 300, 300)
            if k == kind:
                p.d.text((x + 30, yy), f'{en} · {hi}', font=body, fill=K); yy += 52
        yy += 20
    p.d.text((x, yy + 10), '10. Light It Up: a light bulb!', font=title, fill=K)
    # dream word hunt
    p.d.text((230, 1860), '9. Dream Big', font=title, fill=K)
    g, placed = DG
    draw_word_grid(p, 270, 1970, 66, g, placed, solution=True, size=38)
    # village walk
    p.d.text((x, 1860), '11. Village Walk', font=title, fill=K)
    for i, trip in enumerate(TRIPS):
        en, hi, _ = PLACES[trip_end(trip)]
        p.d.text((x + 30, 1940 + i * 60), f'{i + 1}. {en} · {hi}', font=body, fill=K)
    # sudoku
    p.d.text((x, 2230), '12. Picture Sudoku', font=title, fill=K)
    s = 92
    for i, (puz, sol) in enumerate(SD):
        draw_sudoku(p, x + 20 + (i % 2) * (4 * s + 60), 2320 + (i // 2) * (4 * s + 40), s, sol)
    return p


if __name__ == '__main__':
    random.seed(SEED)
    CM = circle_maze()
    RM = rect_maze()
    WG = word_grid()
    CW = make_crossword()
    perm = tangle()
    kinds = ['bag', 'saree', 'hoop', 'cushion']
    set1 = [
        ('1-thread-the-needle-maze.png', sheet_hoop_maze(CM)),
        ('2-jute-to-the-mela-maze.png', sheet_jute_maze(RM)),
        ('3-word-hunt.png', sheet_word_hunt(WG)),
        ('4-craft-crossword.png', sheet_crossword(CW)),
        ('5-tangled-threads.png', sheet_threads(perm, kinds)),
        ('6-finish-the-kantha.png', sheet_mirror()),
        ('answers-1.png', sheet_answers(CM, RM, WG, CW, perm, kinds)),
    ]
    random.seed(SEED + 1)               # set 2 has its own random stream, so set 1 never changes
    HM = rect_maze(cols=14, rows=11)
    DG = word_grid(12, CAREERS)
    rnd = random.Random(SEED + 2)
    SD = [sudoku(rnd, g) for g in (9, 7, 5)]
    set2 = [
        ('7-health-camp-maze.png', sheet_health_maze(HM)),
        ('8-sort-the-waste.png', sheet_waste()),
        ('9-dream-big-word-hunt.png', sheet_dream(DG)),
        ('10-light-it-up-dot-to-dot.png', sheet_bulb()),
        ('11-village-walk-map.png', sheet_village()),
        ('12-picture-sudoku.png', sheet_sudoku(SD)),
        ('answers-2.png', sheet_answers_2(HM, DG, SD)),
    ]
    imgs = {}
    for name, pg in set1 + set2:
        print('saved', pg.save(name))
        imgs[name] = pg.img.convert('RGB')

    def pdf(title, names):
        path = os.path.join(out_dir, title)
        pages = [imgs[n] for n in names]
        pages[0].save(path, save_all=True, append_images=pages[1:], resolution=300)
        print('saved', path)
    puzzles = [n for n, _ in set1 + set2 if not n.startswith('answers')]
    pdf('Utsav Hunar Ka activity sheets.pdf', puzzles + ['answers-1.png', 'answers-2.png'])
    pdf('Set 1 - kantha and jute.pdf', [n for n, _ in set1])
    pdf('Set 2 - health, swachhata, GEM, power, village.pdf', [n for n, _ in set2])
