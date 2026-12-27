"""Son du film (stéréo, tout est synthétisé, aucune musique) puis assemblage à -14 LUFS.

  python son.py piste SORTIE.wav
  python son.py final IMAGE.mp4 SON.wav SORTIE.mp4
"""
import json
import math
import subprocess as sp
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

SR, DUREE = 48000, 10.25
rng = np.random.default_rng(21)


def bande(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def cloche(f, d=1.2, partiels=((1, 1, .9), (2.0, .30, .35), (3.0, .14, .2), (4.16, .07, .12))):
    t = np.arange(int(d * SR)) / SR
    x = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / k) for m, a, k in partiels)
    return x * np.minimum(1, t / .004) * np.minimum(1, (d - t) / .05)


def glisse(d, f0, f1, pic=.55, largeur=.9):
    """Souffle dont la hauteur monte ou descend (bruit filtré par tranches)."""
    n = int(d * SR)
    x, pas = rng.standard_normal(n + SR // 4), 1024
    out, fen = np.zeros(n + 2 * pas), np.hanning(2 * pas)
    for i in range(0, n, pas):
        u = i / n
        f = f0 * (f1 / f0) ** u
        out[i:i + 2 * pas] += (bande(x[i:i + 2 * pas + 2048], f * (1 - largeur / 2.4), min(f * (1 + largeur), 20000))[2048:] * fen)[:len(out[i:i + 2 * pas])]
    u = np.arange(n) / n
    env = np.where(u < pic, (u / pic) ** 2, ((1 - u) / (1 - pic)) ** 1.5)
    out = out[:n] * env
    return out / np.abs(out).max()


def piste(sortie):
    n = int(DUREE * SR)
    bus = np.zeros((n + 4 * SR, 2))
    t = np.arange(n) / SR

    def poser(x, a, g, pan=0.0):
        i = int(round(a * SR))
        q = (np.asarray(pan) + 1) * np.pi / 4
        if x.ndim == 1:
            x = np.stack([x * np.cos(q), x * np.sin(q)], -1) * math.sqrt(2)
        m = min(len(x), len(bus) - i)
        bus[i:i + m] += g * x[:m]

    # l'air de la nuit
    for c in (0, 1):
        x = bande(rng.standard_normal(n), 90, 420)
        bus[:n, c] += x / np.abs(x).max() * .036 * (1 + .3 * np.sin(2 * np.pi * .21 * t + c))
    # les étoiles s'allument : grains de verre, d'abord rares puis serrés
    notes = B = np.array([1318.5, 1568.0, 1760.0, 1975.5, 2349.3, 2637.0, 3136.0, 3520.0, 3951.0])
    for a in np.sort(rng.beta(2.0, 2.4, 22) * 2.5):
        poser(cloche(rng.choice(notes) * (1 + rng.normal(0, .0015)), .9), a, .021 * rng.uniform(.5, 1.2), rng.uniform(-.8, .8))
    # elles quittent le papier et la caméra recule
    x = glisse(4.3, 170, 900, .52)
    poser(x, 1.25, .30, np.linspace(-.35, .35, len(x)))
    x = glisse(3.4, 900, 3600, .55, .6)
    poser(x, 1.7, .075, np.linspace(.4, -.4, len(x)))
    for a, p in ((2.15, -.7), (2.62, .8), (3.02, -.5), (3.42, .6), (3.86, -.8)):      # de grosses étoiles frôlent l'objectif
        d = rng.uniform(.42, .60)
        x = glisse(d, 1500, 520, .45)
        poser(x, a - d * .45, .13, np.linspace(-p, p, len(x)))
    # le ciel flotte dans la pièce : verre frotté, très doux
    env = np.interp(t, (3.1, 4.8, 6.7, 7.7), (0, 1, 1, 0)) ** 1.6
    for f, a, p in ((440.0, 1, -.3), (659.3, .75, .35), (987.8, .42, -.6), (1318.5, .26, .6), (1975.5, .10, 0)):
        for df, q in ((-.9, -.25), (1.1, .25)):
            poser(a * np.sin(2 * np.pi * (f + df) * t + rng.uniform(0, 6)) * env * (1 + .35 * np.sin(2 * np.pi * rng.uniform(.25, .6) * t + rng.uniform(0, 6))), 0, .0135, np.clip(p + q, -1, 1))
    for a in np.sort(rng.uniform(4.3, 6.9, 12)):
        poser(cloche(rng.choice(notes[2:]), 1.1), a, .017, rng.uniform(-.9, .9))
    # retour dans l'affiche : aspiré (cloches à l'envers + souffle qui monte)
    fin = 8.05
    for k, f in enumerate((880.0, 1318.5, 1760.0, 2349.3, 2637.0)):
        x = cloche(f, 1.3, ((1, 1, .42), (2.0, .3, .2)))[::-1]
        poser(x, fin - 1.3 - .05 * k, .050, (-.6, .5, -.2, .7, 0)[k])
    x = glisse(1.25, 420, 3800, .86)
    poser(x, fin - 1.12, .26, np.linspace(-.5, 0, len(x)))
    q = np.arange(int(.9 * SR)) / SR                                                  # elles se posent
    poser(np.sin(2 * np.pi * (58 * q + 1.2 * (1 - np.exp(-q / .04)))) * np.exp(-q / .16) * np.minimum(1, q / .003), fin, .25)
    for f, g in ((1318.5, .062), (1975.5, .038), (2637.0, .026)):
        poser(cloche(f, 1.5), fin + .01, g, 0)
    # l'interrupteur de la lampe
    c = np.arange(int(.03 * SR)) / SR
    poser(bande(rng.standard_normal(len(c)), 900, 5200) * np.exp(-c / .0022), 7.72, .11, .55)
    poser(np.sin(2 * np.pi * 210 * c) * np.exp(-c / .006), 7.72, .10, .55)
    poser(cloche(880.0, .95, ((1, 1, 1.0), (2.76, .25, .35), (5.4, .08, .12))), 8.58, .10, 0)

    # petite pièce : quelques échos très courts
    sec = bus.copy()
    for ms, g in ((23, .22), (37, .17), (53, .13), (79, .09), (113, .06), (171, .04)):
        d = int(ms * SR / 1000)
        bus[d:] += g * sec[:-d, ::-1]
    mix = bus[:n]
    f = int(.22 * SR)
    mix[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.3
    mix[:240] *= np.linspace(0, 1, 240)[:, None]
    sf.write(sortie, (mix / np.abs(mix).max() * .7).astype(np.float32), SR)


def mesure(f, filtre=""):
    e = sp.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", filtre + "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
               capture_output=True, text=True, check=True).stderr
    return json.loads(e[e.rindex("{"):e.rindex("}") + 1])


def final(image, son, sortie):
    with tempfile.TemporaryDirectory() as tmp:
        lim, fin = Path(tmp) / "lim.wav", Path(tmp) / "fin.wav"
        gain = -14.2 - float(mesure(son)["input_i"])
        for _ in range(3):                    # le limiteur mange un peu de niveau : on compense
            sp.run(["ffmpeg", "-v", "error", "-y", "-i", str(son), "-af", f"volume={gain:.2f}dB,alimiter=limit=0.78:attack=4:release=90:level=disabled",
                    "-ar", "48000", "-c:a", "pcm_s16le", str(fin)], check=True)
            e = -14.0 - float(mesure(fin)["input_i"])
            if abs(e) < .15:
                break
            gain += e
        sp.run(["ffmpeg", "-v", "error", "-y", "-i", str(image), "-i", str(fin), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-ar", "48000", "-ac", "2", "-shortest", "-movflags", "+faststart", str(sortie)], check=True)
    m = mesure(sortie)
    print("LUFS", m["input_i"], "| crête vraie", m["input_tp"], "dBTP")


if __name__ == "__main__":
    piste(sys.argv[2]) if sys.argv[1] == "piste" else final(*sys.argv[2:5])
