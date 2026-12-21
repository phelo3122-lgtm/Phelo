"""Voix IA française (Kokoro, voix ff_siwis) et vérification par Whisper.

On ne peut pas écouter la voix : on la fait retranscrire par Whisper, phrase seule ET placée
dans la piste complète (Whisper entend parfois autre chose au début d'une piste).

Licences : Kokoro est sous Apache 2.0 ; ff_siwis est entraînée sur SIWIS (CC BY 4.0), donc
écrire dans la description : « Voix IA : Kokoro, données SIWIS (CC BY 4.0) ».
Fichiers à télécharger une fois (dossier_kokoro) :
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
Whisper pour vérifier (dossier_whisper, « small » entend mieux que « base ») :
  https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-small.tar.bz2
Paquets : pip install kokoro-onnx soundfile scipy "sherpa-onnx==1.13.8"

Usage :
  voix_ia.py dire <dossier_kokoro> <sortie_dossier> <phrase> [<phrase> ...]
      écrit 01.wav, 02.wav… (sans silence autour) et 01-pad.wav… (0,6 s de silence pour écouter)
      Une phrase entre barres « /yn flˈœʁ…/ » est lue comme des phonèmes.
  voix_ia.py piste <voix_dossier> <t1,t2,...> <sortie.wav>
      place 01.wav, 02.wav… aux instants donnés (secondes) : piste à faire écouter à Whisper
  voix_ia.py ecouter <dossier_whisper> <fichier.wav> [...]
      retranscrit chaque fichier

Astuces vérifiées : prix en lettres (« dix-neuf euros quatre-vingt-dix-neuf ») ; « ne se fane »
plutôt que « ne fane » ; une pause marquée (« Une fleur... qui ne se fane jamais. ») rend le
premier mot plus clair.
"""
import glob
import math
import os
import sys

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly


def dire(d, sortie, phrases):
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin"))
    os.makedirs(sortie, exist_ok=True)
    for n, p in enumerate(phrases, 1):
        ph = len(p) > 2 and p.startswith("/") and p.endswith("/")
        if ph:
            p = p.strip("/")
        else:
            print(f"{n:02d} phonèmes : {k.tokenizer.phonemize(p, 'fr-fr')}")
        x, sr = k.create(p, voice="ff_siwis", speed=1.0, lang="fr-fr", is_phonemes=ph)
        x = np.asarray(x, np.float32)
        seuil = 10 ** (-45 / 20) * np.abs(x).max()
        i = np.flatnonzero(np.abs(x) > seuil)
        x = x[max(0, i[0] - int(.02 * sr)): i[-1] + int(.08 * sr)]
        sf.write(os.path.join(sortie, f"{n:02d}.wav"), x, sr)
        pad = np.zeros(int(.6 * sr), np.float32)
        sf.write(os.path.join(sortie, f"{n:02d}-pad.wav"), np.concatenate([pad, x, pad]), sr)
        print(f"{n:02d}  {len(x) / sr:4.2f} s  « {p} »")


def lire_16k(f):
    x, sr = sf.read(f, dtype="float32")
    if x.ndim > 1:
        x = x.mean(axis=1)
    if sr != 16000:
        g = math.gcd(16000, sr)
        x = resample_poly(x, 16000 // g, sr // g).astype(np.float32)
    return x


def piste(voix, departs, sortie):
    departs = [float(v) for v in departs.split(",")]
    morceaux = [lire_16k(os.path.join(voix, f"{k:02d}.wav")) for k in range(1, len(departs) + 1)]
    bus = np.zeros(int((departs[-1] + len(morceaux[-1]) / 16000 + 1) * 16000), np.float32)
    for x, s in zip(morceaux, departs):
        a = int(s * 16000)
        bus[a:a + len(x)] += x
    sf.write(sortie, bus, 16000)
    print("piste :", sortie, f"{len(bus) / 16000:.1f} s")


def ecouter(d, fichiers):
    import sherpa_onnx as so
    enc = sorted(glob.glob(os.path.join(d, "*encoder.int8.onnx")) or glob.glob(os.path.join(d, "*encoder.onnx")))[0]
    dec = sorted(glob.glob(os.path.join(d, "*decoder.int8.onnx")) or glob.glob(os.path.join(d, "*decoder.onnx")))[0]
    tok = glob.glob(os.path.join(d, "*tokens.txt"))[0]
    rec = so.OfflineRecognizer.from_whisper(encoder=enc, decoder=dec, tokens=tok, language="fr",
                                            task="transcribe", num_threads=4)
    for f in fichiers:
        s = rec.create_stream()
        s.accept_waveform(16000, lire_16k(f))
        rec.decode_stream(s)
        print(os.path.basename(f), "→", s.result.text.strip())


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    mode = sys.argv[1]
    if mode == "dire":
        dire(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif mode == "piste":
        piste(sys.argv[2], sys.argv[3], sys.argv[4])
    elif mode == "ecouter":
        ecouter(sys.argv[2], sys.argv[3:])
    else:
        sys.exit(__doc__)
