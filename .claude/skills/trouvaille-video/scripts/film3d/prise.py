"""Géométrie partagée : place de l'affiche, chemin de la caméra, calendrier. Sans Blender (sert aussi aux étoiles)."""
import math
import numpy as np

FPS = 24
DUREE = 10.25
W, H = 1080, 1920

# ---------- l'affiche A2, posée sur le meuble (z = 0), appuyée au mur (y = 0) ----------
LARG, HAUT = .420, .594                      # papier visible
CADRE, PROF = .018, .022                     # largeur et profondeur des baguettes
INCL = math.radians(4.5)
U = np.array([1., 0, 0])
V = np.array([0, math.sin(INCL), math.cos(INCL)])
N = np.array([0, -math.cos(INCL), math.sin(INCL)])
PIED = np.array([0, -(HAUT + 2 * CADRE) * math.sin(INCL) - .003, 0])     # arête arrière du bas du cadre
RETRAIT = .006                               # le papier est en retrait de la face avant du cadre
ORIG = PIED + V * CADRE + N * (PROF - RETRAIT)                            # milieu du bas du papier

BOUGIE = np.array([-.306, -.181, .047])      # pied du pot de la bougie
FLAMME = BOUGIE + np.array([.0012, 0, .0590])  # base de la flamme (dessinée avec les étoiles, pour bouger)

ECH = 420 / 297
R_CARTE = .122 * ECH                         # rayon du ciel imprimé
V_CARTE = HAUT - .158 * ECH                  # hauteur de son centre au-dessus du bas du papier


def papier(u, v, w=0.0):
    """Point du monde : u vers la droite, v vers le haut (mètres sur le papier), w vers la pièce."""
    u, v, w = (np.asarray(a, float)[..., None] for a in np.broadcast_arrays(u, v, w))
    return ORIG + u * U + v * V + w * N


def ciel(x, y, w=0.0):
    """Point de la carte (x, y dans le disque unité, y vers le bas comme sur l'image) → monde."""
    return papier(np.asarray(x) * R_CARTE, V_CARTE - np.asarray(y) * R_CARTE, w)


# ---------- caméra ----------
def lisse(x):
    x = np.clip(x, 0, 1)
    return x * x * x * (x * (6 * x - 15) + 10)


def camera(t):
    """Position, point visé, roulis (rad), focale (mm), distance de netteté (m), ouverture f/."""
    d = ciel(.02, .36)                        # Orion
    a_pos, a_vis = d + np.array([-.055, -.150, -.115]), d + np.array([.012, 0, .012])
    b_pos, b_vis = np.array([.10, -2.02, .52]), np.array([.012, -.05, .322])
    g = .05 * t                               # dérive lente au départ
    a_pos = a_pos + np.array([.030, .002, .018]) * g / .1 * .6
    a_vis = a_vis + np.array([.026, 0, .012]) * g / .1 * .6
    s = float(lisse((t - 1.7) / 4.3))
    # le recul part d'abord vers l'arrière, puis monte
    arc = np.array([-.16, 0, -.05]) * math.sin(math.pi * s)
    log = math.exp((1 - s) * math.log(.19) + s * math.log(2.0))           # distance : recul géométrique
    dirA, dirB = a_pos - a_vis, b_pos - b_vis
    dr = dirA / np.linalg.norm(dirA) * (1 - s) + dirB / np.linalg.norm(dirB) * s
    vis = a_vis * (1 - s ** .8) + b_vis * s ** .8
    pos = vis + dr / np.linalg.norm(dr) * log + arc * min(1, log / 1.2)
    # avance très lente à la fin
    x = max(t - 5.2, 0.0)
    fin = (x * x / 3 if x < 1.5 else x - .75) / (DUREE - 5.95)
    vis = vis + np.array([0, 0, .028 * fin])
    pos = pos + (vis - pos) * .115 * fin
    # main légère
    k = .35 + .65 * s
    tremble = np.array([math.sin(1.9 * t + .4) + .5 * math.sin(4.3 * t), .4 * math.sin(1.3 * t + 2), math.sin(2.3 * t + 1.7) + .4 * math.sin(5.1 * t + .3)])
    pos = pos + tremble * .0012 * k * min(1, log)
    roulis = math.radians(-5 * (1 - s) + .25 * math.sin(1.1 * t) * s)
    # netteté : sur l'affiche, le long de l'axe de visée
    axe = (vis - pos) / np.linalg.norm(vis - pos)
    net = float(np.dot(ORIG - pos, N) / np.dot(axe, N))
    ouv = float(np.exp((1 - s) * math.log(4.5) + s * math.log(2.9)))
    return pos, vis, roulis, 50.0, abs(net), ouv


def base(t):
    """Axes de la caméra : droite, haut, avant."""
    pos, vis, ro, foc, net, ouv = camera(t)
    av = (vis - pos) / np.linalg.norm(vis - pos)
    dr = np.cross(av, [0, 0, 1.]); dr /= np.linalg.norm(dr)
    ha = np.cross(dr, av)
    c, s = math.cos(ro), math.sin(ro)
    return pos, dr * c + ha * s, ha * c - dr * s, av


def projeter(P, t, l=W, h=H):
    """Points du monde → pixels, profondeur, rayon du flou de mise au point (pixels)."""
    pos, dr, ha, av = base(t)
    _, _, _, foc, net, ouv = camera(t)
    d = np.asarray(P) - pos
    z = d @ av
    f = foc / 36 * h
    zz = np.maximum(z, 1e-4)
    x, y = l / 2 + f * (d @ dr) / zz, h / 2 - f * (d @ ha) / zz
    flou = foc / 1000 / ouv * np.abs(z - net) / (zz * net) * f / 2
    return x, y, z, flou


if __name__ == "__main__":
    for t in np.arange(0, DUREE + .01, .5):
        p, v, r, f, n, o = camera(t)
        print(f"{t:4.1f} s  pos {np.round(p, 3)}  vise {np.round(v, 3)}  net {n:.3f} m  f/{o:.1f}")
