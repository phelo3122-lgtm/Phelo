"""Bruitages discrets et mixage final, communs à toutes les vidéos (numpy, scipy et ffmpeg suffisent).

  souffle : glissement ou recul      tic : changement de texte, touche de clavier
  cloche  : arrivée, prix, marque    finir : son à -14 LUFS, crête sous -1,5 dBTP, assemblage
"""
from pathlib import Path

import numpy as np

SR = 48000


def _bp(x, lo, hi):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def souffle(rng, duree=.5, lo=350, hi=3200, pic=.55):
    n = int(duree * SR)
    t = np.arange(n) / SR
    x = _bp(rng.standard_normal(n), lo, hi)
    u = t / duree
    env = np.where(u < pic, (u / pic) ** 2, ((1 - u) / (1 - pic)) ** 1.5)
    x = x * env
    return x / np.abs(x).max()


def tic(rng, f=2600.0):
    n = int(.04 * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) * np.exp(-t / .006) + .4 * _bp(rng.standard_normal(n), 2000, 8000) * np.exp(-t / .003)
    return x / np.abs(x).max()


def cloche(f, duree=1.2, partiels=((1, 1, .9), (2.0, .35, .35), (3.0, .18, .2), (4.16, .08, .12))):
    n = int(duree * SR)
    t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / d) for m, a, d in partiels)
    x *= np.minimum(1, t / .004)
    return x / np.abs(x).max()


def finir(image_mp4, son_wav, sortie_mp4):
    """Son en stéréo à -14 LUFS (crête vraie ≤ -1,5 dBTP, gain linéaire), puis assemblage."""
    import json
    import subprocess as sp
    import tempfile

    def mesure(fichier, filtre=""):
        r = sp.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(fichier), "-af",
                    filtre + "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True, check=True)
        e = r.stderr
        return json.loads(e[e.rindex("{"):e.rindex("}") + 1])

    stereo = "pan=stereo|c0=c0|c1=c0,"
    gain = -14.3 - float(mesure(son_wav, stereo)["input_i"])
    with tempfile.TemporaryDirectory() as tmp:
        lim, fin = Path(tmp) / "lim.wav", Path(tmp) / "fin.wav"
        sp.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(son_wav), "-af",
                f"{stereo}volume={gain:.2f}dB,alimiter=limit=0.74:attack=3:release=60:level=disabled",
                "-c:a", "pcm_f32le", str(lim)], check=True)
        m = mesure(lim)
        af = ("loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={input_i}:measured_TP={input_tp}:"
              "measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}:"
              "linear=true,aresample=48000").format(**m)
        sp.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(lim), "-af", af,
                "-ar", "48000", "-c:a", "pcm_s16le", str(fin)], check=True)
        sp.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(image_mp4), "-i", str(fin),
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-ar", "48000", "-ac", "2", "-shortest", "-movflags", "+faststart", str(sortie_mp4)],
               check=True)
    r = sp.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(sortie_mp4), "-af", "ebur128=peak=true",
                "-f", "null", "-"], capture_output=True, text=True)
    bilan = [ligne.strip() for ligne in r.stderr.splitlines() if ligne.strip().startswith(("I:", "Peak:"))]
    print("vidéo :", sortie_mp4, " ".join(bilan[-2:]))
