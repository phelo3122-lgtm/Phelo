"""Contrôle du mouvement : écart entre images successives, images figées, à-coups (sur la vidéo finie)."""
import subprocess as sp, sys
import numpy as np
f, l, h = sys.argv[1], 180, 320
v = np.frombuffer(sp.run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"scale={l}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout, np.uint8).reshape(-1, h, l).astype(np.float32)
d = np.abs(np.diff(v, axis=0)).mean((1, 2))
lum = v.mean((1, 2))
print(len(v), "images | écart moyen", d.mean().round(2), "| min", d.min().round(3), "| max", d.max().round(2))
m = np.array([np.median(d[max(0, i - 3):i + 4]) for i in range(len(d))])
for i in np.flatnonzero((d > 1.9 * m + .4) | (d < .4 * m)):
    print(f"  à-coup possible entre {i / 24:.2f} et {(i + 1) / 24:.2f} s : {d[i]:.2f} (voisins {m[i]:.2f})")
s = np.diff(lum, 2)
for i in np.flatnonzero(np.abs(s) > 1.2):
    print(f"  saut de lumière vers {(i + 1) / 24:.2f} s : {s[i]:+.2f}")
