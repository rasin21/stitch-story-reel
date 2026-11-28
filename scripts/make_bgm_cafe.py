"""Calm cafe cue for a stitch-story reel: fingerpicked nylon-string guitar + soft felt piano, no drums.
Synthesised from scratch (no samples, no downloads), so it is free to use commercially and needs no attribution.

The arrangement is written in *scene seconds* (one 2-s bar per item, the lift at OVER = 2*N,
end card from OVER+2, the final chord at OVER+6, total OVER+7) and every event is stretched by --pace,
so pace 1.5 gives 80 BPM with 3-s bars that land exactly on the slowed-down film.

Usage:  python make_bgm_cafe.py --items 5 --pace 1.5 --out bgm_raw.wav [--seed 7]
Needs:  numpy, scipy
"""
import argparse

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, oaconvolve, sosfilt

ap = argparse.ArgumentParser()
ap.add_argument("--items", type=int, required=True)
ap.add_argument("--out", default="bgm_raw.wav")
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--pace", type=float, default=1.5)
a = ap.parse_args()

NI = max(1, a.items)
P = a.pace
OVER = 2.0 * NI           # scene seconds
DUR = (OVER + 7.0) * P    # real seconds
SR = 44100
N = int(SR * DUR)
BEAT = 0.5                # scene seconds per beat (real: 0.5 * P)
rng = np.random.default_rng(a.seed)
L = np.zeros(N); R = np.zeros(N)


def mhz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def place(sig, t0, pan=0.0, gain=1.0):
    """t0 in scene seconds; stretched by the pace."""
    i0 = int(round(t0 * P * SR))
    if i0 >= N or i0 + len(sig) <= 0:
        return
    if i0 < 0:
        sig = sig[-i0:]; i0 = 0
    n = min(len(sig), N - i0)
    gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    L[i0:i0 + n] += sig[:n] * gain * gl
    R[i0:i0 + n] += sig[:n] * gain * gr


# ------------------------------------------------------------------ instruments
_gcache = {}


