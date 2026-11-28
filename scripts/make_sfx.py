"""Sound effects for a stitch-story reel, synthesised from scratch (no samples, no downloads, no credits),
so they are free to use commercially and need no attribution.

Writes into --out-dir:
  stitch_burst_a.wav / stitch_burst_b.wav  0.60 s  needle punching through fabric (attack at 0 s)
  pop_soft.wav                             0.50 s  the label lands
  scissors_snip.wav                        0.48 s  scissors close
  thread_pull.wav                          0.48 s  thread pulled through linen
  whoosh_up_soft.wav                       0.80 s  camera pull-back

Usage:  python make_sfx.py --out-dir assets/sfx [--seed 7]
Needs:  numpy, scipy
"""
import argparse
import os

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

ap = argparse.ArgumentParser()
ap.add_argument("--out-dir", required=True)
ap.add_argument("--seed", type=int, default=7)
a = ap.parse_args()
SR = 48000
rng = np.random.default_rng(a.seed)
os.makedirs(a.out_dir, exist_ok=True)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, btype="high", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, btype="low", fs=SR, output="sos"), x)


def secs(d):
    return np.arange(int(d * SR)) / SR


def write(name, x, peak=0.8):
    x = x / (np.abs(x).max() + 1e-9) * peak
    fade = np.minimum(1, (len(x) - np.arange(len(x))) / (0.01 * SR))
    st = np.stack([x * fade, x * fade], 1)
    wavfile.write(os.path.join(a.out_dir, name), SR, (st * 32767).astype(np.int16))
    print("sfx", name, f"{len(x) / SR:.2f} s")


def punch(t_len=0.05, pitch=1.0, vel=1.0):
    """One needle punch: a dry tick, a little cloth thump, a metallic glint."""
    t = secs(t_len)
    tick = hp(rng.standard_normal(len(t)), 2500 * pitch) * np.exp(-t / 0.0025)
    thump = np.sin(2 * np.pi * 140 * pitch * t) * np.exp(-t / 0.012) * 0.6
    cloth = bp(rng.standard_normal(len(t)), 600, 2400) * np.exp(-t / 0.008) * 0.5
    glint = np.sin(2 * np.pi * 5200 * pitch * t) * np.exp(-t / 0.006) * 0.15
    return (tick + thump + cloth + glint) * vel


def stitch(count, gap, pitch, name):
    x = np.zeros(int(0.6 * SR))
    for k in range(count):
        p = punch(pitch=pitch * (0.96 + 0.08 * rng.random()), vel=0.75 + 0.25 * rng.random())
        i0 = int((0.004 + k * gap * (0.94 + 0.12 * rng.random())) * SR)
        n = min(len(p), len(x) - i0)
        if n > 0:
            x[i0:i0 + n] += p[:n]
    t = secs(0.6)
    hum = (np.sin(2 * np.pi * 95 * t) + 0.4 * np.sin(2 * np.pi * 190 * t)) * 0.05 * np.clip((0.5 - t) / 0.1, 0, 1)
    write(name, x + hum, 0.82)


stitch(7, 0.068, 1.0, "stitch_burst_a.wav")
stitch(5, 0.092, 0.88, "stitch_burst_b.wav")

# pop: a soft cartoon pop, pitch falling fast, a breath of air on top
t = secs(0.5)
f = 260 + 620 * np.exp(-t / 0.025)
pop = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.05)
pop += bp(rng.standard_normal(len(t)), 1500, 5000) * np.exp(-t / 0.006) * 0.25
write("pop_soft.wav", pop * np.minimum(1, t / 0.001), 0.75)

# scissors: a short blade slide, then the snap with a steel ring
t = secs(0.48)
x = np.zeros(len(t))
slide = bp(rng.standard_normal(int(0.07 * SR)), 3000, 9000) * np.hanning(int(0.07 * SR)) * 0.35
x[:len(slide)] += slide
i0 = int(0.07 * SR); ts = secs(0.48 - 0.07)
snap = hp(rng.standard_normal(len(ts)), 3500) * np.exp(-ts / 0.004)
ring = (np.sin(2 * np.pi * 3150 * ts) + 0.6 * np.sin(2 * np.pi * 5230 * ts) + 0.3 * np.sin(2 * np.pi * 7900 * ts)) * np.exp(-ts / 0.045) * 0.35
x[i0:] += snap + ring
write("scissors_snip.wav", x, 0.8)

# thread pull: filtered noise swelling and sweeping up, like thread zipping through linen
t = secs(0.48)
noise = rng.standard_normal(len(t))
segs = 24; out = np.zeros(len(t)); seg = len(t) // segs
for k in range(segs):
    lo = 900 + 2600 * k / segs
    s = bp(noise, lo, lo * 2.2)[k * seg:(k + 1) * seg]
    out[k * seg:(k + 1) * seg] = s
env = np.sin(np.pi * np.clip(t / 0.44, 0, 1)) ** 1.5
grain = 1 + 0.35 * np.sign(np.sin(2 * np.pi * 70 * t)) * rng.random(len(t))
write("thread_pull.wav", lp(out * env * grain, 9000), 0.7)

# whoosh up: airy noise whose band rises with the camera
t = secs(0.8)
noise = rng.standard_normal(len(t))
segs = 32; out = np.zeros(len(t)); seg = len(t) // segs
for k in range(segs):
    c = 300 * (9 ** (k / segs))
    out[k * seg:(k + 1) * seg] = bp(noise, c * 0.6, c * 1.8)[k * seg:(k + 1) * seg]
env = np.clip(t / 0.45, 0, 1) ** 2 * np.clip((0.8 - t) / 0.3, 0, 1)
write("whoosh_up_soft.wav", lp(out * env, 7000), 0.7)
