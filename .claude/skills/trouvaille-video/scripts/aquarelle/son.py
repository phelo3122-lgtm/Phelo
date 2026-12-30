"""6. Le son : voix, goutte, pinceau mouillé, étoiles, plume, recul de la caméra. Puis l'assemblage.

  python son.py piste VOIX son.wav                       VOIX : 01.wav, 02.wav… (cartes/voix_ia.py), placées selon « voix »
  python son.py final image.mp4 son.wav video.mp4        -14 LUFS, crête sous -1,5 dBTP

Python « ciné » (numpy, scipy, soundfile). Tous les bruitages sont fabriqués ici : aucun droit à demander.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

import reglages as g_
from sons import SR, cloche, finir, souffle, tic

F, C = g_.F, g_.R
if sys.argv[1] == "final":
    finir(*sys.argv[2:5])
    raise SystemExit
rng = np.random.default_rng(11)
N = int((C["duree"] + 3) * SR)
voix, fx = np.zeros(N), np.zeros(N)
bp = lambda x, a, b, o=2: sosfilt(butter(o, [a, b], "bandpass", fs=SR, output="sos"), x)


def poser(bus, x, s, g=1.0):
    a = max(0, int(round(s * SR))); q = x[:len(bus) - a]; bus[a:a + len(q)] += g * q


def ploc(f=520, d=.22, monte=2.1):
    t = np.arange(int(d * SR)) / SR
    ph = 2 * np.pi * np.cumsum(f * (1 + (monte - 1) * (1 - np.exp(-t / .030)))) / SR
    return np.sin(ph) * np.exp(-t / .045) * np.minimum(1, t / .0015)


def mouille(d, vagues):
    """Pinceau gorgé d'eau : souffle doux qui ondule, et petites bulles."""
    n = int(d * SR); t = np.arange(n) / SR
    x = .8 * bp(rng.standard_normal(n), 260, 1500) + .5 * bp(rng.standard_normal(n), 1500, 5200)
    lent = np.interp(t, np.linspace(0, d, vagues * 2 + 1), rng.uniform(.35, 1, vagues * 2 + 1))
    x = x / np.abs(x).max() * lent
    for _ in range(int(d * 16)):
        poser(x, ploc(rng.uniform(700, 2300), .05, rng.uniform(1.2, 1.7)), rng.uniform(0, d - .06), rng.uniform(.05, .20))
    return x


def plume(d, traits):
    n = int(d * SR); t = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 2600, 7800)
    e = np.zeros(n)
    for k in range(traits):
        a = d * k / traits; l = d / traits * rng.uniform(.6, .85)
        e += np.exp(-((t - a - l / 2) / (l / 2.6)) ** 2) * rng.uniform(.6, 1)
    x = x * e
    return x / np.abs(x).max()


fin = 0
for k, (s, _) in enumerate(C["voix"], 1):
    x, sr = sf.read(Path(sys.argv[2]) / f"{k:02d}.wav", dtype="float32")
    g = math.gcd(SR, sr); x = resample_poly(x, SR // g, sr // g)
    assert s >= fin, f"la phrase {k} commence avant la fin de la précédente ({fin:.2f} s)"; fin = s + len(x) / SR; poser(voix, x, s); print(f"phrase {k} : {s:5.2f} -> {fin:5.2f} s")
e = C["eau"]
poser(fx, ploc(430, .30, 2.3), e - .05, .95); poser(fx, ploc(880, .12, 1.6), e + .10, .30); poser(fx, ploc(1200, .10, 1.5), e + .19, .18)
m = mouille(2.7, 5); u = np.linspace(0, 1, len(m)); poser(fx, m * np.minimum(1, u / .08) * (1 - u) ** .8, e + .02, .42)
a, b = C["ciel"]
m = mouille(b - a + .5, 3); u = np.linspace(0, 1, len(m)); poser(fx, m * np.sin(np.pi * u ** .7) ** 1.3, a, .30)
poser(fx, souffle(rng, b - a + .5, 110, 900, .55), a - .05, .50)
t = np.arange(int(3.2 * SR)) / SR                              # une nappe douce sous le ciel
for f, g in ((196.0, .10), (293.7, .08), (392.0, .06), (587.3, .035)):
    poser(fx, np.sin(2 * np.pi * f * t + .4 * np.sin(2 * np.pi * 4.6 * t)) * np.sin(np.pi * t / 3.2) ** 1.5, a + .1, g)
gamme = [1174.7, 1318.5, 1568.0, 1760.0, 2093.0, 2349.3, 2637.0, 3136.0]
b_ = sorted(json.loads((F / "couches/brillantes.json").read_text()), key=lambda q: q[3])
der = 0
for sx, sy, mag, T in b_:
    if T - der < .055:
        continue
    der = T; poser(fx, cloche(gamme[int(rng.integers(8))], .9), T, .050 + .032 * max(0, 3 - mag))
for k, T in enumerate(np.linspace(C["traits"][0] + .1, C["traits"][1] - .15, 6)):
    poser(fx, cloche((784.0, 987.8, 1174.7, 1568.0, 1975.5, 2349.3)[k], 1.1), T, .085)
p0, p1 = C["prenom"]; poser(fx, plume(p1 - p0 + .05, 6), p0, .20)
p0, p1 = C["phrase"]; poser(fx, plume(p1 - p0, 7), p0, .11)
p0, p1 = C["date"]; poser(fx, plume(p1 - p0, 6), p0, .07)
r0, r1 = C["recul"]
poser(fx, souffle(rng, r1 - r0 + .15, 180, 1900, .45), r0 - .05, .62)
x = np.arange(int(.35 * SR)) / SR
poser(fx, np.sin(2 * math.pi * (86 + 40 * np.exp(-x / .03)) * x) * np.exp(-x / .08) * np.minimum(1, x / .003), r1 - .07, .42)
for s in sorted({q[1] for q in C["titres"] if q[1] > 0 and q[4] > 40}):
    poser(fx, tic(rng, rng.uniform(2300, 2900)), s + .06, .10)
poser(fx, cloche(880.0, 1.9, ((1, 1, 1.2), (2.76, .3, .4), (5.4, .12, .15))), C["logo"] + .07, .42)
n = int(C["duree"] * SR)
mix = (voix + fx * 10 ** (-11.5 / 20))[:n]
f = int(.30 * SR); mix[-f:] *= np.linspace(1, 0, f)
mix /= np.abs(mix).max() / 10 ** (-3 / 20)
sf.write(sys.argv[3], mix.astype(np.float32), SR)
v, q = voix[:n], fx[:n] * 10 ** (-11.5 / 20)
act = np.abs(v) > .01
print("voix / bruitages pendant la voix :", round(20 * np.log10(np.sqrt((v[act] ** 2).mean()) / np.sqrt((q[act] ** 2).mean())), 1), "dB")
