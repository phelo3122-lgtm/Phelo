"""La même affiche A2, mais sans étoiles ni constellations (le ciel est « sorti » du papier)."""
import sys, datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo
sys.path.insert(0, str(Path(__file__).resolve().parents[5] / "boutique/carte-du-ciel"))
import numpy as np, carte_du_ciel as cc
vrai = np.load
np.load = lambda p, *a, **k: {n: v[:0] for n, v in vrai(p).items()} if str(p).endswith("etoiles.npz") else vrai(p, *a, **k)
im = cc.rendre(48.85341, 2.3488, dt.datetime(2025, 2, 14, 21, 30, tzinfo=ZoneInfo("Europe/Paris")), "Léa & Tom", "Le soir où tout a commencé", "Paris", "brun", "A2", 300, constellations=False)
im.save(sys.argv[1])
np.load = vrai
from PIL import Image
a, b = np.asarray(Image.open(sys.argv[2]).convert("RGB")).astype(int), np.asarray(im).astype(int)
d = (a - b); print(im.size, "différence hors du disque :", int(np.abs(d[4900:]).max()), "| pixels plus sombres avec étoiles :", float((d.min(-1) < -6).mean()))
