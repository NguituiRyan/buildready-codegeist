"""BuildReady film sound: voice + music bed + effects -> mix.wav, subtitles.srt, report.
py -3.12 film/audio/mix.py      (timings: clock.json; cues.json, if present, overrides event times)"""
import json, os, re, subprocess, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly, fftconvolve
from scipy.ndimage import minimum_filter1d, uniform_filter1d

H = os.path.dirname(os.path.abspath(__file__)); os.chdir(H)
C = json.load(open("clock.json", encoding="utf8")); SR = 48000; N = int(round(C["duration"] * SR))
rng = np.random.default_rng(7)
db = lambda x: 10 ** (x / 20)
rms = lambda x: 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)

def load(path, af=None, ss=0, dur=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(ss)] + (["-t", str(dur)] if dur else []) + ["-i", path] + (["-af", af] if af else []) + ["-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()

def sos(s, x):  # a few seconds at a time, so no full-length float64 copy
    y = np.empty_like(x, np.float32); z = np.zeros((len(s), 2) + x.shape[1:])
    for a in range(0, len(x), 5 * SR): y[a:a + 5 * SR], z = sosfilt(s, x[a:a + 5 * SR], axis=0, zi=z)
    return y

def filt(x, kind, f, order=2): return sos(butter(order, f, kind, fs=SR, output="sos"), x)

def peaking(x, f, gain, q):
    A = 10 ** (gain / 40); w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + al * A, -2 * c, 1 - al * A]); a = np.array([1 + al / A, -2 * c, 1 - al / A])
    return sos(np.r_[b / a[0], a / a[0]][None], x)

def add(bus, x, t, gain=1.0):
    i = int(round(t * SR)); j = max(i, 0); k = min(i + len(x), len(bus))
    if k > j: bus[j:k] += x[j - i:k - i] * gain

# ---------------- voice ----------------
CHAIN = ("highpass=f=80:poles=2,acompressor=threshold=-22dB:ratio=2.2:attack=8:release=160:knee=4,"
         "equalizer=f=3600:t=q:w=1.0:g=2")
VOICE_DB = -18.0
voice = np.zeros((N, 2), np.float32); spans = []
for i, t in sorted(C["voice"].items(), key=lambda kv: kv[1]):
    v = load(f"voice/{i}.wav", CHAIN)
    act = v[np.abs(v[:, 0]) > db(-40) * np.abs(v).max()]
    v *= db(VOICE_DB - rms(act))
    add(voice, v, t); spans.append((i, t, t + len(v) / SR, rms(v)))

def limit(x, ceil):  # 4x-oversampled peaks, 5 s at a time to stay small
    g = np.ones(len(x), np.float32); step = 5 * SR
    for a in range(0, len(x), step):
        lo = max(a - 64, 0); n = min(step, len(x) - a)
        up = np.abs(resample_poly(x[lo:a + n + 64], 4, 1, axis=0)).max(1)
        tp = up[(a - lo) * 4:(a - lo + n) * 4].reshape(-1, 4).max(1)
        g[a:a + n] = np.minimum(1, ceil / (tp + 1e-12))
    w = int(.006 * SR); g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1), w)
    x *= g[:, None]; return x, -20 * np.log10(g.min())

voice = limit(voice, db(-6))[0]

# ---------------- effects ----------------
def sfx(name):
    x = load(os.path.join(os.path.expanduser(C["sfx_dir"]), name + ".mp3"))
    m = np.abs(x).max(1); on = np.argmax(m > 0.08 * m.max())
    x = x[max(on - 96, 0):]; return x / np.abs(x).max()

