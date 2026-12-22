"""Turns rendered 3D frames into one full-length 1920x1080 clip per shot: moving ranges are placed on the film clock, held poses are repeated.
Run: python film/hf/clips.py finals                                   -> every shot whose files are in assets/3d/src/ (names in NOTES.md)
     python film/hf/clips.py <shot> <folder with 00001.png ...>      -> assets/3d/<shot>.mp4 (+ <shot>-track.json when the folder has one)
     python film/hf/clips.py placeholders                            -> rough clips from the small previews in dl/
seg = (first output frame, first render frame, last render frame); between ranges the last frame holds. mix = (output frame, from, to, length)"""
import glob, json, os, shutil, subprocess, sys, re
import numpy as np
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "assets", "3d"); DL = os.path.join(H, "..", "..", "dl")
SHOTS = {
 "open":   dict(n=150, seg=[(0, 1, 95)], mix=(95, 96, 120, 7)),
 "reveal": dict(n=144, seg=[(0, 1, 58), (84, 85, 138)]),
 "gauge":  dict(n=138, seg=[(0, 3, 3), (2, 3, 36)]),
 "risks":  dict(n=381, seg=[(0, 1, 1), (75, 1, 27), (285, 27, 53)]),
 "two":    dict(n=106, seg=[(0, 1, 1)]),
 "stack":  dict(n=399, seg=[(0, 19, 19), (46, 19, 31), (86, 75, 86), (171, 150, 161), (205, 200, 211), (269, 265, 276), (330, 315, 354)]),
 "end":    dict(n=240, seg=[(0, 1, 70)]),
}
def table(s):
    out = []
    for i in range(s["n"]):
        o, a, b = [q for q in s["seg"] if q[0] <= i][-1]; f = (min(a + i - o, b), None, 0)
        if "mix" in s and i >= s["mix"][0]: o, a, b, L = s["mix"]; f = (a, b, min(1, (i - o + 1) / L))
        out.append(f)
    return out
def build(name, folder, names=None, final=False):
    s = SHOTS[name]; have = names or {int(re.search(r"(\d+)\.png$", p).group(1)): p for p in glob.glob(os.path.join(folder, "*.png"))}
    near = lambda f: have[min(have, key=lambda k: (abs(k - f), k))]; miss = sorted({f for a, b, _ in table(s) for f in (a, b) if f and f not in have})
    if miss: print(name, "frames not in folder, nearest used:", miss[:6], "..." if len(miss) > 6 else "")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "30", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", "11" if final or not names else "22", "-g", "15", "-bf", "0", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", os.path.join(D, name + ".mp4")], stdin=subprocess.PIPE)
    c = {}; last = None
    def load(f):
        q = near(f)
        if q not in c:
            if len(c) > 3: c.pop(next(iter(c)))
            c[q] = np.asarray(Image.open(q).convert("RGB").resize((1920, 1080), Image.LANCZOS))
        return c[q]
    for a, b, m in table(s):
        im = load(a) if m == 0 else load(b) if m == 1 else (load(a) * (1 - m) + load(b) * m).astype(np.uint8)
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
    if name == "open": Image.open(near(120)).convert("RGB").resize((1920, 1080), Image.LANCZOS).save(os.path.join(D, "open-still.jpg"), quality=94)
    t = glob.glob(os.path.join(folder, "*track.json")) if folder else []
    if t: shutil.copy(t[0], os.path.join(D, name + "-track.json"))
    print(name, s["n"], "frames", os.path.getsize(os.path.join(D, name + ".mp4")) // 1024, "KB")
if __name__ == "__main__":
    os.makedirs(D, exist_ok=True)
    if sys.argv[1] == "finals":              # <shot>-<first>-<last>.mp4 moving ranges and <shot>-<frame>.png held stills
        import tempfile
        for k in SHOTS:
            fs = glob.glob(os.path.join(D, "src", k + "-*.mp4")) + glob.glob(os.path.join(D, "src", k + "-*.png")); names = {}
            if not fs: print(k, "no files yet"); continue
            with tempfile.TemporaryDirectory() as t:
                for f in fs:
                    n = [int(x) for x in re.findall(r"-(\d+)", os.path.basename(f))]
                    if f.endswith(".png"): names[n[0]] = f; continue
                    b = os.path.splitext(os.path.basename(f))[0]; subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-vf", "scale=in_color_matrix=bt709", os.path.join(t, b + "_%05d.png")], check=True)
                    got = sorted(glob.glob(os.path.join(t, b + "_*.png")))
                    if len(got) != n[1] - n[0] + 1: print("WARNING", f, "has", len(got), "frames, expected", n[1] - n[0] + 1)
                    for i, p in enumerate(got): names.setdefault(n[0] + i, p)
                build(k, "", names, final=True)
            j = os.path.join(D, "src", k + "-track.json")
            if os.path.exists(j): shutil.copy(j, os.path.join(D, k + "-track.json"))
    elif sys.argv[1] == "placeholders":
        b = os.path.join(DL, "board1"); w = os.path.join(DL, "w2"); g = lambda s, i, f: os.path.join(w, f"frames-{s}-{i:02d}", f"{f:05d}.png")
        P = {"open": {1: f"{b}/open-000.png", 28: f"{b}/open-001.png", 72: f"{b}/open-002.png", 95: f"{b}/open-003.png"},
             "reveal": {1: g("reveal", 0, 1), 24: g("reveal", 1, 24), 40: g("reveal", 2, 40), 58: g("reveal", 3, 70), 112: g("reveal", 4, 112), 138: os.path.join(H, "..", "shots", "f01-issue.png")},
             "gauge": {3: g("gauge", 1, 14), 36: g("gauge", 3, 138)}, "risks": {1: f"{b}/risks-000.png", 27: f"{b}/risks-001.png", 53: f"{b}/risks-002.png"},
             "two": {1: f"{b}/two-000.png"}, "stack": {276: os.path.join(DL, "pre", "stack-276.png")}, "end": {1: f"{b}/end-000.png", 32: f"{b}/end-001.png", 70: f"{b}/end-002.png"}}
        for k, v in P.items(): build(k, "", v)
    else: build(sys.argv[1], sys.argv[2])
