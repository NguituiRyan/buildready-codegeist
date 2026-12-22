"""Run once with normal Python (numpy + OpenCV): routes the board and bakes tex/<board>.png.  R = copper, G = silkscreen, B = solder mask opening."""
import heapq, math, os, sys, time
import cv2, numpy as np
import board_layout as L
PX = 1000                                                       # pixels per cm
G = 0.015; GW, GH = round(L.W / G), round(L.H / G)              # routing grid
TW, CL = 0.016, 0.014                                           # trace width, clearance
HERE = os.path.dirname(os.path.abspath(__file__))
D8 = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
cell = lambda x, y: (int(round((x + L.W / 2) / G)), int(round((y + L.H / 2) / G)))
pos = lambda i, j: (i * G - L.W / 2, j * G - L.H / 2)

class Router:
    def __init__(s, pads):
        s.own = np.zeros((GH + 1, GW + 1), np.int32); s.pads = pads; s.paths = []; s.vias = []
        yy, xx = np.mgrid[0:GH + 1, 0:GW + 1]; s.X = xx * G - L.W / 2; s.Y = yy * G - L.H / 2
        s.own[(abs(s.X) > L.W / 2 - .06) | (abs(s.Y) > L.H / 2 - .06)] = -1
        for x, y in L.MOUNT: s.own[np.hypot(s.X - x, s.Y - y) < L.MOUNT_PAD + .04] = -1
        s.net = {k: i + 10 for i, k in enumerate(pads)}
        for k, p in pads.items(): s.mark_pad(p, s.net[k])
    def put(s, m, n):
        a = s.own[m]; s.own[m] = np.where((a == 0) | (a == n), n, -1)
    def mark_pad(s, p, n):
        e = CL + TW / 2
        s.put((abs(s.X - p[0]) < p[2] / 2 + e) & (abs(s.Y - p[1]) < p[3] / 2 + e) if p[4] == "r" else np.hypot(s.X - p[0], s.Y - p[1]) < p[2] + e, n)
    def merge(s, a, b):
        s.own[s.own == b] = a
        for k in s.net:
            if s.net[k] == b: s.net[k] = a
    def astar(s, a, b, n, limit=260000):
        ok = (s.own == 0) | (s.own == n); si, gi = cell(*a), cell(*b); ok[si[1], si[0]] = ok[gi[1], gi[0]] = True
        hq = [(0, 0, si, -1)]; best = {(si, -1): 0}; prev = {}; c = 0
        while hq:
            f, g, p, d = heapq.heappop(hq); c += 1
            if c > limit: return None
            if g > best.get((p, d), 1e9): continue
            if p == gi:
                out = [p]; k = (p, d)
                while k in prev: k = prev[k]; out.append(k[0])
                return out[::-1]
            for nd in ([(d + t) % 8 for t in (-1, 0, 1)] if d >= 0 else range(8)):
                q = (p[0] + D8[nd][0], p[1] + D8[nd][1])
                if not (0 <= q[0] <= GW and 0 <= q[1] <= GH) or not ok[q[1], q[0]]: continue
                ng = g + (1.41421 if nd % 2 else 1) + (0 if nd == d or d < 0 else 2.2)
                if ng < best.get((q, nd), 1e9):
                    best[(q, nd)] = ng; prev[(q, nd)] = (p, d); dx, dy = abs(q[0] - gi[0]), abs(q[1] - gi[1])
                    heapq.heappush(hq, (ng + max(dx, dy) + .41421 * min(dx, dy), ng, q, nd))
    def stub(s, a, n):                                          # short escape to a free spot for a via
        for r in np.arange(.12, .5, .03):
            for k in range(8):
                x, y = a[0] + r * math.cos(k * math.pi / 4), a[1] + r * math.sin(k * math.pi / 4); i, j = cell(x, y)
                if not (0 < i < GW and 0 < j < GH): continue
                if (np.isin(s.own[max(0, j - 2):j + 3, max(0, i - 2):i + 3], (0, n))).all():
                    p = s.astar(a, (x, y), n, 6000)
                    if p and len(p) < r / G * 1.7: return p, pos(i, j)
    def commit(s, p, n):
        pts = [pos(*q) for q in p]; s.paths.append(pts); m = np.zeros(s.own.shape, np.uint8)
        cv2.polylines(m, [np.array(p, np.int32)], False, 1, 1); s.put(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * math.ceil((TW + CL) / G) - 1,) * 2)) > 0, n)
    def route(s, nets):
        nets = [(a, b) for a, b in nets if a in s.net and b in s.net]
        nets.sort(key=lambda t: math.dist(s.pads[t[0]][:2], s.pads[t[1]][:2])); miss = 0
        for a, b in nets:
            if s.net[a] != s.net[b]: s.merge(s.net[a], s.net[b])
            n = s.net[a]; A, B = s.pads[a][:2], s.pads[b][:2]; p = s.astar(A, B, n)
            if p: s.commit(p, n); continue
            miss += 1
            for q in (A, B):
                t = s.stub(q, n)
                if t: s.commit(t[0], n); s.vias.append(t[1]); s.put(np.hypot(s.X - t[1][0], s.Y - t[1][1]) < .03 + CL + TW / 2, n)
        print("nets", len(nets), "via pairs", miss)
    def stitch(s):
        free = s.own == 0; d = cv2.distanceTransform(free.astype(np.uint8), cv2.DIST_L2, 5) * G; rng = np.random.default_rng(5)
        for y in np.arange(-2.8, 2.85, .4):
            for x in np.arange(-4.3, 4.35, .4):
                i, j = cell(x + rng.choice([-.06, 0, .06]), y + rng.choice([-.06, 0, .06]))
                if 0 < i < GW and 0 < j < GH and d[j, i] > .06: s.vias.append(pos(i, j))
        for x in np.arange(-4.4, 4.45, .2):                     # edge stitching
            for y in (-2.93, 2.93):
                if abs(abs(x) - 4.2) > .3 and not (y < 0 and -3.1 < x < -1.9) and not (y > 0 and -3.6 < x < -1.6): s.vias.append((x, y))
        for y in np.arange(-2.2, 2.25, .2):
            for x in (-4.43, 4.43): s.vias.append((x, y))

