"""4x upscale of screenshots, with a check: the result, shrunk back, must match the original."""
import json, pathlib, sys, time, urllib.request, numpy as np, torch
from PIL import Image
from spandrel import ModelLoader
URL = {"realesr-general-x4v3": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-general-x4v3.pth",
       "RealESRGAN_x4plus": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth"}
k, n = map(int, sys.argv[1:3]); c = json.load(open("film/upscale.json")); files = sorted(pathlib.Path(c["in"]).glob("*.png"))[k::n]
out = pathlib.Path("up"); out.mkdir(exist_ok=True)
for name in c.get("models", [c.get("model")]):
    urllib.request.urlretrieve(URL[name], name + ".pth"); m = ModelLoader().load_from_file(name + ".pth").eval()
    for f in files:
        t = time.time(); im = Image.open(f).convert("RGB"); x = torch.from_numpy(np.asarray(im).copy()).permute(2, 0, 1)[None].float() / 255; H, W = x.shape[2:]
        y = torch.zeros(1, 3, H * 4, W * 4); T, P = 256, 16
        with torch.inference_mode():
            for a in range(0, H, T):
                for b in range(0, W, T):
                    a0, b0, a1, b1 = max(0, a - P), max(0, b - P), min(H, a + T + P), min(W, b + T + P); r = m(x[:, :, a0:a1, b0:b1]).clamp(0, 1)
                    ea, eb = min(H, a + T), min(W, b + T); y[:, :, a * 4:ea * 4, b * 4:eb * 4] = r[:, :, (a - a0) * 4:(ea - a0) * 4, (b - b0) * 4:(eb - b0) * 4]
        big = Image.fromarray((y[0].permute(1, 2, 0).numpy() * 255).round().astype(np.uint8)); back = np.asarray(big.resize(im.size, Image.BOX)).astype(int)
        sub = out / name; sub.mkdir(exist_ok=True); big.save(sub / f.name)
        print(name, f.name, f"mean diff {np.abs(back - np.asarray(im).astype(int)).mean():.2f}/255", f"{time.time() - t:.0f}s", flush=True)
