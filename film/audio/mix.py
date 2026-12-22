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

def loud(x, win=.4):  # loudest window of a clip, dBFS rms
    w = int(win * SR); p = np.r_[0, np.cumsum(np.mean(np.square(x), axis=1))]
    if len(x) <= w: return 10 * np.log10(p[-1] / w + 1e-18)
    return 10 * np.log10(np.max(p[w:] - p[:-w]) / w + 1e-18)

def soft_clip(x, ceil=db(-3)): return np.float32(ceil * np.tanh(x / ceil))

# ---------------- where the voice speaks (pauses over 0.35 s count as gaps) ----------------
CR = 100; tc = np.arange(int(C["duration"] * CR) + 1) / CR  # envelopes are drawn 100 times a second
q = np.array([rms(voice[int(a * SR):int((a + .02) * SR)]) > -42 for a in tc[:-2]])
segs = []
for a in tc[:-2][q]:
    if segs and a - segs[-1][1] < .35: segs[-1][1] = a + .02
    else: segs.append([a, a + .02])
segs = [(float(a), float(b), float(rms(voice[int(a * SR):int(b * SR)]))) for a, b in segs]

def env(points): p = np.array(points, float); return np.interp(tc, p[:, 0], p[:, 1])
def full(curve): return np.interp(np.arange(N) / SR, tc, curve).astype(np.float32)[:, None]

# ---------------- accents (may come within a few dB of the voice) ----------------
def hit():  # the burning hole: low hit, a saturated body that small speakers can play, a hard contact
    y = np.zeros((int(.9 * SR), 2)); add(y, low_hit()[:len(y)], 0)
    body = np.tanh(4 * norm(filt(shape(pitch(imp, 1.0), .6, .002, 1.6), "lowpass", 1400))); add(y, body, 0, .8)
    add(y, norm(shape(pitch(click, .7), .08)), 0, .5); return np.float32(np.tanh(2.2 * norm(room(y, .3, .12))[:int(.9 * SR)]))

