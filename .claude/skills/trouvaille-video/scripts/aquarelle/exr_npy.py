"""4. Images EXR du décor -> tableaux numpy (couleur prémultipliée, opacité, place du papier, lumière sur le papier).

  python exr_npy.py          (Python de Blender, 10 s)
"""
import cv2
import numpy as np
import OpenEXR

import reglages as g

D = g.F / "decor"
for f in sorted(D.glob("*.exr")):
    c = {}
    for part in OpenEXR.File(str(f), separate_channels=True).parts:
        for n, v in part.channels.items():
            c[n] = np.array(v.pixels, np.float32)
    q = lambda nom: np.stack([next(v for n, v in c.items() if n.startswith(nom) and n.endswith("." + k)) for k in "RGB"], -1)
    n = f.stem
    im = q("image"); al = next(v for k, v in c.items() if k.startswith("opaque"))
    print(n, im.shape, "p50", round(float(np.median(im)), 3), "max", round(float(im.max()), 2), "opaque", round(float(al.mean()), 3), flush=True)
    if n == "lumiere":
        im = cv2.GaussianBlur(im / .8, (0, 0), 1.2); print("  lumière moyenne", im.mean((0, 1)).round(3), "p99", np.percentile(im, 99, (0, 1)).round(3))
        np.save(D / "lumiere.npy", im.astype(np.float32))
    else:
        np.save(D / f"{n}.npy", im.astype(np.float32)); np.save(D / f"{n}-a.npy", al.astype(np.float32).clip(0, 1))
        if n == "cadre":
            np.save(D / "papier.npy", q("imprime").mean(-1).astype(np.float32).clip(0, 1))