def pitch(x, r):  # r > 1 = higher and shorter
    n = int(len(x) / r); p = np.arange(n) * r
    return np.stack([np.interp(p, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)

def shape(x, dur, attack=0.001, power=2.0):
    x = x[:int(dur * SR)].copy(); n = len(x); a = max(int(attack * SR), 1)
    x[:a] *= np.linspace(0, 1, a)[:, None]; x *= (np.linspace(1, 0, n) ** power)[:, None]; return x

def room(x, sec=0.35, wet=0.18):
    n = int(sec * SR); ir = rng.standard_normal((n, 2)) * np.exp(-np.linspace(0, 7, n))[:, None]
    ir = filt(ir, "lowpass", 5000); ir /= np.sqrt((ir ** 2).sum(0))
    y = np.zeros((len(x) + n - 1, 2)); y[:len(x)] = x
    for c in (0, 1): y[:, c] += wet * fftconvolve(x[:, c], ir[:, c])
    return y

def pan(x, p): return x * np.array([min(1, 1 - p), min(1, 1 + p)])
def norm(x): return x / (np.abs(x).max() + 1e-9)

click, soft, key, whoosh, imp = (sfx(n) for n in ("click", "click-soft", "key-press", "whoosh-short", "impact-bass-1"))
cine = sfx("whoosh-cinematic")

def tick():
    src = (click, soft, key)[rng.integers(3)]
    x = filt(shape(pitch(src, rng.uniform(1.25, 2.3)), rng.uniform(.035, .07)), "highpass", rng.uniform(900, 2200))
    return pan(room(norm(x), .18, .12), rng.uniform(-.6, .6))

def hum(dur, dead):  # faint electric hum: 50 Hz mains and its buzz
    u = np.arange(int(dur * SR)) / SR
    x = sum(a * np.sin(2 * np.pi * f * u + p) for f, a, p in ((50, .5, 0), (100, 1, 1), (150, .7, 2), (250, .4, .5), (350, .25, 1.7), (450, .15, .3), (750, .06, 2.2)))
    x = x * (1 + .25 * np.sin(2 * np.pi * 100 * u)) + .12 * filt(rng.standard_normal(len(u)), "bandpass", [900, 2600]) * np.abs(np.sin(2 * np.pi * 50 * u)) ** 8
    env = np.minimum(1, u / .12) * np.minimum(1, (dur - u) / (.004 if dead else .25))
    return np.repeat((x * env)[:, None], 2, 1)

def low_hit():
    x = filt(pitch(imp, .72), "lowpass", 320, 4); return norm(room(shape(x, 2.2, .03, 1.6), .7, .25))

def air(dur, hi=2600):
    x = filt(filt(cine, "lowpass", hi), "highpass", 220)
    m = uniform_filter1d(np.abs(x).max(1), SR // 10); pk = int(np.argmax(m)); n = int(dur * SR)
    s = max(pk - n // 2, 0); x = x[s:s + n]; return norm(x * np.hanning(len(x))[:, None] ** 1.3)

def needle(dur):  # rising sweep: air pitched up, a thin rising tone, ticks climbing as the needle swings
    n = int(dur * SR); u = np.linspace(0, 1, n)
    src_ = norm(filt(filt(cine, "highpass", 300), "lowpass", 5000)); pos = int(np.argmax(uniform_filter1d(np.abs(src_).max(1), SR // 10)))
    p = max(pos - SR // 2, 0) + np.cumsum(.6 + 1.9 * u)
    x = np.stack([np.interp(p, np.arange(len(src_)), src_[:, c]) for c in (0, 1)], 1)
    x = norm(x) * .7 + .35 * np.sin(2 * np.pi * np.cumsum(240 * 4 ** u) / SR)[:, None]
    x *= ((.2 + .8 * u ** 1.5) * np.minimum(1, u / .03) * np.minimum(1, (1 - u) / .05))[:, None]
    y = np.zeros((n + int(.2 * SR), 2)); add(y, norm(x), 0, .75)
    for k, t in enumerate(np.linspace(.03, dur - .07, 11)):
        add(y, norm(filt(shape(pitch(key, 1.6 + .14 * k), .022), "highpass", 2000)), t, .35 + .04 * k)
    return norm(y)

def relay():  # clack: contact, armature, a little body
    y = np.zeros((int(.35 * SR), 2)); add(y, norm(shape(pitch(click, .75), .09)), 0)
    add(y, norm(filt(shape(pitch(key, .6), .14), "lowpass", 2200)), .022, .9)
    add(y, norm(filt(shape(pitch(imp, 1.6), .12, .002, 2), "lowpass", 500)), 0, .7); return norm(room(y, .2, .15))

def layer(i):
    y = np.zeros((int(.7 * SR), 2))
    add(y, norm(shape(filt(pitch(whoosh, .8 + .05 * i), "lowpass", 3200), .45, .08, 1.3)), 0, .7)
    add(y, norm(shape(filt(pitch(soft, .75 + .09 * i), "lowpass", 4000), .09)), .22, .8); return norm(room(y, .3, .15))

def lid():
    y = np.zeros((int(1.0 * SR), 2)); add(y, norm(filt(shape(pitch(imp, .9), .6, .004, 2.5), "lowpass", 420, 4)), 0)
    add(y, norm(filt(shape(pitch(key, .55), .14), "lowpass", 1500)), 0, .55)
    add(y, norm(shape(pitch(click, 1.0), .07)), .085, .5); return norm(room(y, .35, .15))

def part():
    y = np.zeros((int(.5 * SR), 2)); add(y, norm(shape(pitch(soft, 1.15), .08)), 0)
    add(y, norm(filt(shape(pitch(key, .65), .12), "lowpass", 900)), 0, .8); return norm(room(y, .25, .14))

def led(): return norm(room(shape(filt(pitch(soft, 1.6), "highpass", 1200), .05), .4, .2))

def paper(): return norm(filt(shape(pitch(key, 1.9), .045), "highpass", 2600))
def land(): return norm(room(filt(shape(pitch(soft, .95), .08), "lowpass", 3500), .18, .12))
def swish(): return norm(air(.7, 2200))

# cues.json (the picture): [{"t", "kind": hit|print|click|whoosh|tick|land, "what"}]. Without it, clock.json events alone.
E = dict(C["events"]); Q = []
if os.path.exists("cues.json"):
    Q = json.load(open("cues.json", encoding="utf8"))
    def at(word): return [c["t"] for c in Q if word in c["what"]]
    if at("needle settles"): E["needle"] = [[E["needle"][0][0], at("needle settles")[0]]]
    for key_, word in (("lid", "lid shuts"), ("part", "BME280 seats"), ("led", "LED turns green")):
        if at(word): E[key_] = at(word)
    layers = [c["t"] for c in Q if re.match(r"layer \d", c["what"])]
    if layers: E["layer"] = layers
    E["ui_click"] = [c["t"] for c in Q if c["kind"] == "click"]

# (name, time, clip, peak dBFS before mastering)
fx = []
a, b = E["tick_span"]; n = E["tick_count"]
times = np.sort(np.linspace(a, b, n) + rng.uniform(-.07, .07, n)).clip(a, b)
fx += [("drop", float(t), tick(), -17 + rng.uniform(-4, 2)) for t in times]
fx += [("glow", t, low_hit(), -8) for t in E["glow"]]
fx += [("air", t, air(2.4 if k == 0 else 1.6), -26 if k == 0 else -33) for k, t in enumerate(E["air"])]
fx += [("click", t, norm(shape(soft, .12)), -24) for t in E["ui_click"]]
for s, e in E["needle"]:
    fx += [("needle", s, needle(e - s), -22), ("relay", e, relay(), -11)]
fx += [("layer", t, layer(k), -21) for k, t in enumerate(E["layer"])]
fx += [("lid", t, lid(), -12) for t in E["lid"]]
fx += [("part", t, part(), -15) for t in E["part"]]
fx += [("led", t, led(), -22) for t in E["led"]]
own = {round(t, 2) for k in ("lid", "part", "led", "layer") for t in E[k]}  # cues already voiced above
for c in Q:
    t, k, w = c["t"], c["kind"], c["what"]
    if round(t, 2) in own or k == "click" or "needle" in w or "fault glow" in w or "53 prints" in w: continue
    if k == "whoosh": fx.append(("whoosh", max(t - .05, 0), swish(), -33))
    elif k == "tick": fx.append(("tick", t, paper(), -30 + rng.uniform(-2, 1)))
    elif k == "print": fx.append(("print", t, paper(), -32))
    elif k == "land": fx.append(("land", t, land(), -25))
    elif k == "hit": fx.append(("hit", t, norm(shape(low_hit(), 1.1, .005, 1.5)), -20))
HUM = []
for s, e, level in E["hum"]:
    dead = e == "part"; e = E["part"][0] if dead else e
    x = hum(e - s, dead); HUM.append((s, x * db(level - rms(x))))

def loud(x, win=.4):  # loudest window of a clip, dBFS rms
    w = int(win * SR); p = np.r_[0, np.cumsum(np.mean(np.square(x), axis=1))]
    if len(x) <= w: return 10 * np.log10(p[-1] / w + 1e-18)
    return 10 * np.log10(np.max(p[w:] - p[:-w]) / w + 1e-18)

# the glow is the strongest effect: everything else stays at least 3 dB below it
fxbus = np.zeros((N, 2), np.float32); placed = []
fx = [(name, t, x.astype(np.float32), level) for name, t, x, level in fx]
top = max(loud(x * db(level)) for name, t, x, level in fx if name == "glow")
for name, t, x, level in fx:
    x = x * db(level)
    if name != "glow": x = x * db(min(0, top - 3 - loud(x)))
    add(fxbus, x, t); placed.append((name, t, x))
for s, x in HUM: add(fxbus, x, s)
del fx, x, times
HUM = [(s, x.astype(np.float32)) for s, x in HUM]

# ---------------- music bed ----------------
M = C["music"]; bed = np.zeros((N, 2), np.float32); XF = M.get("xfade", 1.2)
for k, (s, t0, t1) in enumerate(M["segments"]):  # [source second, timeline start, timeline end]
    lead = XF / 2 if k else 0; tail = XF / 2 if k < len(M["segments"]) - 1 else 0
    x = load(M["file"], "highpass=f=35", s - lead, t1 - t0 + lead + tail)
    for n_, end in ((int(2 * lead * SR), 0), (int(2 * tail * SR), 1)):
        if n_:
            r = np.sin(np.linspace(0, np.pi / 2, n_))[:, None]
            if end: x[-n_:] *= r[::-1]
            else: x[:n_] *= r
    add(bed, x, t0 - lead)
t = np.arange(N, dtype=np.float32) / SR

def ramp(points):  # [(time, dB)] with smooth steps
    p = np.array(points, float); return db(uniform_filter1d(np.interp(t, p[:, 0], p[:, 1]).astype(np.float32), int(.15 * SR)))

# ducking: under each line the bed sits DUCK dB below that line, and comes up in the gaps
DUCK, GAP = 16.0, -26.0  # GAP = bed level (dBFS rms) between lines
bed *= db(GAP - rms(bed))
gain_db = np.zeros(N, np.float32); talk = np.zeros(N, np.float32)
groups = []
for i, s, e, lv in spans:
    if groups and s - groups[-1][1] < 1.0: groups[-1][1] = e; groups[-1][2].append((s, e, lv))
    else: groups.append([s, e, [(s, e, lv)]])
for i, s, e, lv in spans:
    seg = bed[int(s * SR):int(e * SR)]
    g = min(lv - DUCK - rms(seg), 8.0)
    w = np.interp(t, [s - .45, s - .05, e + .1, e + .75], [0, 1, 1, 0]); up = w > talk; gain_db[up] = g * w[up]; np.maximum(talk, w, out=talk); del w, up
for s, e, items in groups:  # no pumping in short gaps
    hold = np.interp(t, [s - .05, s, e, e + .05], [0, 1, 1, 0]) > .5
    g = float(np.mean([min(lv - DUCK - rms(bed[int(a * SR):int(b * SR)]), 8) for a, b, lv in items]))
    gap = hold & (talk < 1); gain_db[gap] = np.minimum(gain_db[gap], g); talk[gap] = 1
gain_db = uniform_filter1d(gain_db, int(.12 * SR)); talk = uniform_filter1d(talk, int(.12 * SR))
dipped = peaking(peaking(bed, 2000, -5, .8), 3400, -2, 1.2)
dipped -= bed; dipped *= talk[:, None]; bed += dipped; del dipped
bed *= db(gain_db)[:, None]; del gain_db
g0 = E["glow"][0]; D = C["duration"]
bed *= db(np.interp(t, [0, g0 - .2, g0 - .03, g0 + .42, g0 + .7, g0 + 1.9, D], [0, 0, -45, -45, -12, 0, 0]))[:, None]
L = M.get("lift_at", 106.4)
bed *= (ramp([(0, 0), (L, 0), (L + 2, M.get("lift_db", 3)), (D, M.get("lift_db", 3))]) ** (1 - talk))[:, None]
Z = M["end_at"]  # a downbeat: the track stops there and a final chord resolves and rings out
bed *= np.interp(t, [0, .6, Z + .05, Z + .4, D], [0, 1, 1, 0, 0])[:, None]

if "pad_at" in M:  # the warm lift: a soft open chord (A-E-B-E, no third, sits with the track's A minor), synthesized here
    p0 = M["pad_at"]; u = t[int(p0 * SR):] - p0; pad = np.zeros((len(u), 2))
    for f in M["pad_hz"]:
        for c, det in ((0, -.6), (1, .6)):
            pad[:, c] += sum(np.sin(2 * np.pi * (f + det) * h * u + rng.uniform(0, 6.28)) / h ** 2.2 for h in (1, 2, 3, 4))
    pad = filt(pad, "lowpass", 1400) * np.interp(u, [0, 2.6, Z - p0, Z - p0 + .25], [0, 1, 1, 0])[:, None]
    add(bed, pad * db(-31 - rms(pad[int(2.6 * SR):int(5 * SR)])) * db(-9 * talk[int(p0 * SR):][:len(pad)])[:, None], p0)

u = t[int(Z * SR):] - Z; end = np.zeros((len(u), 2))
for k, f in enumerate(M["end_hz"]):
    for c, det in ((0, -.25), (1, .25)):
        end[:, c] += sum(np.sin(2 * np.pi * (f + det) * h * u) / h ** 2 * np.exp(-u * (1.1 + .5 * h)) for h in (1, 2, 3, 4)) / (1 + .25 * k)
end *= (np.minimum(1, u / .012) * np.minimum(1, (D - Z - u) / .25).clip(0))[:, None]
add(bed, end * db(-20 - rms(end[:int(.4 * SR)])), Z)
add(bed, norm(shape(low_hit(), D - Z, .004, 2)) * db(-17), Z)

# ---------------- the voice stays 12 dB above everything while it speaks (400 ms windows) ----------------
W, HOP = int(.4 * SR), int(.1 * SR)
def windows(x, y=None):  # 400 ms window levels of x (+ y), summed 100 ms at a time
    e = np.array([np.mean(np.square(x[a:a + HOP] + (0 if y is None else y[a:a + HOP])), dtype=np.float64) for a in range(0, len(x) - HOP + 1, HOP)])
    return 10 * np.log10(np.convolve(e, np.ones(W // HOP) / (W // HOP), "valid") + 1e-18)
vw = windows(voice); speaking = vw >= -28; need = np.zeros(len(vw))
ow = windows(bed, fxbus); need[speaking] = np.minimum(0, vw[speaking] - 12.3 - ow[speaking])
centre = np.arange(len(vw)) * HOP + W // 2
g_ = np.interp(np.arange(N), centre, minimum_filter1d(need, 3)).astype(np.float32)
guard = db(uniform_filter1d(g_, HOP)).astype(np.float32)[:, None]; del g_
bed *= guard; fxbus *= guard
for _ in range(2):
    ow = windows(bed, fxbus); excess = np.where(speaking, np.minimum(0, vw - 12.05 - ow), 0)
    if excess.min() > -.01: break
    guard2 = db(uniform_filter1d(np.interp(np.arange(N), centre, minimum_filter1d(excess, 5)).astype(np.float32), HOP))[:, None]
    bed *= guard2; fxbus *= guard2; guard *= guard2

# ---------------- master ----------------
bed += fxbus; del fxbus, t, talk  # bed is now everything but the voice
mix = voice + bed

def measure(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    s = r[r.rindex("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+)", s)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", s)[1])

gain = 0.0
for it in range(4):
    out = None; out, gr = limit(mix * np.float32(db(gain)), db(-1.5))
    sf.write("mix.wav", out, SR, subtype="PCM_16"); I, TP = measure("mix.wav")
    if abs(I + 15) < .15: break
    gain += -15 - I
big = os.path.getsize("mix.wav") > 20e6
if big: sf.write("mix.flac", out, SR, subtype="PCM_16")

del mix
# ---------------- report ----------------
print(f"mix.wav {len(out)/SR:.3f} s, {I} LUFS integrated, true peak {TP} dBTP, max limiting {gr:.1f} dB" + (", mix.flac written" if big else ""))
print("line  start   end   voice above everything dB")
dist = []
for i, s, e, lv in spans:
    d = rms(voice[int(s * SR):int(e * SR)]) - rms(bed[int(s * SR):int(e * SR)]); dist.append(d)
    print(f"{i:4} {s:6.2f} {e:6.2f}   {d:5.1f}")
print(f"mean {np.mean(dist):.1f} dB (min {min(dist):.1f}, max {max(dist):.1f})")
ow = windows(bed); d_ = (vw - ow)[speaking]
print(f"voice above music+effects+hum while speaking (400 ms windows): min {d_.min():.1f} dB, median {np.median(d_):.1f} dB")
print(f"guard turned everything down at most {-20*np.log10(guard.min()):.1f} dB")
after = {}
for name, t0, x in placed:
    i0 = int(t0 * SR); y = x[:N - i0] * guard[i0:i0 + len(x)]; after.setdefault(name, []).append((loud(y), round(t0, 2)))
print(f"{len(placed)} effects ({'with' if Q else 'WITHOUT'} cues.json); loudest 400 ms of each kind, dBFS before mastering:",
      ", ".join(f"{k} {max(v)[0]:.1f}@{max(v)[1]}" for k, v in sorted(after.items(), key=lambda kv: -max(kv[1])[0])[:7]))
for s, x in HUM: print(f"hum {s}-{s + len(x) / SR:.2f} s")
F = lambda a, b: rms(out[int(a * SR):int(b * SR)])
print("finished mix rms: before glow %.1f, glow %.1f | ending: %s" % (F(2.6, 3.0), F(3.1, 3.5), " ".join("%.0f" % F(a, a + .3) for a in (111.5, 111.8, 112.15, 112.6, 113.1, 113.6, 114.1))))
import ctypes
from ctypes import wintypes
class PMC(ctypes.Structure): _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in "peak ws a b c d e f".split()]
k32 = ctypes.windll.kernel32; k32.GetCurrentProcess.restype = wintypes.HANDLE
ps = ctypes.windll.psapi.GetProcessMemoryInfo; ps.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
p_ = PMC(); p_.cb = ctypes.sizeof(p_); ps(k32.GetCurrentProcess(), ctypes.byref(p_), p_.cb); print(f"peak memory {p_.peak / 1e6:.0f} MB (python)")

# ---------------- subtitles ----------------
text = {l[0]: l[1] for l in json.load(open("lines.json", encoding="utf8"))["lines"]}

def silences(i):
    x, sr = sf.read(f"voice/{i}.wav"); h = int(.01 * sr)
    q = np.array([rms(x[k:k + h]) < -38 for k in range(0, len(x), h)]); out_ = []; k = 0
    while k < len(q):
        if q[k]:
            j = k
            while j < len(q) and q[j]: j += 1
            if j - k >= 9 and k > 10 and j < len(q) - 10: out_.append((k * .01, j * .01))
            k = j
        else: k += 1
    return out_

def split(s, limit_=84):
    if len(s) <= limit_: return [s]
    cands = [m.end() for m in re.finditer(r"[,.:;] ", s)]
    cands = [c for c in cands if 25 <= c <= len(s) - 20] or [m.end() for m in re.finditer(" ", s)]
    parts = int(np.ceil(len(s) / limit_)); target = len(s) / parts
    c = min(cands, key=lambda c: abs(c - target) + (0 if c <= limit_ else 1000))
    return [s[:c].strip()] + split(s[c:].strip(), limit_)

def wrap(s):
    if len(s) <= 42: return s
    w = s.split(); opts = []
    for k in range(1, len(w)):
        a_, b_ = " ".join(w[:k]), " ".join(w[k:])
        opts.append((max(len(a_), len(b_)) > 42, max(len(a_), len(b_)) - (8 if a_[-1] in ",.:;" else 0), a_ + "\n" + b_))
    return min(opts)[2]

cues = []
for n_, (i, s, e, _) in enumerate(spans):
    parts = split(text[i]); sil = silences(i); bounds = [s]; ends = []; done = 0
    for p in parts[:-1]:
        done += len(p) + 1; guess = (e - s) * done / len(text[i])
        best = min(sil, key=lambda q: abs((q[0] + q[1]) / 2 - guess) - .8 * (q[1] - q[0]), default=(guess, guess))
        ends.append(s + best[0] + .08); bounds.append(s + max(best[1] - .06, best[0] + .1))
    nxt = spans[n_ + 1][1] if n_ + 1 < len(spans) else C["duration"]
    ends.append(min(e + .35, nxt - .08))
    cues += [(a_, b_, wrap(p)) for a_, b_, p in zip(bounds, ends, parts)]

def ts(x):
    ms = int(round(x * 1000)); return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"
open("subtitles.srt", "w", encoding="utf8", newline="\n").write("".join(f"{k}\n{ts(a_)} --> {ts(b_)}\n{p}\n\n" for k, (a_, b_, p) in enumerate(cues, 1)))
print("subtitles.srt:", len(cues), "cues, longest line", max(len(l) for c in cues for l in c[2].split("\n")),
      "| max lines", max(c[2].count("\n") + 1 for c in cues), "| overlaps", sum(cues[k][1] > cues[k + 1][0] for k in range(len(cues) - 1)))
