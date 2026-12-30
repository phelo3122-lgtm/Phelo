"""Détache le sujet d'une photo (animal, personne) de son fond. Tout se calcule sur place : la photo n'est envoyée nulle part.

Modèle BiRefNet (licence MIT), version légère distribuée par rembg (licence MIT), 224 Mo, téléchargé une seule fois.
"""
import hashlib
import os
import urllib.request
from pathlib import Path

import cv2
import numpy as np

ADRESSE = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx"
EMPREINTE = "5600024376f572a557870a5eb0afb1e5961636bef4e1e22132025467d0f03333"
COTE = 1024


def modele():
    f = Path(os.environ.get("TROUVAILLE_MODELES", Path.home() / ".cache" / "trouvaille")) / "birefnet-leger.onnx"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        print("   téléchargement du modèle de découpe (224 Mo, une seule fois)…")
        essai = f.with_suffix(".part")
        urllib.request.urlretrieve(ADRESSE, essai)
        if hashlib.sha256(essai.read_bytes()).hexdigest() != EMPREINTE:
            essai.unlink()
            raise SystemExit("Le modèle téléchargé n'est pas celui attendu : rien n'a été gardé.")
        essai.rename(f)
    return f


def masque(rgb):
    """Part de sujet dans chaque point de la photo, de 0 (fond) à 1 (sujet)."""
    import onnxruntime as ort
    s = ort.InferenceSession(str(modele()), providers=["CPUExecutionProvider"])
    x = cv2.resize(rgb, (COTE, COTE), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    x = (x - np.array([.485, .456, .406], np.float32)) / np.array([.229, .224, .225], np.float32)
    y = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
    y = 1 / (1 + np.exp(-y))
    y = (y - y.min()) / (y.max() - y.min() + 1e-6)
    return cv2.resize(y.astype(np.float32), rgb.shape[1::-1], interpolation=cv2.INTER_CUBIC).clip(0, 1)
