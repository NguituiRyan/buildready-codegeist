"""Local Kokoro af_heart, one trimmed wav per line. py -3.12 voice.py [ids]"""
import json, os, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
H = os.path.expanduser("~/.cache/hyperframes/tts"); K = Kokoro(H + "/models/kokoro-v1.0.onnx", H + "/voices/voices-v1.0.bin")
J = json.load(open("lines.json", encoding="utf8")); only = sys.argv[1:]; tot = 0
for i, text, say in J["lines"]:
    if only and i not in only: continue
    ph = K.tokenizer.phonemize(say or text, "en-us"); print(i, ph)
    a, sr = K.create(ph, voice="af_heart", speed=J["speed"], is_phonemes=True); a = np.asarray(a, np.float32)
    L = np.where(np.abs(a) > .008)[0]; a = a[max(0, L[0] - int(.02 * sr)):L[-1] + int(.12 * sr)]; n = int(.03 * sr); a[-n:] *= np.linspace(1, 0, n)
    sf.write(f"voice/{i}.wav", a, sr); print("   ", round(len(a) / sr, 2)); tot += len(a) / sr
print("speech", round(tot, 1))
