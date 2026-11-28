"""Original background cue for a stitch-story reel, synthesised from scratch (no samples, no downloads),
so it is free to use commercially and needs no attribution.

Style: cosy handmade acoustic pop at 120 BPM in F major -- a ukulele-like strum (Karplus-Strong), a marimba melody,
a plucked bass, shaker, soft kick and clap, a glockenspiel sparkle at the lift and the ending.
The bar grid matches the film: one bar (2 s) per item, the lift at OVER = 2*N s (overview),
the end card from OVER+2 s, the final chord at OVER+6 s, total OVER+7 s.

Usage:  python make_bgm.py --items 7 --out bgm_raw.wav [--seed 456]
Needs:  numpy, scipy
"""
import argparse

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, oaconvolve, sosfilt

ap = argparse.ArgumentParser()
ap.add_argument("--items", type=int, required=True)
ap.add_argument("--out", default="bgm_raw.wav")
ap.add_argument("--seed", type=int, default=456)
ap.add_argument("--pace", type=float, default=1.0)  # 1.5 -> 80 BPM; arrangement is written in scene seconds
a = ap.parse_args()

NI = max(1, a.items)
OVER = 2.0 * NI
P = a.pace
DUR = (OVER + 7.0) * P
SR = 44100
N = int(SR * DUR)
BEAT = 0.5
rng = np.random.default_rng(a.seed)
L = np.zeros(N); R = np.zeros(N)


def mhz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def place(sig, t0, pan=0.0, gain=1.0):
    i0 = int(round(t0 * P * SR))
    if i0 >= N or i0 + len(sig) <= 0:
        return
    if i0 < 0:
        sig = sig[-i0:]; i0 = 0
    n = min(len(sig), N - i0)
    gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    L[i0:i0 + n] += sig[:n] * gain * gl
    R[i0:i0 + n] += sig[:n] * gain * gr


def ks(f, dur, bright=0.5, decay=0.996):
    """Karplus-Strong plucked string."""
    n = int(dur * SR); p = max(2, int(round(SR / f)))
    buf = rng.uniform(-1, 1, p)
    for _ in range(int(3 - bright * 2)):
        buf = 0.5 * (buf + np.roll(buf, 1))
    out = np.zeros(n)
    for i in range(n):
        j = i % p
        out[i] = buf[j]
        buf[j] = decay * 0.5 * (buf[j] + buf[(j + 1) % p])
    return out * np.minimum(1, np.arange(n) / (0.002 * SR))


_cache = {}


def uke_note(m, dur=1.2):
    k = (m, dur)
    if k not in _cache:
        _cache[k] = ks(mhz(m), dur, bright=0.6, decay=0.9965)
    return _cache[k]


CHORDS = {"F": [69, 65, 69, 72], "C": [67, 64, 67, 72], "Dm": [69, 65, 69, 74], "Bb": [70, 65, 70, 74],
          "Gm": [67, 62, 67, 70], "C7": [67, 64, 67, 70]}
ROOT = {"F": 41, "C": 36, "Dm": 38, "Bb": 34, "Gm": 43, "C7": 36}


def strum(chord, t, down=True, vel=1.0, spread=0.014, length=0.9):
    notes = CHORDS[chord] if down else CHORDS[chord][::-1]
    for k, m in enumerate(notes):
        place(uke_note(m, length) * (0.9 + 0.2 * rng.random()) * vel, t + k * spread * (0.8 + 0.4 * rng.random()),
              pan=-0.25 + 0.12 * k, gain=0.16)


def marimba(m, vel=0.8, dur=1.4):
    n = int(dur * SR); t = np.arange(n) / SR; f = mhz(m)
    out = np.sin(2 * np.pi * f * t) * np.exp(-t * 3.2)
    out += 0.42 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 11)
    out += 0.12 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 30)
    nc = int(0.004 * SR)
    click = rng.standard_normal(nc) * np.exp(-np.arange(nc) / (0.0008 * SR))
    out[:nc] += 0.25 * sosfilt(butter(2, [1500, 6000], btype="band", fs=SR, output="sos"), click)
    return out * np.minimum(1, t / 0.0015) * vel * 0.32


