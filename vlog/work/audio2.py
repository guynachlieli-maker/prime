import numpy as np, soundfile as sf, json, os, subprocess
from scipy import signal
W = "/workspace/prime/vlog/work/"
SR = 48000
tl = json.load(open(W + "timeline2.json"))
N = int((tl["total"] + 1.0) * SR)
rng = np.random.default_rng(11)


def put(buf, x, t, g=1.0):
    i = int(round(t * SR))
    if i < 0: x = x[-i:]; i = 0
    e = min(len(buf), i + len(x))
    if e > i: buf[i:e] += x[:e - i] * g


# ================= music =================
BPM = 120; beat = 60 / BPM; bar = 4 * beat
def kick():
    n = int(.28 * SR); t = np.arange(n) / SR; f = 45 + 110 * np.exp(-t * 28); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 11)
def clap():
    n = int(.2 * SR); x = rng.standard_normal(n); b, a = signal.butter(2, [1200, 5500], 'band', fs=SR); return signal.lfilter(b, a, x) * np.exp(-np.arange(n) / SR * 28) * .6
def hat(o=False, g=.25):
    n = int((.18 if o else .05) * SR); x = rng.standard_normal(n); b, a = signal.butter(2, 7000, 'high', fs=SR); return signal.lfilter(b, a, x) * np.exp(-np.arange(n) / SR * (22 if o else 70)) * g
def snare16():
    n = int(.09 * SR); x = rng.standard_normal(n); b, a = signal.butter(2, [900, 6000], 'band', fs=SR); return signal.lfilter(b, a, x) * np.exp(-np.arange(n) / SR * 45) * .55
def note(f, d, kind="pl"):
    n = int(d * SR); t = np.arange(n) / SR
    if kind == "bass":
        x = signal.sawtooth(2 * np.pi * f * t) * .6 + np.sin(2 * np.pi * f * t); b, a = signal.butter(2, 450, 'low', fs=SR); x = signal.lfilter(b, a, x); return x * np.exp(-t * 7) * np.minimum(1, t / .004)
    x = np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * 2 * f * t) + .2 * signal.square(2 * np.pi * f * t); return x * np.exp(-t * 9) * np.minimum(1, t / .003) * .5
mf = lambda m: 440 * 2 ** ((m - 69) / 12)
progs = [[(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 52, 55]), (55, [55, 59, 62])],
         [(48, [48, 52, 55]), (55, [55, 59, 62]), (57, [57, 60, 64]), (53, [53, 57, 60])]]
ml = tl["music"]
def level_at(t):
    lv, idx = ml[0][1], 0
    for k, (ts, l) in enumerate(ml):
        if t >= ts - 0.01: lv, idx = l, k
    return lv, idx
