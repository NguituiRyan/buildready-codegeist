"""Makes the picture assets: web fonts, sheets (from shots4x/ if present), stitched scrolling panels, plates, grain, vignette.
Run: python film/hf/prep.py   All sheet pictures are laid out in 1280x720 shot pixels, so their real size does not matter."""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
H = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(H, "assets"); S = os.path.join(H, "..", "shots")
OUT = os.path.join(A, "shots"); os.makedirs(OUT, exist_ok=True); os.makedirs(os.path.join(A, "plates"), exist_ok=True)
hits = glob.glob(os.path.join(A, "shots4x", "f*")); K = 3 if hits else 2; Q = 90
def src(k):
    p = [x for x in hits if os.path.basename(x).startswith(k)]
    p = p or glob.glob(os.path.join(S, k + "-*.png"))
    im = Image.open(p[0]).convert("RGB").resize((1280 * K, 720 * K), Image.LANCZOS)
    if hits and k in ("f01", "f02"):       # the CSV thumbnail is too small to sharpen without making up letters: keep the original pixels
        b = (42, 354, 191, 443); o = Image.open(glob.glob(os.path.join(S, k + "-*.png"))[0]).convert("RGB")
        im.paste(o.resize((1280 * K, 720 * K), Image.LANCZOS).crop([v * K for v in b]), (b[0] * K, b[1] * K))
    return im
def off(a, b, y0, y1, x1=770):
    """scroll distance: where rows y0..y1 of b are found in a (searched on the originals, whole pixels)"""
    A_ = np.asarray(Image.open(glob.glob(os.path.join(S, a + "-*.png"))[0]).convert("L")).astype(np.int32)
    B_ = np.asarray(Image.open(glob.glob(os.path.join(S, b + "-*.png"))[0]).convert("L")).astype(np.int32)
    t = B_[y0:y1, 30:x1]; best = min(range(100, 720 - (y1 - y0)), key=lambda y: np.abs(A_[y:y + y1 - y0, 30:x1] - t).mean())
    return best - y0, float(np.abs(A_[best:best + y1 - y0, 30:x1] - t).mean())
def stitch(name, parts, w=782):
    """parts = [(shot, first row, last row, scroll)]"""
    h = max(l + s for _, _, l, s in parts); im = Image.new("RGB", (w * K, h * K), "white")
    for k, f, l, s in parts: im.paste(src(k).crop((0, f * K, w * K, l * K)), (0, (f + s) * K))
    im.save(os.path.join(OUT, name + ".jpg"), quality=Q, subsampling=0); print(name, w, h)
def fonts():
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    F = os.path.join(A, "fonts")
    f = TTFont(os.path.join(F, "Saira.ttf")); instantiateVariableFont(f, {"wght": 500, "wdth": 100}, inplace=True); f.flavor = "woff2"; f.save(os.path.join(F, "Saira-Medium.woff2"))
    for n in ("SairaSemiCondensed-SemiBold", "SairaSemiCondensed-Bold", "B612Mono-Regular", "B612Mono-Bold"):
        f = TTFont(os.path.join(F, n + ".ttf")); f.flavor = "woff2"; f.save(os.path.join(F, n + ".woff2"))
def plate(name, seed, blur, gain):
    """a defocused macro of the board: mask, traces under it, gold pads, warm window light from the upper left"""
    r = np.random.default_rng(seed); W, HH = 2112, 1188; im = Image.new("RGB", (W, HH), (12, 59, 44)); d = ImageDraw.Draw(im)
    for _ in range(46):
        x, y = r.integers(-200, W), r.integers(-100, HH); w = int(r.choice([10, 14, 22])); p = [(x, y)]
        for _ in range(4):
            L = int(r.integers(80, 420)); dx, dy = [(1, 0), (1, 1), (0, 1), (1, -1)][r.integers(0, 4)]; p.append((p[-1][0] + dx * L, p[-1][1] + dy * L))
        d.line(p, fill=(24, 84, 63), width=w, joint="curve")
    for _ in range(9):
        x, y = r.integers(0, W), r.integers(0, HH); n = int(r.integers(3, 8)); s = int(r.integers(26, 44))
        for i in range(n): d.rectangle((x + i * s * 1.7, y, x + i * s * 1.7 + s, y + s * 2.4), fill=(214, 164, 72))
    for _ in range(5):
        x, y, a = int(r.integers(0, W)), int(r.integers(0, HH)), int(r.integers(120, 260)); d.rectangle((x, y, x + a, y + a), fill=(16, 18, 18))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(blur))).astype(np.float32) / 255
    yy, xx = np.mgrid[0:HH, 0:W]; k = np.exp(-(((xx - 300) / 1150) ** 2 + ((yy - 100) / 760) ** 2))
    a = a * (0.34 + gain * k)[..., None] * np.array([1.06, 1.0, .9]) + k[..., None] * np.array([.055, .04, .015])
    a += r.normal(0, .006, a.shape[:2])[..., None]
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(A, "plates", name + ".jpg"), quality=93, subsampling=0)
def finish():
    r = np.random.default_rng(7); n = r.normal(0, 1, (512, 512)); n = (n - n.mean()) / n.std()
    a = np.clip(np.abs(n) * 5, 0, 18).astype(np.uint8); g = np.where(n > 0, 255, 0).astype(np.uint8)
    Image.fromarray(np.dstack([g, g, g, a]), "RGBA").save(os.path.join(A, "grain.png"), optimize=True)
    yy, xx = np.mgrid[0:270, 0:480]; d = np.hypot((xx - 239.5) / 240, (yy - 134.5) / 135) / 1.414
    v = (np.clip((d - .45) / .55, 0, 1) ** 1.7 * 74).astype(np.uint8); z = np.zeros_like(v)
    Image.fromarray(np.dstack([z + 4, z + 12, z + 9, v]), "RGBA").save(os.path.join(A, "vignette.png"), optimize=True)
if __name__ == "__main__":
    what = sys.argv[1:] or ["fonts", "plates", "finish", "shots"]
    if "fonts" in what: fonts()
    if "plates" in what: os.path.exists(os.path.join(A, "plates", "board.jpg")) or plate("board", 3, 40, 1.05)
    if "finish" in what: finish()
    if "shots" in what:
        s11, e1 = off("f10", "f11", 130, 215); s12, e2 = off("f11", "f12", 110, 290); s23, e3 = off("f22", "f23", 116, 215)
        print("offsets", s11, e1, s12, e2, s23, e3)
        stitch("panel", [("f10", 100, 720, 0), ("f11", 215, 720, s11), ("f12", 315, 720, s11 + s12)])
        stitch("sub", [("f22", 56, 720, 0), ("f23", 215, 720, s23)])
        for k in ("f01", "f02", "f10", "f11", "f13", "f20", "f21", "f22", "f23", "f24", "f25", "f26", "f40", "f50", "f52"):
            src(k).save(os.path.join(OUT, k + ".jpg"), quality=Q, subsampling=0)