def glock(m, vel=0.6):
    n = int(2.0 * SR); t = np.arange(n) / SR; f = mhz(m)
    out = np.sin(2 * np.pi * f * t) * np.exp(-t * 1.8) + 0.3 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 5)
    return out * np.minimum(1, t / 0.001) * vel * 0.14


def bass(m, dur=0.45, vel=0.9):
    n = int((dur + 0.25) * SR); t = np.arange(n) / SR; f = mhz(m)
    env = np.minimum(1, t / 0.004) * np.exp(-t * 2.2) * np.clip((dur + 0.25 - t) / 0.12, 0, 1)
    out = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) * np.exp(-t * 6) + 0.12 * np.sin(6 * np.pi * f * t) * np.exp(-t * 9)
    return out * env * vel * 0.34


def kick(vel=0.8):
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 52 + 70 * np.exp(-t / 0.035)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.11) * vel * 0.5


def clap(vel=0.6):
    n = int(0.3 * SR); t = np.arange(n) / SR
    noise = sosfilt(butter(2, [900, 4500], btype="band", fs=SR, output="sos"), rng.standard_normal(n))
    env = sum(np.where(t >= d, np.exp(-(t - d) / 0.006), 0) for d in (0.0, 0.009, 0.019)) + 0.5 * np.exp(-t / 0.06)
    return noise * env * vel * 0.22


def shaker(vel=0.4):
    n = int(0.09 * SR); t = np.arange(n) / SR
    noise = sosfilt(butter(2, 6000, btype="high", fs=SR, output="sos"), rng.standard_normal(n))
    return noise * np.minimum(1, t / 0.012) * np.exp(-t / 0.025) * vel * 0.13


# ------------------------------------------------------------------ arrangement
PROG = (["F", "C", "Dm", "Bb"] * 4)[:NI]
if NI >= 3:
    PROG[-1] = "Dm"   # lean into the lift
MOTIF = {
    "F": [(0, 69, .5), (.5, 72, .5), (1, 77, 1), (2, 76, .5), (2.5, 74, .5), (3, 72, 1)],
    "C": [(0, 67, .5), (.5, 72, .5), (1, 76, 1), (2, 74, .5), (2.5, 72, .5), (3, 67, 1)],
    "Dm": [(0, 69, .5), (.5, 74, .5), (1, 77, 1), (2, 76, .5), (2.5, 74, .5), (3, 69, 1)],
    "Bb": [(0, 70, .5), (.5, 74, .5), (1, 77, 1.5), (2.5, 79, .5), (3, 77, 1)],
}
STRUM = [(0, True, 1.0), (1, True, 0.75), (1.5, False, 0.6), (2.5, False, 0.6), (3, True, 0.8), (3.5, False, 0.6)]
UP = 4 if NI >= 6 else -1  # the bar whose melody answers an octave up

for b, ch in enumerate(PROG):
    t0 = b * 2.0
    for beat, down, v in STRUM:
        strum(ch, t0 + beat * BEAT, down, v * (0.8 if b == 0 else 1.0))
    r = ROOT[ch]
    for beat, iv, d in [(0, 0, .45), (1.5, 7, .3), (2, 0, .45), (3, 12, .3)]:
        place(bass(r + iv, d), t0 + beat * BEAT)
    for beat in (0, 2):
        place(kick(0.85 if beat == 0 else 0.6), t0 + beat * BEAT)
    if b >= 1:
        for beat in (1, 3):
            place(clap(0.55), t0 + beat * BEAT, pan=0.1)
    for s16 in range(16):
        place(shaker(0.9 if s16 % 4 == 2 else 0.5), t0 + s16 * BEAT / 4 + 0.006 * rng.random(), pan=0.35)
    if b >= 1:
        for beat, m, d in MOTIF[ch]:
            place(marimba(m + (12 if b == UP else 0), 0.8, 0.9 + d * 0.5), t0 + beat * BEAT, pan=0.2)

