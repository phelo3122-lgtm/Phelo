"""2. À quel instant l'eau, la couleur, les étoiles et l'encre arrivent sur chaque point de l'affiche, puis les réductions.

  python champs.py          (Python du portrait, 10 s ; à refaire après chaque changement d'horaire dans film.json)
  python champs.py photo    seulement la photo, après « couches.py photo » (2 s)
"""
import json
import sys
import time

import cv2
import numpy as np

import reglages as g_

sys.path.insert(0, str(g_.PORTRAIT))
import portrait_ciel as p  # noqa: E402

P, C_ = p.P, p.C
D, N, cal = g_.F / "couches", g_.F / "niveaux", g_.R
NIVEAUX = (1, .62, .42, .3)                                    # tailles gardées, de la vue de près à la vue de loin
L = lambda n: np.load(D / (n + ".npy"))
t0 = time.time(); dit = lambda *a: print(f"{time.time() - t0:5.1f} s", *a, flush=True)
W, H = 2480, 3507
petit = lambda x, e: x if e == 1 else cv2.resize(x, (round(W * e), round(H * e)), interpolation=cv2.INTER_AREA)  # noqa: E731
if sys.argv[1:] == ["photo"]:
    for e in NIVEAUX:
        np.save(N / f"photo-{round(e * 100)}.npy", petit(L("photo"), e))
    dit("photo réduite")
    sys.exit()