SH = 4
P = lambda x, y: (int(round((x + L.W / 2) * PX * 2 ** SH)), int(round((L.H / 2 - y) * PX * 2 ** SH)))
def line(im, pts, w, c=255):
    a = np.array([P(*p) for p in pts], np.int32); cv2.polylines(im, [a], False, c, max(1, round(w * PX)), cv2.LINE_AA, SH)
def disc(im, x, y, r, c=255): cv2.circle(im, P(x, y), int(r * PX * 2 ** SH), c, -1, cv2.LINE_AA, SH)
def rrect(im, x, y, w, h, r, c=255):
    r = min(r, w / 2 - 1e-4, h / 2 - 1e-4); pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for a in range(0, 91, 15): t = math.radians(a0 + a); pts.append(P(x + cx + r * math.cos(t), y + cy + r * math.sin(t)))
    cv2.fillPoly(im, [np.array(pts, np.int32)], c, cv2.LINE_AA, SH)
import matplotlib; from PIL import Image, ImageDraw, ImageFont
FONT = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data/fonts/ttf/DejaVuSansMono.ttf")
def text(im, s, x, y, h, a=0):                                  # monoline look: a light cut of a mono face, thickened evenly
    f = ImageFont.truetype(FONT, round(h * PX * 1.32)); b = f.getbbox(s); w, hh = b[2] - b[0] + 20, b[3] - b[1] + 20
    t = Image.new("L", (w, hh), 0); ImageDraw.Draw(t).text((10 - b[0], 10 - b[1]), s, 255, f); t = np.array(t.rotate(a, expand=True))
    cx, cy = (x + L.W / 2) * PX, (L.H / 2 - y) * PX; x0, y0 = int(cx - t.shape[1] / 2), int(cy - t.shape[0] / 2)
    x1, y1 = max(0, x0), max(0, y0); sub = im[y1:y0 + t.shape[0], x1:x0 + t.shape[1]]; sub[:] = np.maximum(sub, t[y1 - y0:y1 - y0 + sub.shape[0], x1 - x0:x1 - x0 + sub.shape[1]])

