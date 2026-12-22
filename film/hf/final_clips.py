"""Final 3D frames -> film/hf/assets/3d/*.mp4 through the designer's clips.py. usage: python3 film/hf/final_clips.py open risks ..."""
import sys, os, glob, json, subprocess, shutil, tempfile
import numpy as np
from PIL import Image
sys.path.insert(0, "film/hf"); import clips
W3 = "dl/world"; B = "dl/board"; T = "dl/tmpf"; W, H = 1920, 1080
def split(mp4, first, d):
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(d + "/*.png"): os.remove(f)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-threads", "2", "-i", mp4, "-start_number", str(first), "-vf", "scale=in_color_matrix=bt709", d + "/%05d.png"], check=True)
    return {int(os.path.basename(p)[:-4]): p for p in glob.glob(d + "/*.png")}
raw = lambda d: {int(os.path.basename(p)[:-4]): p for p in glob.glob(d + "/0*.png")}
def lay(name, frames, holds, edge):          # frames rendered only left of `edge`: lay them over the nearest later held still, 90 px soft seam
    d = f"{T}/{name}"; os.makedirs(d, exist_ok=True); out = {}
    x = np.arange(W); m = np.clip((edge * W - 6 - x) / 90, 0, 1)[None, :, None].astype(np.float32); hk = sorted(holds); cache = {}
    for f, p in sorted(frames.items()):
        k = next((h for h in hk if h >= f), hk[-1])
        if k not in cache: cache = {k: np.asarray(Image.open(holds[k]).convert("RGB"), np.float32)}
        a = np.asarray(Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS), np.float32)
        q = f"{d}/{f:05d}.png"; Image.fromarray((a * m + cache[k] * (1 - m) + .5).astype(np.uint8)).save(q, compress_level=1); out[f] = q
    return out | holds
S = json.load(open("film/world.blender.json")); st = {s["name"]: s for s in S["scenes"]}
idx = lambda n: {f: f"{W3}/{n}-{i:03d}.png" for i, f in enumerate(st[n]["stills"])}
def stk():                                   # straight from the frame artifacts (dl/world/stk*/00020.png ...), or from a finished clip-stk
    r = {f: p for d in glob.glob(W3 + "/stk[0-9]") for f, p in raw(d).items()}
    if r: assert sorted(r) == sorted(st["stk"]["stills"]), (len(r), "frames of", len(st["stk"]["stills"]))
    return r or idx("stk")
def go(k):
    if k == "open": n = raw("dl/open") | {96: B + "/open-hold-000.png", 120: B + "/open-hold-001.png"}
    if k == "risks": n = raw("dl/risks") | {1: B + "/risks-hold-000.png", 27: B + "/risks-hold-001.png", 53: B + "/risks-hold-002.png"}
    if k == "two": n = {1: B + "/two-hold-000.png"}
    if k == "end": n = split(B + "/end.mp4", 1, T + "/end") | {70: B + "/end-hold-000.png"}
    if k == "reveal": n = split(W3 + "/revA.mp4", 1, T + "/revA") | split(W3 + "/revB.mp4", 85, T + "/revB") | idx("holdrev")
    if k == "gauge": n = lay("gau", idx("gau"), idx("holdgau"), .64)
    if k == "stack": n = lay("stk", stk(), idx("holdstk"), .60); [n.__setitem__(a, n[b]) for a, b in ((75, 31), (150, 86), (200, 161), (265, 211), (315, 276))]
    clips.build(k, "", n, final=True)
for k in sys.argv[1:]: go(k)
