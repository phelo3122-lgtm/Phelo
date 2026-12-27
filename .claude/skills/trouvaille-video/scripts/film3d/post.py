"""Lecture des rendus, étalonnage AgX."""
import glob, os
from pathlib import Path
import numpy as np
import OpenEXR
import PyOpenColorIO as OCIO
import cv2
from importlib.util import find_spec

GROUPES = ("lune", "bougie", "lampe", "halo", "piece", "nuit")
_c = OCIO.Config.CreateFromFile(str(next(Path(find_spec("bpy").origin).parent.glob("*/datafiles/colormanagement/config.ocio"))))


def _proc(vue="AgX", look="AgX - Medium High Contrast"):
    d = OCIO.DisplayViewTransform(src="Linear Rec.709", display="sRGB", view=vue, looksBypass=False)
    g = OCIO.GroupTransform()
    if look:
        g.appendTransform(OCIO.LookTransform(src="Linear Rec.709", dst="Linear Rec.709", looks=look))
    g.appendTransform(d)
    return _c.getProcessor(g).getDefaultCPUProcessor()


_P = {}


def etalonner(lin, look="AgX - Medium High Contrast"):
    """Image linéaire (h, l, 3) → affichage 0 à 1."""
    if look not in _P:
        _P[look] = _proc(look=look)
    x = np.ascontiguousarray(np.maximum(lin, 0).astype(np.float32)).copy()
    _P[look].applyRGB(x)
    return np.clip(x, 0, 1)


def charger(chemin):
    f = OpenEXR.File(str(chemin), separate_channels=True)
    d = {}
    for part in f.parts:
        for n, c in part.channels.items():
            d[n] = np.array(c.pixels, np.float32)
    out = {}
    for g in GROUPES + ("imprime",):
        k = [n for n in d if n.split(".")[0].endswith(g) or ("." + g + ".") in n or n.startswith(g + ".")]
        if k:
            out[g] = np.stack([next(d[n] for n in k if n.endswith("." + c)) for c in "RGB"], -1)
    if not out:
        z = next(iter(d.values()))
        return z
    return out


def sauver(chemin, img01):
    cv2.imwrite(str(chemin), (np.clip(img01, 0, 1) * 255 + .5).astype(np.uint8)[..., ::-1])


if __name__ == "__main__":
    import sys
    print([l.getName() for l in _c.getLooks()][:12]); print(list(_c.getViews("sRGB"))[:9])
    f = OpenEXR.File(sys.argv[1], separate_channels=True)
    print([(i, list(p.channels)[:24]) for i, p in enumerate(f.parts)])
    g = charger(sys.argv[1])
    v = []
    for k in GROUPES:
        m = float(np.percentile(g[k].mean(-1), 99)); print(k, "99 % :", round(m, 4), "moyenne", round(float(g[k].mean()), 4))
        x = etalonner(g[k] * (.8 / max(m, 1e-6)))
        x = (x * 255).astype(np.uint8).copy()
        cv2.putText(x, k, (8, 30), 0, .9, (255, 255, 0), 2); v.append(x / 255.)
    sauver(sys.argv[2], np.hstack(v))
