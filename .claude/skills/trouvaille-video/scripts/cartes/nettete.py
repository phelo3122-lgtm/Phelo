"""Rend nette une photo du fournisseur : agrandissement ×4 par Real-ESRGAN (realesrgan-x4plus).

Tourne sur le processeur (ncnn, sans carte graphique), par tuiles. Compter environ 70 s pour
une zone de 436×765 px avec 4 cœurs. Le résultat sert ensuite à l'affichage en le RÉDUISANT :
une photo agrandie à l'écran paraît floue, une photo réduite reste nette.

Modèle (licence BSD-3, usage commercial permis), à télécharger une fois :
  https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-ubuntu.zip
  → dossier models/ (realesrgan-x4plus.param et .bin). Paquet Python : pip install ncnn

Usage : nettete.py <dossier_models> <photo> <sortie.png> [x0 y0 x1 y1]
  x0 y0 x1 y1 : zone à garder (px de la photo d'origine), par exemple la cloche sans la boîte
  du fournisseur. Exemple fleur éternelle : 130 0 566 765.
"""
import sys
import time

import cv2 as cv
import ncnn
import numpy as np

if len(sys.argv) not in (4, 8):
    sys.exit(__doc__)
d, entree, sortie = sys.argv[1], sys.argv[2], sys.argv[3]
im = cv.imread(entree, cv.IMREAD_COLOR)
if im is None:
    sys.exit(f"Photo illisible : {entree}")
if len(sys.argv) == 8:
    x0, y0, x1, y1 = map(int, sys.argv[4:8])
    im = im[y0:y1, x0:x1]
rgb = cv.cvtColor(im, cv.COLOR_BGR2RGB).astype(np.float32) / 255.0
h, w = rgb.shape[:2]
net = ncnn.Net()
net.opt.use_vulkan_compute = False
net.opt.num_threads = 4
net.load_param(f"{d}/realesrgan-x4plus.param")
net.load_model(f"{d}/realesrgan-x4plus.bin")
T, PAD, S = 192, 12, 4            # tuile, bord recouvert (évite les coutures), facteur
out = np.zeros((h * S, w * S, 3), np.float32)
t0 = time.time()
for ty in range(0, h, T):
    for tx in range(0, w, T):
        ax0, ay0 = max(0, tx - PAD), max(0, ty - PAD)
        ax1, ay1 = min(w, tx + T + PAD), min(h, ty + T + PAD)
        tuile = np.ascontiguousarray(rgb[ay0:ay1, ax0:ax1].transpose(2, 0, 1))
        ex = net.create_extractor()
        ex.input("data", ncnn.Mat(tuile))
        _, o = ex.extract("output")
        o = np.array(o).transpose(1, 2, 0)
        bx0, by0 = (tx - ax0) * S, (ty - ay0) * S
        bw, bh = (min(w, tx + T) - tx) * S, (min(h, ty + T) - ty) * S
        out[ty * S:ty * S + bh, tx * S:tx * S + bw] = o[by0:by0 + bh, bx0:bx0 + bw]
    print(f"  ligne {ty}/{h}  {time.time() - t0:.0f} s", flush=True)
out = np.clip(out * 255 + .5, 0, 255).astype(np.uint8)
cv.imwrite(sortie, cv.cvtColor(out, cv.COLOR_RGB2BGR))
print(f"{entree} → {sortie} {out.shape[1]}×{out.shape[0]} en {time.time() - t0:.0f} s")