def nylon(m, dur=3.0):
    """Nylon-string pluck: Karplus-Strong, block-vectorised, dark excitation, plucked near the sound hole."""
    if m in _gcache:
        return _gcache[m]
    f = mhz(m); p = max(2, int(round(SR / f))); n = int(dur * SR)
    exc = rng.uniform(-1, 1, p)
    exc = sosfilt(butter(2, min(0.45 * SR, 2600 + 18 * f), fs=SR, output="sos"), np.tile(exc, 3))[-p:]
    pos = max(1, int(p * 0.18)); exc = exc - np.roll(exc, pos)          # pluck-position comb
    decay = 0.9992 - 0.0000018 * f
    out = np.empty(((n // p) + 2) * p); buf = exc.copy()
    for k in range(len(out) // p):
        out[k * p:(k + 1) * p] = buf
        buf = decay * 0.5 * (buf + np.roll(buf, -1))
    out = out[:n]
    out = sosfilt(butter(1, 3800, fs=SR, output="sos"), out)            # nylon is mellow
    out += 0.35 * np.sin(2 * np.pi * f * np.arange(n) / SR) * np.exp(-np.arange(n) / SR * 1.6) * np.abs(exc).mean()  # body
    t = np.arange(n) / SR
    out *= np.minimum(1, t / 0.0025) * np.clip((dur - t) / 0.4, 0, 1)
    out /= np.abs(out).max() + 1e-9
    _gcache[m] = out
    return out


_pcache = {}


def piano(m, vel=0.6, ring=2.6):
    """Felt piano: inharmonic partials, three detuned strings, two-stage decay, soft hammer."""
    key = (m, round(vel, 2), round(ring, 1))
    if key in _pcache:
        return _pcache[key]
    f = mhz(m); n = int((ring + 0.35) * SR); t = np.arange(n) / SR
    B = 0.00035 * (f / 261.6) ** 0.5
    out = np.zeros(n)
    bright = 0.55 + 0.6 * vel
    for k in range(1, 13):
        fk = k * f * np.sqrt(1 + B * k * k)
        if fk > 9000:
            break
        amp = (1 / k ** (2.1 - bright)) * (0.6 if k == 2 else 1.0)
        d1 = 2.0 + 0.9 * k + f / 260          # fast "prompt" decay
        d2 = 0.35 + 0.12 * k + f / 900        # slow aftersound
        env = 0.65 * np.exp(-t * d1) + 0.35 * np.exp(-t * d2)
        for det in (-0.6, 0.0, 0.7):           # three strings beating gently
            out += amp * env * np.sin(2 * np.pi * (fk + det * k * 0.25) * t + rng.uniform(0, 6.28)) / 3
    nh = int(0.012 * SR)
    hammer = sosfilt(butter(2, 1800, fs=SR, output="sos"), rng.standard_normal(nh)) * np.exp(-np.arange(nh) / (0.002 * SR))
    out[:nh] += 0.05 * hammer
    out *= np.minimum(1, t / 0.004) * np.clip((ring + 0.35 - t) / 0.35, 0, 1)   # damper
    out = out / (np.abs(out).max() + 1e-9) * vel
    _pcache[key] = out
    return out


# ------------------------------------------------------------------ harmony (F major, soft jazz-folk colours)
GTR = {  # bass first, then the upper strings the fingers pick
    "Fmaj7": [41, 48, 52, 57, 60], "Am7": [45, 52, 55, 60, 64], "Dm7": [38, 45, 53, 57, 60],
    "Bbmaj7": [46, 53, 57, 62, 65], "Gm7": [43, 50, 53, 58, 62], "C7sus": [48, 53, 55, 58, 60],
    "C7": [48, 52, 55, 58, 64], "Fmaj9": [41, 48, 52, 55, 57, 60],
}
MEL = {  # (beat, midi, beats)
    "Fmaj7": [(0, 76, 1.5), (1.5, 77, .5), (2, 72, 2)],
    "Am7": [(0, 76, 1), (1, 74, 1), (2, 72, 1), (3, 69, 1)],
    "Dm7": [(0, 77, 1.5), (1.5, 76, .5), (2, 74, 2)],
    "Bbmaj7": [(0, 74, 1), (1, 72, 1), (2, 69, 1.5), (3.5, 70, .5)],
    "Gm7": [(0, 70, 1), (1, 74, 1), (2, 77, 2)],
}
ARP = [0, 2, 3, 4, 1, 3, 2, 3]          # eighth-note fingerpicking pattern (string indices)


def pick(chord, t0, eighths=8, vel=1.0, pattern=ARP):
    v = GTR[chord]
    for e in range(eighths):
        idx = min(pattern[e % len(pattern)], len(v) - 1)
        swing = 0.018 if e % 2 else 0.0                                 # a hint of rubato
        acc = 1.0 if e == 0 else (0.8 if e == 4 else 0.62)
        place(nylon(v[idx]), t0 + e * BEAT / 2 + swing + 0.004 * rng.random(),
              pan=-0.35 + 0.08 * idx, gain=0.20 * acc * vel)


def roll(chord, t0, vel=1.0, spread=0.045):
    for k, m in enumerate(GTR[chord]):
        place(nylon(m), t0 + k * spread, pan=-0.35 + 0.08 * k, gain=0.19 * vel)


def melody(chord, t0, octave=0, vel=0.5):
    for beat, m, d in MEL[chord]:
        place(piano(m + 12 * octave, vel * (1.0 if beat == 0 else 0.85), ring=d * BEAT * P + 1.2), t0 + beat * BEAT, pan=0.3, gain=0.42)


def lh(chord, t0, vel=0.32):
    """Piano left hand: a soft open fifth under the guitar."""
    r = GTR[chord][0] + 12
    place(piano(r, vel, ring=2.2), t0, pan=0.15, gain=0.35)
    place(piano(r + 7, vel * 0.8, ring=2.2), t0 + 0.02, pan=0.2, gain=0.3)


# ------------------------------------------------------------------ arrangement (scene seconds)
CYCLE = ["Fmaj7", "Am7", "Dm7", "Bbmaj7"]
PROG = [CYCLE[b % 4] for b in range(NI)]
for b, ch in enumerate(PROG):
    t0 = b * 2.0
    pick(ch, t0, vel=0.85 if b == 0 else 1.0)
    if b >= 1:
        melody(ch, t0, vel=0.48 if b < 3 else 0.55)
        lh(ch, t0)

# lift into the overview: Gm7 then C7sus -> C7, a rising piano arpeggio
t0 = OVER
roll("Gm7", t0, 0.9); lh("Gm7", t0)
roll("C7sus", t0 + 1.0, 0.85); place(piano(GTR["C7sus"][0] + 12, 0.3, 2.0), t0 + 1.0, pan=0.15, gain=0.35)
for k, m in enumerate([67, 70, 74, 77, 79, 82]):
    place(piano(m, 0.32 + 0.04 * k, ring=1.6), t0 + 0.25 + k * 0.27, pan=0.1 + 0.05 * k, gain=0.38)

# end card: Bbmaj7, Am7, Gm7, C7 (half a bar each), Fmaj9 lands at OVER+6
E0 = OVER + 2.0
for k, ch in enumerate(["Bbmaj7", "Am7", "Gm7", "C7"]):
    pick(ch, E0 + k, eighths=4, vel=0.9, pattern=[0, 2, 3, 4])
    place(piano(GTR[ch][0] + 12, 0.3, 2.0), E0 + k, pan=0.15, gain=0.35)
for beat, m, d in [(0, 77, 1), (1, 76, 1), (2, 74, 1.5), (3.5, 72, .5), (4, 74, 1), (5, 72, 1), (6, 70, 1), (7, 72, 1)]:
    place(piano(m, 0.5, ring=d * BEAT * P + 1.0), E0 + beat * BEAT, pan=0.3, gain=0.42)
place(piano(84, 0.34, ring=2.5), OVER + 4.17, pan=0.35, gain=0.3)    # the button lands: a single high bell-like note
TF = OVER + 6.0
roll("Fmaj9", TF, 0.95, spread=0.06)
for k, m in enumerate([53, 60, 69, 76]):
    place(piano(m, 0.42, ring=3.0), TF + 0.03 * k, pan=0.15 + 0.05 * k, gain=0.36)

# ------------------------------------------------------------------ mix: warm room, gentle tilt
n_ir = int(2.4 * SR); ti = np.arange(n_ir) / SR
sos = butter(1, 4800, btype="low", fs=SR, output="sos")
irL = sosfilt(sos, rng.standard_normal(n_ir)) * np.exp(-ti / 0.48)
irR = sosfilt(sos, rng.standard_normal(n_ir)) * np.exp(-ti / 0.48)
irL[:int(0.018 * SR)] = 0; irR[:int(0.023 * SR)] = 0
irL /= np.sqrt((irL ** 2).sum()); irR /= np.sqrt((irR ** 2).sum())
outL = L + oaconvolve(L, irL)[:N] * 0.3
outR = R + oaconvolve(R, irR)[:N] * 0.3
hp = butter(1, 55, btype="high", fs=SR, output="sos")
outL = sosfilt(hp, outL); outR = sosfilt(hp, outR)
outL = np.tanh(outL * 1.2) / 1.2; outR = np.tanh(outR * 1.2) / 1.2
t = np.arange(N) / SR
fade = np.minimum(1, t / 0.03) * np.clip((DUR - t) / (1.2 * P), 0, 1)
st = np.stack([outL * fade, outR * fade], 1)
st = st / np.abs(st).max() * 0.89
wavfile.write(a.out, SR, (st * 32767).astype(np.int16))
print(f"cafe bgm: {NI} items, pace {P:g} ({120 / P:.0f} BPM), {DUR:.1f} s -> {a.out}")