def push():  # into the screen: air rising to the cut, then a soft thud
    x = filt(filt(cine, "lowpass", 5000), "highpass", 150); pk = int(np.argmax(uniform_filter1d(np.abs(x).max(1), SR // 10)))
    a = x[max(pk - int(1.0 * SR), 0):pk].copy(); a *= (np.linspace(0, 1, len(a)) ** 2)[:, None]
    y = np.zeros((int(1.6 * SR), 2)); add(y, norm(a), 1.0 - len(a) / SR, .8)
    add(y, norm(filt(shape(pitch(imp, 1.2), .45, .003, 2), "lowpass", 900)), 1.0); add(y, norm(shape(pitch(click, .9), .07)), 1.0, .5)
    return norm(y)

def power_on():  # the green LED: contact and a short rising electric tone
    n = int(.35 * SR); u = np.linspace(0, 1, n)
    y = np.repeat((np.sin(2 * np.pi * np.cumsum(330 + 660 * u ** .5) / SR) * np.minimum(1, u / .08) * (1 - u) ** 1.5)[:, None], 2, 1) * .5
    add(y, norm(shape(pitch(soft, 1.3), .09)), 0); add(y, norm(filt(shape(pitch(key, .8), .1), "lowpass", 1500)), 0, .7); return norm(room(y, .3, .15))

def stack(k):  # exploded layers: each one higher and louder than the last
    r = 1.19 ** k
    y = np.zeros((int(.6 * SR), 2)); add(y, norm(shape(filt(pitch(whoosh, .75 * r), "lowpass", 4500), .3, .06, 1.3)), 0, .5)
    add(y, norm(filt(shape(pitch(key, .6 * r), .16), "lowpass", 3000)), .12); add(y, norm(shape(pitch(soft, .8 * r), .1)), .12, .8)
    return norm(room(y, .3, .15))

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

# accents: (name, time of the impact, clip, seconds the clip starts before it, loudest 400 ms in dBFS)
acc = [("push", t, push(), 1.0, -15.5) for t in E["push"]]
acc += [("relay", e, relay(), 0, -23) for s, e in E["needle"]]
acc += [("layer", t, stack(k), .12, -30.5 + 1.6 * k) for k, t in enumerate(E["layer"])]
acc += [("lid", t, lid(), 0, -22) for t in E["lid"]]
acc += [("part", t, part(), 0, -22) for t in E["part"]]
acc += [("led", t, power_on(), 0, -25) for t in E["led"]]
HIT = hit()

# the rest stays 14 dB under any speech it overlaps: (name, time, clip, peak dBFS)
fx = []
a, b = E["tick_span"]; n = E["tick_count"]
times = np.sort(np.linspace(a, b, n) + rng.uniform(-.07, .07, n)).clip(a, b); times[0] = 0.02
fx += [("drop", float(t), tick(), -15 + rng.uniform(-4, 2)) for t in times]
fx += [("air", t, air(2.4 if k == 0 else 1.6), -24) for k, t in enumerate(E["air"][:1])]
fx += [("click", t, norm(shape(soft, .12)), -22) for t in E["ui_click"]]
fx += [("needle", s, needle(e - s), -18) for s, e in E["needle"]]
own = {round(t, 2) for k in ("lid", "part", "led", "layer", "push") for t in E[k]}
for c in Q:
    t, k, w = c["t"], c["kind"], c["what"]
    if round(t, 2) in own or k == "click" or "needle" in w or "fault glow" in w or "53 prints" in w: continue
    if k == "whoosh": fx.append(("whoosh", max(t - .05, 0), swish(), -27))
    elif k in ("tick", "print") and t < 3: fx.append(("hookprint", t, paper(), -16))
    elif k == "tick": fx.append(("tick", t, paper(), -27 + rng.uniform(-2, 1)))
    elif k == "print": fx.append(("print", t, paper(), -28))
    elif k == "land": fx.append(("land", t, land(), -22))
    elif k == "hit": fx.append(("hit", t, norm(shape(low_hit(), 1.1, .005, 1.5)), -17))

fxbus = np.zeros((N, 2), np.float32)
for name, t, x, level in fx:
    x = np.float32(x * db(level))
    over = [lv for s, e, lv in segs if s < t + min(len(x) / SR, .6) and e > t]
    if over: x *= db(min(0, min(over) - (10 if name == "needle" else 14) - loud(x)))
    add(fxbus, x, t)
for name, t, x, pre, level in acc:
    add(fxbus, soft_clip(x * db(level - loud(x))), t - pre)
for s, e, level in E["hum"]:
    dead = e == "part"; e = E["part"][0] if dead else e
    x = hum(e - s, dead); add(fxbus, np.float32(x * db(level - rms(x))), s)
n_fx = len(fx) + len(acc) + 1; del fx, x

# ---------------- music bed ----------------
M = C["music"]; s, t0, t1 = M["segments"][0]; D = C["duration"]; Z = M["end_at"]; g0 = E["glow"][0]
bed = np.zeros((N, 2), np.float32); add(bed, load(M["file"], "highpass=f=35", s, t1 - t0), t0)
# leveller: even out the track's own quiet bars (2 s window), so the levels below mean what they say
e2 = np.array([np.mean(np.square(bed[int(a * SR):int((a + .1) * SR)]), dtype=np.float64) if a < D else 0 for a in tc])
slow = 10 * np.log10(uniform_filter1d(e2, 200) + 1e-12)
bed *= full(db(np.clip(np.median(slow) - slow, -6, 10) - np.median(slow)))
UNDER, GAP = M.get("under_db", 13.0), M.get("gap_dbfs", -21.0)
curve = np.full(len(tc), GAP); talk = np.zeros(len(tc))
for a, b, lv in segs:  # gentle way down before speech, fast way up after it
    w = env([(0, 0), (a - .22, 0), (a + .02, 1), (b, 1), (b + .1, 0), (D + 1, 0)])
    curve = np.minimum(curve, GAP + w * (lv - UNDER - GAP)); talk = np.maximum(talk, w)
for name, t, x, pre, level in acc:  # the bed steps back for each accent
    curve += env([(0, 0), (t - .22, 0), (t - .04, -5), (t + .12, -5), (t + .35, 0), (D + 1, 0)])
curve += env([(0, 5), (.35, 5), (.6, 0), (D + 1, 0)])
curve += env([(0, 0), (g0 - .22, 0), (g0 - .06, -45), (g0 + 1.15, -45), (g0 + 1.9, 0), (D + 1, 0)])
curve += env([(0, 0), (M["lift_at"], 0), (M["lift_at"] + 2, M["lift_db"]), (D + 1, M["lift_db"])]) * (1 - talk)
curve += env([(0, 0), (Z + .03, 0), (Z + .35, -80), (D + 1, -80)])
dipped = peaking(peaking(bed, 2000, -5, .8), 3400, -2, 1.2)
dipped -= bed; dipped *= full(talk); bed += dipped; del dipped
bed *= full(db(curve)); bed[:480] *= np.linspace(0, 1, 480)[:, None]

# the warm chord, then the final chord that resolves and keeps ringing to the last frame
p0 = M["pad_at"]; u = np.arange(N - int(p0 * SR)) / SR; pad = np.zeros((len(u), 2), np.float32)
for f in M["pad_hz"]:
    for c, det in ((0, -.6), (1, .6)):
        pad[:, c] += sum(np.sin(2 * np.pi * (f + det) * h * u + rng.uniform(0, 6.28)) / h ** 2.2 for h in (1, 2, 3, 4))
pad = filt(pad, "lowpass", 1400) * np.float32(np.interp(u, [0, 2.6, Z - p0, Z - p0 + .25], [0, 1, 1, 0]))[:, None]
add(bed, pad * db(-29 - rms(pad[int(2.6 * SR):int(5 * SR)])) * full(db(-8 * talk))[int(p0 * SR):], p0); del pad
u = np.arange(N - int(Z * SR)) / SR; end = np.zeros((len(u), 2), np.float32)
for k, f in enumerate(M["end_hz"]):
    for c, det in ((0, -.25), (1, .25)):
        end[:, c] += sum(np.sin(2 * np.pi * (f + det) * h * u) / h ** 2 * np.exp(-u * (.2 + .25 * h)) for h in (1, 2, 3, 4)) / (1 + .25 * k)
end *= np.float32(np.minimum(1, u / .012) * np.clip((D - Z - u) / .4, 0, 1))[:, None]
add(bed, end * db(-20 - rms(end[:SR])), Z); del end
add(bed, np.float32(norm(shape(low_hit(), D - Z, .004, 2)) * db(-18)), Z)

# ---------------- master ----------------
bg = bed + fxbus; del bed, fxbus
mix = voice + bg

def measure(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    s = r[r.rindex("Summary:"):]
    return tuple(float(re.search(p, s)[1]) for p in (r"I:\s+(-?[\d.]+)", r"Peak:\s+(-?[\d.]+)", r"LRA:\s+(-?[\d.]+)"))

def momentary(x):  # BS.1770 K-weighted 400 ms loudness every 100 ms
    k = sos(np.array([[1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, .73248077421585],
                      [1, -2, 1, 1, -1.99004745483398, .99007225036621]]), x)
    h = SR // 10
    e = np.array([np.sum(np.mean(np.square(k[a:a + h]), axis=0, dtype=np.float64)) for a in range(0, len(k) - h + 1, h)])
    return -.691 + 10 * np.log10(np.convolve(e, np.ones(4) / 4, "valid") + 1e-12)  # index i = window starting at i/10 s

# the film's arc (dB on the whole mix): quieter through the screens, up for the machine moments and the end
ARC = [(0, -2.5), (2.85, -2.5), (3.05, 0), (3.7, 0), (4.4, -2.5), (9.3, -2.5), (9.6, 0), (10.4, -1.5), (28, -1.5), (29.4, 1), (33.4, 1), (35, -2),
       (49, -2), (51, -3.5), (68, -3.5), (72.5, -1.5), (80, -3), (85, -.5), (93, -.5), (95.5, .5), (102, 1.5), (105.4, 2), (107.4, 2), (D, 2)]
gain = 0.0; depth = 1.0; hit_db = -9.0
for it in range(9):
    g = full(db(env(ARC) * depth))
    pre = mix * g
    add(pre, np.float32(HIT * db(hit_db - loud(HIT))), g0, float(g[int(g0 * SR), 0]))
    pre *= np.float32(db(gain)); del g
    out = None; out, gr = limit(pre, db(-2.0)); del pre
    sf.write("mix.wav", out, SR, subtype="PCM_16"); I, TP, LRA = measure("mix.wav")
    m = momentary(out)
    hook = m[28:36].max(); rest = max(m[:25].max(), m[40:97].max()); delta = hook - rest
    print(f"  pass {it}: {I} LUFS, peak {TP}, LRA {LRA}, hook +{delta:.1f} dB over the rest of the first 10 s", flush=True)
    ok = -15.0 <= I <= -14.5 and LRA >= 4.2 and 4.3 <= delta <= 6
    if ok: break
    if LRA < 4.2: depth = min(depth + .2, 1.8)
    if not 4.3 <= delta <= 6: hit_db = float(np.clip(hit_db + .9 * (5.0 - delta), -20, -2))
    gain += -14.75 - I
sf.write("mix.flac", out, SR, subtype="PCM_16")

# ---------------- report ----------------
print(f"mix.wav {len(out)/SR:.3f} s | {I} LUFS | true peak {TP} dBTP | LRA {LRA} LU | max limiting {gr:.1f} dB | arc x{depth:.1f}, hit {hit_db:.1f} | {n_fx} effects ({'with' if Q else 'WITHOUT'} cues.json)")
marg = [lv - rms(bg[int(a * SR):int(b * SR)]) for a, b, lv in segs if b - a > .3]
W = int(.4 * SR); inw = [(rms(voice[k:k + W]) - rms(bg[k:k + W]), k / SR) for a, b, lv in segs for k in range(int(a * SR), int(b * SR) - W, SR // 10) if not 2.8 < k / SR < 3.7]
allw = [d for d, k in inw]
print(f"voice over music+effects: per phrase median {np.median(marg):.1f} dB, min {min(marg):.1f}; per 400 ms inside phrases median {np.median(allw):.1f}, 5th percentile {np.percentile(allw, 5):.1f}, min {min(allw):.1f}")
print("closest moments (s, dB):", [(round(float(k), 1), round(float(d), 1)) for d, k in sorted(inw)[:8]])
gaps = [(a[1] + .16, b[0] - .25) for a, b in zip(segs, segs[1:]) if b[0] - a[1] > .6 and not 2 < a[1] < 6]
gl = [m[int(a * 10):max(int(b * 10) - 3, int(a * 10) + 1)].max() for a, b in gaps]
print(f"gaps: momentary median {np.median(gl):.1f} LUFS, quietest {min(gl):.1f} at {gaps[int(np.argmin(gl))][0]:.1f} s | start 0.0 s {m[0]:.1f} LUFS | 9.5 s {m[94]:.1f}")
pk = lambda t: m[max(int(t * 10) - 3, 0):int(t * 10) + 2].max()
print("peaks (momentary LUFS): " + ", ".join(f"{n} {t:.1f}s {pk(t):.1f}" for n, t in [("hit", g0 + .1)] + [(n, t) for n, t, x, p, l in acc]))
print("last 2.2 s: " + " ".join(f"{t}s {m[int(t * 10)]:.1f}" for t in (112.2, 112.8, 113.4, 113.8)) + f" | last 0.1 s rms {rms(out[-SR // 10:]):.0f} dBFS")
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