I = np.load(D / "infos.npz"); cx, cy, R = float(I["cx"]), float(I["cy"]), float(I["R"])
g = 11
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
pt = lambda e, o, s: cv2.resize(P.bruit(H // 4 + 1, W // 4 + 1, e / 4, o, s), (W, H), interpolation=cv2.INTER_CUBIC)      # bruit large, calculé en petit
al = L("al").astype(np.float32) / 255

# 1. l'eau part du museau et s'étale
ox, oy = cal["goutte"]
base = np.hypot(xx - ox, (yy - oy) * .93)
pres = np.clip(base / 520, 0, 1)
D1 = base + pt(560, 3, g) * 210 * pres + pt(170, 3, g + 1) * 95 * pres ** .6 + P.bruit(H, W, 62, 2, g + 2) * 13 * np.clip(base / 90, .15, 1)
D1 += 120 * (1 - cv2.GaussianBlur(al, (0, 0), 16)) * pres
D1 = D1.astype(np.float32)
loin = np.clip((base - 260) / 500, 0, 1).astype(np.float32)              # bord fin près du museau, plus rond au loin
D1 = cv2.GaussianBlur(D1, (0, 0), 4.0) * (1 - loin) + cv2.GaussianBlur(D1, (0, 0), 17.0) * loin
np.save(D / "D1.npy", D1)
au = P.bruit(H, W, 210, 4, g + 21)
tache = (.70 * pt(230, 4, g + 20) + .38 * P.bruit(H, W, 55, 3, g + 22) - .13 * np.exp(-(np.abs(au - .10) / .045) ** 2)).astype(np.float32)
np.save(D / "tache.npy", tache); dit("eau")

# 2. le ciel s'ouvre derrière l'animal
r = L("r")
D2 = r + (.20 * pt(300, 3, g + 5) + .085 * pt(90, 3, g + 6) + .012 * P.bruit(H, W, 40, 2, g + 7)) * np.clip((1.02 - r) / .45, 0, 1)
D2 = cv2.GaussianBlur(D2.astype(np.float32), (0, 0), 2.0)
np.save(D / "D2.npy", D2.astype(np.float32)); dit("ciel")

# 3. étoiles et constellations : une heure d'arrivée par point
a, b = cal["ciel"]; e0, e1 = cal["etoiles"]; c0, c1 = cal["traits"]
rng = np.random.default_rng(4)
Tb = np.full((H, W), 99, np.float32)
jj, lat, lon = float(I["jj"]), float(I["lat"]), float(I["lon"])
lignes = []
for ft in json.loads((C_.DONNEES / "constellations.lines.json").read_text())["features"]:
    for ligne in ft["geometry"]["coordinates"]:
        seg = []
        for (r0, d0), (r1, d1) in zip(ligne, ligne[1:]):
            r1 = r0 + (r1 - r0 + 180) % 360 - 180
            v = np.linspace(0, 1, 25)
            alt, az = C_.horizontal(r0 + (r1 - r0) * v, d0 + (d1 - d0) * v, jj, lat, lon)
            x, y = C_.projeter(alt, az)
            q = np.stack([cx + x * R, cy + y * R], 1)[(alt > 0) & (np.hypot(x, y) < .955)]
            if len(q) > 1:
                seg.append(q)
        if seg:
            lignes.append(seg)
for seg in lignes:
    lg = [np.hypot(*np.diff(q, axis=0).T).sum() for q in seg]
    m = np.concatenate(seg).mean(0)
    d = c0 + (c1 - c0 - .55) * np.clip(.15 + .75 * np.hypot(*(m - (cx, cy))) / R + rng.uniform(-.15, .15), 0, 1)
    dur, fait, tot = min(.75, .25 + sum(lg) / 1500), 0, sum(lg)
    for q, l_ in zip(seg, lg):
        k = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
        for i in range(len(q) - 1):
            cv2.line(Tb, tuple(int(v * 16) for v in q[i]), tuple(int(v * 16) for v in q[i + 1]), float(d + dur * (fait + k[i]) / tot), 9, cv2.LINE_8, 4)
        fait += l_
ex, ey, mag, vis = I["ex"], I["ey"], I["emag"], I["evis"]
rr = np.hypot(ex - cx, ey - cy) / R
brillantes = []
for j in sorted(np.where(vis)[0], key=lambda j: -mag[j]):
    q = float(mag[j]); ray = max(.12, 1.25 * 10 ** (-.15 * (q + 1))) * R / 122 * 1.15
    t = e0 + (e1 - e0) * np.clip(.10 + .55 * rr[j] + .45 * rng.random() - (.12 if q < 2.5 else 0), 0, 1)
    if not (0 <= ex[j] < W and 0 <= ey[j] < H):
        continue
    cv2.circle(Tb, (int(ex[j] * 16), int(ey[j] * 16)), int(max(ray * (3.2 if q < 2.3 else 1.6), 2.5) * 16), float(t), -1, cv2.LINE_8, 4)
    if q < 3.1 and al[int(ey[j]), int(ex[j])] < .1:
        brillantes.append((float(ex[j]), float(ey[j]), q, float(t)))
np.save(D / "Tb.npy", Tb); (D / "brillantes.json").write_text(json.dumps(brillantes)); dit("étoiles", int(vis.sum()), "brillantes", len(brillantes), "traits", len(lignes))

# 4. éclaboussures : chacune arrive quand le ciel passe
go = L("gouttes").astype(np.float32).min(-1) / 255
n, zo, inf, mil = cv2.connectedComponentsWithStats((go < .985).astype(np.uint8), connectivity=8)
Tg = np.full((H, W), 99, np.float32)
di = np.hypot(*(mil - (cx, cy)).T) / R
tg = a + (b - a) * np.clip(.35 + 1.1 * (di - 1) + rng.uniform(-.12, .30, n), 0, 1.15); tg[0] = 99
Tg = tg[zo].astype(np.float32); Tg[zo == 0] = a
Tg = np.minimum(Tg, 99); np.save(D / "Tg.npy", Tg); dit("éclaboussures", n - 1)

# 5. le lavis au sol, et l'encre des textes
s0, s1 = cal["sol"]
Ts = s0 + (s1 - s0) * np.clip(np.abs(xx - W / 2) / (.42 * W) + .25 * pt(240, 3, g + 9), 0, 1)
np.save(D / "Ts.npy", Ts.astype(np.float32))
mm = W / 297
fin, sans = L("finale").astype(np.int16), L("sans_texte").astype(np.int16)
enc = np.abs(fin - sans).max(-1) > 3
Tt = np.full((H, W), 99, np.float32)
rangs = [(300, 350.5, *cal["prenom"]), (350.5, 364, *cal["phrase"]), (364, 374, cal["phrase"][1] - .1, cal["phrase"][1] + .15), (374, 385, *cal["date"]), (385, 420, cal["date"][0] + .15, cal["date"][1] + .15)]
for y0, y1, d, f in rangs:
    y0, y1 = int(y0 * mm), min(int(y1 * mm), H)
    q = enc[y0:y1]
    xs = np.where(q.any(0))[0]
    pen = .22 * (yy[y0:y1] - y1) if (d, f) == tuple(cal["prenom"]) else 0
    u = (xx[y0:y1] + pen - xs.min()) / (xs.max() - xs.min())
    Tt[y0:y1] = d + (f - d) * np.clip(u, -.1, 1.1)
np.save(D / "Tt.npy", Tt); dit("textes")

# écart entre la somme des couches et l'affiche vendue (petits trous entre les pattes)
papier = p.hexa(p.PAPIER)
ci, bl = L("ciel0").astype(np.float32) / 255, L("blanc").astype(np.float32)[..., None] / 255
fond = (ci * (1 - bl) + p.hexa("#FFFDF8") * bl) * (L("gouttes").astype(np.float32) / 255) * (L("sol").astype(np.float32) / 255)
ec = np.abs(fond - L("sans_sujet").astype(np.float32) / 255).max(-1) * (1 - al)
dit("points différents de l'affiche vendue :", int((ec > .02).sum()), "au plus", round(float(ec.max()), 3))

# ces petits trous appartiennent à l'animal : ils sont peints avec lui
trou = cv2.GaussianBlur((ec > .02).astype(np.float32), (0, 0), 1.2); trou = np.clip(trou * 3, 0, 1)
al8, pe8, stx = L("al"), L("peint"), L("sans_texte")
a2 = np.maximum(al8.astype(np.float32) / 255, trou)
pe2 = np.where(trou[..., None] > .02, stx, pe8).astype(np.uint8)
np.save(D / "al2.npy", (a2 * 255 + .5).astype(np.uint8)); np.save(D / "peint2.npy", pe2)
gros = cv2.GaussianBlur(a2, (0, 0), 14)                                    # pas d'étoile qui brille sur l'animal ni entre ses pattes
brillantes = [q for q in brillantes if gros[int(q[1]), int(q[0])] < .12]
(D / "brillantes.json").write_text(json.dumps(brillantes)); dit("brillantes gardées", len(brillantes))

# 6. réductions : la même chose en plus petit, pour les vues larges
PH, PE, SS = L("photo"), L("peint2"), L("sans_sujet")
for e in NIVEAUX:
    red = lambda x: petit(x, e)  # noqa: E731
    pre = lambda T, c: red((np.minimum(T, 90) * (c + 1e-4)).astype(np.float32)) / np.maximum(red((c + 1e-4).astype(np.float32)), 1e-9)
    out = dict(photo=red(PH), peint=red(PE), al=red(L("al2")), ciel=red(L("ciel0")), gouttes=red(L("gouttes")), sol=red(L("sol")), fin=red(L("finale")), sans=red(L("sans_texte")), sujet=red(SS),
               blanc=red(L("blanc")), D1=red(D1.astype(np.float32)), D2=red(D2.astype(np.float32)), Tb=pre(Tb, bl[..., 0]), Tg=pre(Tg, 1 - go), Ts=red(Ts.astype(np.float32)), Tt=pre(Tt, enc.astype(np.float32)), tache=red(tache))
    for k, v in out.items():
        np.save(N / f"{k}-{round(e * 100)}.npy", v if v.dtype == np.uint8 else v.astype(np.float32))
    dit("niveau", e)