# lift into the overview: Gm then C7, sixteenth strums building, glock run up
t0 = OVER
for k in range(16):
    strum("Gm" if k < 8 else "C7", t0 + k * BEAT / 4, k % 2 == 0, 0.45 + 0.5 * k / 15, spread=0.008, length=0.5)
place(bass(ROOT["Gm"], 0.9), t0); place(bass(ROOT["C7"], 0.9), t0 + 1.0)
for k, m in enumerate([72, 74, 76, 77, 79, 81, 84]):
    place(glock(m, 0.5 + 0.06 * k), t0 + 0.3 + k * 0.22, pan=-0.3 + 0.1 * k)
for s16 in range(16):
    place(shaker(0.3 + 0.7 * s16 / 15), t0 + s16 * BEAT / 4, pan=0.35)
place(kick(0.5), t0 + 1.5); place(kick(0.6), t0 + 1.75)

# end card: F, Bb, C, C7, then F lands at OVER+6
E0 = OVER + 2.0
for k, ch in enumerate(["F", "Bb", "C", "C7"]):
    t1 = E0 + k
    for beat, down, v in [(0, True, 1.0), (1, True, .7), (1.5, False, .6)]:
        strum(ch, t1 + beat * BEAT, down, v)
    place(bass(ROOT[ch], .45), t1); place(bass(ROOT[ch] + 7, .3), t1 + 0.75)
    place(kick(0.75), t1); place(clap(0.5), t1 + 0.5, pan=0.1)
    for s16 in range(8):
        place(shaker(0.8 if s16 % 4 == 2 else 0.45), t1 + s16 * BEAT / 4, pan=0.35)
for beat, m, d in [(0, 81, .5), (1, 79, .5), (2, 77, 1), (4, 74, .5), (5, 76, .5), (6, 77, 1)]:
    place(marimba(m, 0.75, 1.0 + d * 0.4), E0 + beat * BEAT, pan=0.2)
place(glock(84, 0.7), E0, pan=-0.2)
place(glock(81, 0.6), OVER + 4.17, pan=0.25)  # the button lands
TF = OVER + 6.0
strum("F", TF, True, 1.0, spread=0.03, length=1.0)
place(bass(ROOT["F"], 0.8), TF); place(kick(0.7), TF)
place(marimba(77, 0.7, 1.0), TF, pan=0.2); place(glock(89, 0.6), TF + 0.02, pan=-0.2)

# ------------------------------------------------------------------ mix
n_ir = int(1.1 * SR); ti = np.arange(n_ir) / SR
sos = butter(1, 6500, btype="low", fs=SR, output="sos")
irL = sosfilt(sos, rng.standard_normal(n_ir)) * np.exp(-ti / 0.22)
irR = sosfilt(sos, rng.standard_normal(n_ir)) * np.exp(-ti / 0.22)
irL[:int(0.012 * SR)] = 0; irR[:int(0.015 * SR)] = 0
irL /= np.sqrt((irL ** 2).sum()); irR /= np.sqrt((irR ** 2).sum())
outL = L + oaconvolve(L, irL)[:N] * 0.22
outR = R + oaconvolve(R, irR)[:N] * 0.22
outL = np.tanh(outL * 1.6) / 1.6; outR = np.tanh(outR * 1.6) / 1.6
t = np.arange(N) / SR
fade = np.minimum(1, t / 0.02) * np.clip((DUR - t) / 0.9, 0, 1)
st = np.stack([outL * fade, outR * fade], 1)
st = st / np.abs(st).max() * 0.89
wavfile.write(a.out, SR, (st * 32767).astype(np.int16))
print(f"bgm: {NI} items, {DUR:.1f} s -> {a.out}")