def bake(name, parts, nets, texts, seed=1):
    t0 = time.time(); pads = L.pads(parts); r = Router(pads)
    # keep-outs: the module's antenna end, module bodies (nothing routes under a shield can)
    r.own[(abs(r.X + 2.6) < 1.05) & (r.Y > 1.82)] = -1; r.own[(abs(r.X + 2.6) < .78) & (abs(r.Y - 1.2) < 1.15)] = -1
    if name == "node": r.own[(abs(r.X - 3.2) < .068) & (abs(r.Y - .3) < .15)] = -1
    r.route(nets); r.stitch(); print(name, "routed", round(time.time() - t0, 1), "s", len(r.vias), "vias")
    shape = (round(L.H * PX), round(L.W * PX)); tr = np.zeros(shape, np.uint8); keep = tr.copy(); silk = tr.copy(); op = tr.copy()
    power = {"U4", "J1", "L1"}
    for p in r.paths: line(tr, p, TW)
    for k, p in pads.items():
        rrect(tr, p[0], p[1], p[2], p[3], .012) if p[4] == "r" else disc(tr, p[0], p[1], p[2])
    for x, y in L.MOUNT: disc(tr, x, y, L.MOUNT_PAD)
    # ground pour = everything that is far enough from signals and edges
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * round(CL * PX) + 1,) * 2); far = cv2.dilate(tr, k)
    pour = np.zeros(shape, np.uint8); rrect(pour, 0, 0, L.W - .06, L.H - .06, .22); pour[far > 90] = 0
    cv2.rectangle(pour, (round(.95 * PX), 0), (round(2.87 * PX), round(1.12 * PX)), 0, -1)       # antenna keep-out under the module
    pour = cv2.morphologyEx(pour, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    if name == "node": rrect(pour, 3.2, .3, .3, .29, .02, 0)
    cu = np.maximum(tr, pour)
    for x, y in r.vias: disc(cu, x, y, .034); disc(cu, x, y, .014, 0)
    for k_, p in pads.items():
        if p[4] == "r": rrect(op, p[0], p[1], p[2] + .012, p[3] + .012, .014)
        else: disc(op, p[0], p[1], p[2] + (.05 if k_.startswith("FID") else .006))
    if name == "node": rrect(op, 3.2, .3, .275, .265, .02)
    for x, y in L.MOUNT: disc(op, x, y, L.MOUNT_PAD + .008)
    # silkscreen
    LW = .013
    def box(x, y, w, h, gap=0): line(silk, [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2), (x - w / 2, y - h / 2)], LW)
    for ref, (kind, x, y, a, w, h, dx, dy, sz) in parts.items():
        text(silk, ref, x + dx, y + dy, sz)
        if kind == "0402" or not w: pass
        elif kind.startswith(("qfn", "bme", "dfn", "ind")):      # corner marks and pin 1
            c = min(w, h) * .27
            for sx in (-1, 1):
                for sy in (-1, 1): line(silk, [(x + sx * (w / 2 - c), y + sy * h / 2), (x + sx * w / 2, y + sy * h / 2), (x + sx * w / 2, y + sy * (h / 2 - c))], LW)
            disc(silk, x - w / 2 - .05, y + h / 2 - .02, .018)
        elif kind == "esp32":
            line(silk, [(x - w / 2, y + .62), (x - w / 2, y + h / 2), (x + w / 2, y + h / 2), (x + w / 2, y + .62)], LW); line(silk, [(x - w / 2, y - h / 2 + .1), (x - w / 2, y - h / 2), (x - w / 2 + .12, y - h / 2)], LW)
            line(silk, [(x + w / 2, y - h / 2 + .1), (x + w / 2, y - h / 2), (x + w / 2 - .12, y - h / 2)], LW); disc(silk, x - w / 2 - .06, y + .525, .022)
        elif kind == "sot223": line(silk, [(x - w / 2, y - h / 2), (x - w / 2, y + h / 2), (x - .22, y + h / 2)], LW); line(silk, [(x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x + .22, y + h / 2)], LW)
        elif kind == "sop8":
            for s in (-1, 1): line(silk, [(x - w / 2, y + s * h / 2), (x + w / 2, y + s * h / 2)], LW)
            disc(silk, x - .3, y + .27, .02)
        else: box(x, y, w, h)
        if kind == "hdr4":
            for i in (-1, 0, 1): line(silk, [(x + i * .254, y - h / 2), (x + i * .254, y - h / 2 + .03)], LW)
    if name == "node":                                           # outline of the spring antenna and a ground symbol
        box(2.7, 2.4, 1.78, .56); line(silk, [(1.98, 2.12), (1.98, 2.68)], LW)
    for s, x, y, h, a in texts: text(silk, s, x, y, h, a)
    silk[cv2.dilate(op, np.ones((9, 9), np.uint8)) > 60] = 0
    cu = cv2.GaussianBlur(cu, (0, 0), 1.6); silk = cv2.GaussianBlur(silk, (0, 0), .8)
    os.makedirs(os.path.join(HERE, "tex"), exist_ok=True); f = os.path.join(HERE, "tex", name + ".png")
    cv2.imwrite(f, np.dstack([op, silk, cu]), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(f, os.path.getsize(f) // 1024, "KB", round(time.time() - t0, 1), "s")
    return np.dstack([op, silk, cu])

if __name__ == "__main__":
    for n in sys.argv[1:] or ["node", "gateway"]:
        im = bake(n, *((L.NODE, L.NODE_NETS, L.NODE_TEXT) if n == "node" else (L.GATE, L.GATE_NETS, L.GATE_TEXT)))
        if os.environ.get("PREVIEW"):
            c = im[..., 2:3] / 255.; o = np.array([44, 59, 12]) * .8 * (1 - c) + np.array([70, 92, 24]) * c; s = im[..., 1:2] / 255.; o = o * (1 - s) + 235 * s; m = im[..., 0:1] / 255.; o = o * (1 - m) + np.array([79, 174, 224]) * m
            cv2.imwrite(os.path.join(os.environ["PREVIEW"], n + "_prev.png"), cv2.resize(o.astype(np.uint8), None, fx=.17, fy=.17, interpolation=cv2.INTER_AREA))