M = np.zeros(N)
bars = int(tl["total"] / bar) + 2
for b in range(bars):
    t0 = b * bar; L, idx = level_at(t0); prog = progs[(idx // 2) % 2]; root, ch = prog[b % 4]
    for k in range(4):
        tb = t0 + k * beat
        if L in (3, 4, 6, 7) or (L == 5 and k % 2 == 0): put(M, kick(), tb, 1.0 if L != 5 else .55)
        if L in (3, 4, 6, 7) and k in (1, 3): put(M, clap(), tb, 1.0)
        if L in (3, 4, 6, 7):
            put(M, hat(), tb, .9); put(M, hat(k % 2 == 1), tb + beat / 2, .8)
            if L in (4, 6, 7):
                for q16 in (.25, .75): put(M, hat(False, .15), tb + q16 * beat, .8)
        if L >= 3:
            put(M, note(mf(root - 12), beat / 2 * .9, "bass"), tb, .9)
            if L in (3, 4, 6, 7): put(M, note(mf(root - 12 + (12 if k % 2 else 0)), beat / 2 * .9, "bass"), tb + beat / 2, .7)
        if L >= 3:
            for j, m in enumerate(ch + [ch[1] + 12]):
                put(M, note(mf(m + 12 + (12 if L == 5 else 0)), beat / 4, "pl"), tb + j * beat / 4 + (beat / 2 if k % 2 else 0), .35 if L != 5 else .28)
    # fill on last beat before a section change
    nL, nidx = level_at(t0 + bar + .01)
    if nidx != idx or (L in (6, 7) and b % 4 == 3):
        for j in range(8): put(M, snare16(), t0 + 3 * beat + j * beat / 8, .5 + j * .07)
M /= np.max(np.abs(M)) + 1e-9; M *= 0.55


# ================= sfx =================
def whoosh(d=.45):
    n = int(d * SR); x = rng.standard_normal(n); t = np.arange(n) / SR
    b, a = signal.butter(2, [400, 4500], 'band', fs=SR); x = signal.lfilter(b, a, x)
    return x * np.sin(np.pi * np.clip(t / d, 0, 1) ** 1.8) ** 2 * .9
def pop():
    n = int(.09 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * np.cumsum(500 + 900 * (t / .09)) / SR) * np.exp(-t * 45) * .9
def ding():
    n = int(.6 * SR); t = np.arange(n) / SR; return (np.sin(2 * np.pi * 1318 * t) + .4 * np.sin(2 * np.pi * 1975 * t)) * np.exp(-t * 7) * .5
def boom():
    n = int(1.0 * SR); t = np.arange(n) / SR; return (np.sin(2 * np.pi * (40 + 60 * np.exp(-t * 12)) * t) * np.exp(-t * 4.5) * 1.1 + signal.lfilter(*signal.butter(2, 800, 'low', fs=SR), rng.standard_normal(n)) * np.exp(-t * 20) * .4)
def click():
    n = int(.12 * SR); t = np.arange(n) / SR; return (rng.standard_normal(n) * np.exp(-t * 220) + np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 120) * .5) * .6
def scratch():
    n = int(.4 * SR); t = np.arange(n) / SR; f = 1800 - 1500 * (t / .4); x = signal.sawtooth(2 * np.pi * np.cumsum(f) / SR) * .5 + rng.standard_normal(n) * .3
    b, a = signal.butter(2, [500, 5000], 'band', fs=SR); return signal.lfilter(b, a, x) * np.sin(np.pi * np.clip(t / .4, 0, 1)) ** .5 * .7
def hit():
    n = int(.3 * SR); t = np.arange(n) / SR; return (np.sin(2 * np.pi * (70 + 120 * np.exp(-t * 40)) * t) * np.exp(-t * 14) + rng.standard_normal(n) * np.exp(-t * 90) * .4) * .9
def riser(d=1.5):
    n = int(d * SR); t = np.arange(n) / SR; x = rng.standard_normal(n); out = np.zeros(n)
    for fc in (600, 1500, 3000):
        b, a = signal.butter(2, [fc * .8, fc * 1.3], 'band', fs=SR); out += signal.lfilter(b, a, x)
    return out * (t / d) ** 2.2 * .5 + np.sin(2 * np.pi * np.cumsum(200 + 1600 * (t / d) ** 2) / SR) * (t / d) ** 2 * .25
def tada():
    out = np.zeros(int(.9 * SR))
    for i, m in enumerate((72, 76, 79, 84)):
        n = int(.5 * SR); t = np.arange(n) / SR; x = (np.sin(2 * np.pi * mf(m) * t) + .3 * np.sin(2 * np.pi * 2 * mf(m) * t)) * np.exp(-t * 6) * .35
        out[int(i * .07 * SR):int(i * .07 * SR) + n] += x[:len(out) - int(i * .07 * SR)] if int(i * .07 * SR) + n > len(out) else x
    return out
def zap():
    n = int(.28 * SR); t = np.arange(n) / SR; x = signal.square(2 * np.pi * np.cumsum(90 + 500 * rng.random(n) * (t < .15)) / SR) * .5 + rng.standard_normal(n) * .5
    b, a = signal.butter(2, [800, 7000], 'band', fs=SR); return signal.lfilter(b, a, x) * np.exp(-t * 11) * .6
SF = {"whoosh": (whoosh(.45), -.33), "whoosh_s": (whoosh(.25) * .6, 0), "pop": (pop(), 0), "ding": (ding(), 0), "boom": (boom(), 0), "click": (click(), 0),
      "scratch": (scratch(), 0), "hit": (hit(), 0), "riser": (riser(1.5), 0), "tada": (tada(), 0), "zap": (zap(), 0)}
X = np.zeros(N)
for t, k, g in tl["sfx"]:
    x, off = SF[k]; put(X, x, t + off, g)

# ================= voice stem =================
V = np.zeros(N)
for s in tl["segs"]:
    f = W + f"seg2/{s['id']}.wav"
    if s["kind"] == "clip" and s["voice"] and os.path.exists(f):
        a, _ = sf.read(f); a = a.mean(axis=1) if a.ndim > 1 else a
        n = int(.04 * SR); a = a.copy(); a[:n] *= np.linspace(0, 1, n); a[-n:] *= np.linspace(1, 0, n)
        put(V, a, s["t0"] - s.get("ja", 0.0), 10 ** (s.get("vol", 0) / 20))
# ducking (computed at 1 kHz)
r = np.sqrt(np.convolve(V ** 2, np.ones(int(.03 * SR)) / (.03 * SR), 'same'))
act = (20 * np.log10(r + 1e-9) > -40).astype(float)
act1k = act.reshape(-1, 48)[:len(act) // 48].mean(axis=1) if len(act) % 48 == 0 else act[:len(act) // 48 * 48].reshape(-1, 48).mean(axis=1)
act1k = np.clip(np.convolve(act1k, np.ones(250) / 250, 'same') * 3, 0, 1)
sm = np.zeros(len(act1k)); s0 = 0.0; aa = 1 - np.exp(-1 / 30); ar = 1 - np.exp(-1 / 350)
for i, tg in enumerate(act1k):
    s0 += (tg - s0) * (aa if tg > s0 else ar); sm[i] = s0
smf = np.interp(np.arange(N) / SR, np.arange(len(sm)) / 1000, sm)
duck = 10 ** ((-11 * smf) / 20)
mix = V * 1.0 + M * duck + X * .8
sf.write(W + "mix_raw2.wav", np.stack([mix, mix], 1).astype('float32'), SR)
print("peak", np.abs(mix).max())
T = tl["total"]
subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", W + "mix_raw2.wav", "-t", str(T), "-af", "alimiter=limit=0.9", W + "mix_lim2.wav"], check=True)
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", W + "mix_lim2.wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
f = f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", W + "mix_lim2.wav", "-af", f, "-ar", "48000", W + "mix2.wav"], check=True)
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", W + "mix2.wav", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
print(r[r.rindex("Summary"):][:330])
