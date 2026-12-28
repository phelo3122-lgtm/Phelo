"""Données de la démo : vraies étoiles et constellations des 3 affiches, affiches sans étoiles (dessinées par la page) et affiches complètes.
   python donnees.py ../page"""
import json, math, sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "carte-du-ciel"))
import numpy as np
from PIL import Image
import carte_du_ciel as cc

S = Path(sys.argv[1]); S.mkdir(parents=True, exist_ok=True); N = 1700
AFFICHES = {
    "brun": dict(lat=48.85341, lon=2.3488, quand=(2025, 2, 14, 21, 30), noms="Léa & Tom", phrase="Le soir où tout a commencé", lieu="Paris"),
    "creme": dict(lat=43.29695, lon=5.38107, quand=(2024, 8, 3, 4, 12), noms="Inès", phrase="Le ciel de ta naissance", lieu="Marseille"),
    "bleu": dict(lat=45.74846, lon=4.84671, quand=(1999, 6, 21, 23, 45), noms="Maman", phrase="Le jour où tu m'as offert le monde", lieu="Lyon")}
et = np.load(cc.DONNEES / "etoiles.npz"); traits = json.loads((cc.DONNEES / "constellations.lines.json").read_text())["features"]
sortie = {}
for style, a in AFFICHES.items():
    quand = datetime(*a["quand"], tzinfo=ZoneInfo("Europe/Paris")); jj = cc.jour_julien(quand.astimezone(ZoneInfo("UTC")))
    alt, az = cc.horizontal(et["ra"], et["dec"], jj, a["lat"], a["lon"]); x, y = cc.projeter(alt, az)
    vus = np.where(alt > 0)[0]; vus = vus[np.argsort(et["mag"][vus])][:N]
    ray = 1.15 * 10 ** (-.15 * (et["mag"][vus] + 1))                 # en mm sur un A3, comme sur l'affiche imprimée
    etoiles = np.stack([x[vus] * 10000, y[vus] * 10000, ray * 1000], 1).round().astype(int)
    seg = []
    for f in traits:
        for ligne in f["geometry"]["coordinates"]:
            for (r0, d0), (r1, d1) in zip(ligne, ligne[1:]):
                r1 = r0 + (r1 - r0 + 180) % 360 - 180; u = np.linspace(0, 1, 4)
                al, zz = cc.horizontal(r0 + (r1 - r0) * u, d0 + (d1 - d0) * u, jj, a["lat"], a["lon"]); px, py = cc.projeter(al, zz)
                for k in range(3):
                    if al[k] > 0 and al[k + 1] > 0: seg.append([px[k], py[k], px[k + 1], py[k + 1]])
    seg = (np.array(seg) * 10000).round().astype(int)
    sortie[style] = dict(etoiles=etoiles.ravel().tolist(), traits=seg.ravel().tolist())
    print(style, len(etoiles), "étoiles (magnitude", round(float(et["mag"][vus[-1]]), 1), "),", len(seg), "traits")
    args = (a["lat"], a["lon"], quand, a["noms"], a["phrase"], a["lieu"], style, "A3")
    cc.rendre(*args, dpi=62).resize((720, 1018), Image.LANCZOS).save(S / f"affiche-{style}.webp", quality=88, method=6)
    vide = np.load(cc.DONNEES / "etoiles.npz")                       # même affiche, sans étoiles ni traits
    vrai = cc.np.load; cc.np.load = lambda *_: {"ra": vide["ra"][:0], "dec": vide["dec"][:0], "mag": vide["mag"][:0]}
    im = cc.rendre(*args, dpi=110, constellations=False); cc.np.load = vrai
    L, H = 1000, 1414; t = Image.new("RGBA", (L + 24, H + 24), (0, 0, 0, 0)); t.paste(im.resize((L, H), Image.LANCZOS).convert("RGBA"), (12, 12))   # marge vide : bords lisses
    t.save(S / f"vide-{style}.webp", quality=90, method=6, exact=True)
(S / "ciels.json").write_text("[\n" + ",\n".join(json.dumps(dict(style=k, **v), separators=(",", ":")) for k, v in sortie.items()) + "\n]\n")   # un ciel par ligne
for f in sorted(S.glob("*")): print(f.name, f.stat().st_size // 1024, "Ko")
