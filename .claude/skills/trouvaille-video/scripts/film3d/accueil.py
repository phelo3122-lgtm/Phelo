"""Fonds animés de la page d'accueil, à partir des films déjà montés : boucle sans coupure, sans son.

  python accueil.py mobile NU.mp4 SORTIE.mp4      film vertical sans titres (film.py --nu), recadré en 1080×1620
  python accueil.py carre CARRE.mp4 SORTIE.mp4    film carré (film.py --carre)

Boucle : les 18 dernières images se fondent dans les 18 premières, et le film commence à la 19e.
Téléphone : le titre et le bouton de la page occupent le bas. On coupe le haut du mur et on prolonge le
meuble sous l'image (reflet des lattes, caché par le dégradé) : l'affiche reste entière au-dessus du texte.
La mention « sans cadre » est dans le texte de la page, toujours visible.
Format 2:3 : Shopify limite la hauteur à 1080 points, une vidéo moins haute garde plus de largeur (720 au lieu de 648).
"""
import subprocess as sp
import sys

import cv2
import numpy as np

import film

K, FPS = 18, 24
HAUT, BAS = 394, 2014                                # bande du film gardée ; au-delà de 1920, reflet


def lire(f):
    c = cv2.VideoCapture(f); v = []
    while True:
        ok, a = c.read()
        if not ok:
            return v
        v.append(a[..., ::-1])


def recadre(x):
    reste = BAS - x.shape[0]
    return np.concatenate([x[HAUT:], x[-1:-reste - 1:-1]])


mode, entree, sortie = sys.argv[1:4]
v = lire(entree)
if mode == "mobile":
    v = [recadre(x) for x in v]
n = len(v)
h, l = v[0].shape[:2]
p = sp.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-video_size", f"{l}x{h}", "-framerate", str(FPS), "-i", "-",
              "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p",
              "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", sortie], stdin=sp.PIPE)
for i in range(K, n):
    x = v[i]
    if i >= n - K:
        a = float(film.lisse((i - (n - K) + 1) / (K + 1)))
        x = np.clip(np.rint((1 - a) * x.astype(np.float32) + a * v[i - (n - K)].astype(np.float32)), 0, 255).astype(np.uint8)
    p.stdin.write(np.ascontiguousarray(x).tobytes())
p.stdin.close(); p.wait()
print(sortie, l, "x", h, n - K, "images", round((n - K) / FPS, 2), "s")
