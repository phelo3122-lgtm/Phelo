"""Texture du mur (enduit à la chaux), préparée une fois : couleur + relief, 2,6 m de côté."""
import numpy as np, cv2, sys
n, cote = 4096, 2.6
r = np.random.default_rng(3)
f = np.fft.fftfreq(n, 1 / n)[:, None] ** 2 + np.fft.rfftfreq(n, 1 / n)[None] ** 2
f = np.sqrt(f); f[0, 0] = 1
def bruit(bas, haut, pente):
    s = np.fft.rfft2(r.standard_normal((n, n)).astype(np.float32))
    b = np.fft.irfft2(s * (1 / f ** pente) * np.exp(-(bas / f) ** 4) * np.exp(-(f / haut) ** 2), (n, n))
    return (b / b.std()).astype(np.float32)
grand, moyen, fin = bruit(1.5, 9, 1.4), bruit(14, 170, 1.55), bruit(170, 1500, 1.0)
# coups de taloche : étirés dans une direction qui tourne lentement
k = np.zeros((41, 41), np.float32); cv2.line(k, (4, 28), (36, 12), 1, 3); k /= k.sum()
tal = cv2.filter2D(moyen, -1, k); tal /= tal.std()
h = .55 * tal + .45 * moyen + .20 * fin
creux = np.clip(fin * .6 + moyen * .5 - 2.1, 0, 1)         # petites bulles de l'enduit
h = h - 1.5 * creux
h = (h - h.min()) / (h.max() - h.min())
cv2.imwrite(sys.argv[1] + "/mur-relief.png", (h * 65535).astype(np.uint16))
c0, c1 = np.array([205, 183, 158.]), np.array([224, 206, 184.])
m = np.clip(.5 + .20 * grand + .07 * moyen, 0, 1)[..., None]
c = c0 * (1 - m) + c1 * m - 22 * creux[..., None]
cv2.imwrite(sys.argv[1] + "/mur-couleur.png", np.clip(c, 0, 255).astype(np.uint8)[..., ::-1])
