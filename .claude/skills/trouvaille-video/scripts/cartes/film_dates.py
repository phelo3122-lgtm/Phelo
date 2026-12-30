#!/usr/bin/env python3
"""Son de la vidéo « Donne-moi une date » (image : film_dates.mjs, réglages : le même fichier JSON).

  film_dates.py son FILM.json VOIX_DOSSIER SON.wav         voix 01.wav, 02.wav… + bruitages
  film_dates.py final IMAGE.mp4 SON.wav VIDEO.mp4          son à -14 LUFS, assemblage

La voix : voix_ia.py dire, avec les phrases de "phrases", dans l'ordre. "voix" donne leurs départs (secondes).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sons import SR, cloche, finir, souffle, tic  # noqa: E402


def piste(spec, voix_dossier, sortie_wav):
    import soundfile as sf
    from scipy.signal import resample_poly
    film, rng = json.loads(Path(spec).read_text(encoding="utf-8")), np.random.default_rng(7)
    voix, fx = np.zeros(int(film["duree"] * SR) + 3 * SR), np.zeros(int(film["duree"] * SR) + 3 * SR)

    def poser(bus, x, s, g=1.0):
        a = max(0, int(round(s * SR)))
        bus[a:a + len(x)] += g * x[:len(bus) - a]

    fin_avant = 0
    for n, s in enumerate(film["voix"], 1):
        x, sr = sf.read(Path(voix_dossier) / f"{n:02d}.wav", dtype="float32")
        if sr != SR:
            g = math.gcd(SR, sr)
            x = resample_poly(x, SR // g, sr // g)
        if s < fin_avant - .02:
            sys.exit(f"La phrase {n} commence avant la fin de la précédente ({s} < {fin_avant:.2f}).")
        fin_avant = s + len(x) / SR
        poser(voix, x, s)
        print(f"phrase {n} : {s:5.2f} → {fin_avant:5.2f} s")
    if fin_avant > film["duree"] - .1:
        sys.exit("La voix dépasse la fin du film.")

    for k, e in enumerate(film["etapes"]):
        (a, b), (c, d), n = e["frappe"], e["tourne"], len(e["date"])
        if "horloge" in e:                                                     # un tic par heure qui passe, puis minuit
            heures = round(film.get("premier_tour", 130) / 15.04)
            for i in range(1, heures):
                poser(fx, tic(rng, 1900), c + (d - c) * math.acos(1 - 2 * i / heures) / math.pi, .22)
            poser(fx, cloche(523.25, 2.4, ((1, 1, 1.3), (2.0, .4, .7), (2.76, .3, .5), (5.4, .1, .2))), d - .04, .55)
        else:
            for i in range(0, n, 2):                                           # les touches du clavier
                poser(fx, tic(rng, rng.uniform(1500, 2100)), a + (b - a) * (i + 1) / n, rng.uniform(.13, .20))
        if "efface" in e:
            for i in range(4):
                poser(fx, tic(rng, 1250), e["efface"] + (a - e["efface"] - .04) * i / 4, .09)
        poser(fx, souffle(rng, d - c + .30, 200, 2300, .50), c - .06, .62)     # le ciel file
        poser(fx, cloche((1046.5, 1174.7, 1318.5, 1568.0)[k % 4], 1.6), d - .06, .40)
        for j, (r, f) in enumerate(((.16, 1568.0), (.30, 2093.0), (.46, 2349.3), (.66, 2637.0))):
            poser(fx, cloche(f, .8), d + r, .10 - .012 * j)                    # les constellations s'allument
    a, b = film["recul"]
    poser(fx, souffle(rng, b - a + .25, 240, 2200, .55), a - .05, .80)
    x = np.arange(int(.35 * SR)) / SR                                          # les affiches se posent
    poser(fx, np.sin(2 * math.pi * (92 + 40 * np.exp(-x / .03)) * x) * np.exp(-x / .07) * np.minimum(1, x / .003), b - .16, .50)
    for a, texte in film["titres"][1:]:
        if texte:
            poser(fx, tic(rng, rng.uniform(2400, 2900)), a + .06, .18)
    poser(fx, tic(rng, 3300), film["appel"] + .34, .16)
    poser(fx, cloche(880.0, 1.9, ((1, 1, 1.2), (2.76, .3, .4), (5.4, .12, .15))), film["marque"] + .05, .50)

    mix = (voix + fx * 10 ** (-13 / 20))[:int(film["duree"] * SR)]
    fondu = int(.30 * SR)
    mix[-fondu:] *= np.linspace(1, 0, fondu)
    mix /= np.abs(mix).max() / 10 ** (-3 / 20)
    sf.write(sortie_wav, mix.astype(np.float32), SR)
    print("son :", len(mix) / SR, "s")


if __name__ == "__main__":
    if sys.argv[1:2] == ["son"] and len(sys.argv) == 5:
        piste(*sys.argv[2:])
    elif sys.argv[1:2] == ["final"] and len(sys.argv) == 5:
        finir(*sys.argv[2:])
    else:
        sys.exit(__doc__)
