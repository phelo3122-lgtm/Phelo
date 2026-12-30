"""1. L'affiche, peinte par l'outil officiel des commandes (même code), mais gardée couche par couche.

  python couches.py          (Python du portrait, environ 1 min 15 ; + 40 s la première fois pour découper l'animal)
  python couches.py photo    refait seulement la photo et le petit tirage (10 s), après un changement de « nette » ou « tirage »

La somme des couches redonne exactement l'affiche vendue. `photo-x4.png` (cartes/nettete.py, zone « nette » de film.json) est
posée au même endroit que la peinture ; sans elle, la photo d'origine est utilisée.
"""
import datetime as dt
import inspect
import sys
import time

import cv2
import numpy as np

import reglages as g

sys.path[:0] = [str(g.PORTRAIT), str(g.PORTRAIT.parent)]
import commande_portrait as cp  # noqa: E402

p, A = cp.pc, g.R["affiche"]
W, CAP = 2480, {}
p.CAP = CAP


def greffer(f, *coupes):
    """Ajoute dans une fonction de l'outil officiel de quoi mettre une couche de côté, sans changer son résultat."""
    src = inspect.getsource(f)
    for a, b in coupes:
        assert src.count(a) == 1, f"{f.__name__} a changé dans portrait_ciel.py : « {a.strip()} » introuvable"
        src = src.replace(a, b)
    exec(compile(src, f.__name__, "exec"), p.__dict__)


greffer(p.ciel,
        ("    lignes = np.zeros((H, W), np.uint8)", "    CAP.update(ciel0=out.copy(), r=r.copy())\n    lignes = np.zeros((H, W), np.uint8)"),
        ("    blanc *= P.lis(m, .3, .7)", "    CAP.update(ex=cx + x * R, ey=cy + y * R, emag=np.asarray(et['mag']), evis=(alt > 0) & (et['mag'] <= 6.6) & (np.hypot(x, y) < .955), "
                                         "jj=jj, cx=cx, cy=cy, R=R, lat=lat, lon=lon)\n    blanc *= P.lis(m, .3, .7)\n    CAP['blanc'] = blanc.copy()"))
greffer(p.affiche,
        ("    gouttes(out, u, cx, cy, R, amb[\"ciel\"], graine + 90)",
         "    avant = out.copy(); gouttes(out, u, cx, cy, R, amb[\"ciel\"], graine + 90); CAP['gouttes'] = out / avant; avant = out.copy()"),
        ("    n, zones, infos, milieux", "    CAP['sol'] = out / avant\n    n, zones, infos, milieux"),
        ("    out = out * (1 - al[..., None]) + peint * al[..., None]",
         "    CAP.update(peint=peint.copy(), al=al.copy(), sans_sujet=out.copy(), M=M.copy())\n"
         "    out = out * (1 - al[..., None]) + peint * al[..., None]\n    CAP['sans_texte'] = out.copy()"))

t0 = time.time()
C = g.F / "couches"
fichier = g.F / A["photo"]
entiere = np.asarray(p.C.ouvrir_photo(str(fichier)).convert("RGB"))
# la photo telle quelle, au même cadre que la peinture
e0 = min(1.0, 3000 / max(entiere.shape))
brute = cv2.resize(entiere, None, fx=e0, fy=e0, interpolation=cv2.INTER_AREA) if e0 < 1 else entiere
c = [round(float(q) * s) for q, s in zip(A["cadre"].split(","), brute.shape[1::-1] * 2)] if A.get("cadre") else [0, 0, brute.shape[1], brute.shape[0]]
brute = brute[c[1]:c[3], c[0]:c[2]].copy()


def peinture():
    v = cp.ciel.lire(dict(prenoms=A["nom"], date=A["date"], heure=A["heure"], ville=A["ville"], phrase=A["phrase"]))
    if not (v["date"] and v["heure"] and v["lieu"]) or v["interdits"]:
        raise SystemExit(f"À corriger dans film.json : {v}")
    d, h, lieu = v["date"], v["heure"], v["lieu"]
    quand = dt.datetime(d["a"], d["m"], d["j"], h["h"], h["min"], tzinfo=cp.cc.ZoneInfo(lieu["fuseau"]))
    amb = next(s for m, s in cp.COULEURS if cp.cc.sans_accent(A["couleur"]).startswith(m))
    cache = g.F / "decoupe.npz"
    if cache.exists():
        from decoupe import sans_lisere
        k = np.load(cache)["k"]
        photo = sans_lisere(brute, k)
    else:
        photo, k = p.preparer(str(fichier), A.get("cadre", ""))
        np.savez_compressed(cache, k=k)
    im = p.affiche(photo, k, A["nom"], A["phrase"], lieu["lieu"], quand, lieu["lat"], lieu["lon"], amb, W, A.get("graine", 1))
    print(f"peinture : {time.time() - t0:.0f} s, {im.size}", flush=True)
    o8 = lambda x: (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)  # noqa: E731
    for n in ("ciel0", "gouttes", "sol", "peint", "sans_sujet", "sans_texte", "al", "blanc"):
        np.save(C / f"{n}.npy", o8(CAP[n]))
    np.save(C / "r.npy", CAP["r"].astype(np.float32))
    np.savez(C / "infos.npz", **{n: CAP[n] for n in ("ex", "ey", "emag", "evis", "jj", "cx", "cy", "R", "lat", "lon", "M")})
    np.save(C / "finale.npy", np.asarray(im.convert("RGB")))
    im.save(C / "finale.png")


def photo_nette():
    """La zone « nette » en quatre fois plus grand, avec les couleurs exactes de la photo (le logiciel les décale un peu)."""
    x4 = cv2.imread(str(g.F / "photo-x4.png")) if "nette" in g.R else None
    if x4 is None:
        return None
    x0, y0, x1, y1 = g.R["nette"]
    x4 = cv2.cvtColor(x4, cv2.COLOR_BGR2RGB).astype(np.float32)
    vraie = entiere[y0:y1, x0:x1].astype(np.float32)
    ecart = cv2.GaussianBlur(vraie - cv2.resize(x4, vraie.shape[1::-1], interpolation=cv2.INTER_AREA), (0, 0), 6)
    print("couleurs corrigées, écart moyen avant sur 255 :", round(float(np.abs(ecart).mean()), 2))
    return np.clip(x4 + cv2.resize(ecart, x4.shape[1::-1], interpolation=cv2.INTER_LINEAR), 0, 255)


def photo_au_cadre(x4):
    """La photo posée au même endroit que la peinture."""
    M = np.load(C / "infos.npz")["M"].astype(np.float64)
    H = round(W * 2 ** .5)
    o = cv2.warpAffine(brute, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    dans = cv2.warpAffine(np.full(brute.shape[:2], 255, np.uint8), M, (W, H)) > 250
    if x4 is not None:
        x0, y0 = g.R["nette"][:2]
        q = e0 / 4                                                 # un point de la photo nette -> photo préparée -> affiche
        N = (np.vstack([M, [0, 0, 1]]) @ np.float64([[q, 0, x0 * e0 + q / 2 - .5 - c[0]], [0, q, y0 * e0 + q / 2 - .5 - c[1]], [0, 0, 1]]))[:2]
        ph = cv2.warpAffine(x4, N, (W, H), flags=cv2.INTER_AREA if N[0, 0] < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        la = cv2.warpAffine(np.full(x4.shape[:2], 255, np.uint8), N, (W, H)) > 250
        f = lambda z: cv2.GaussianBlur(z, (0, 0), 6)  # noqa: E731
        print("photo nette contre photo d'origine, écart moyen sur 255 :", round(float(np.abs(f(ph) - f(o))[la].mean()), 2))
        # fondu de 90 unités entre les deux, seulement là où la photo d'origine continue
        dist = cv2.distanceTransform(np.pad((la | ~dans).astype(np.uint8), 1, constant_values=1), cv2.DIST_L2, 5)[1:-1, 1:-1]
        k = (np.clip(dist / 90, 0, 1) * (la | ~dans))[..., None]
        o = ph * k + o * (1 - k)
    # hors de la photo, elle est prolongée et de plus en plus floue (mur, herbe) : de la place pour le texte
    if not dans.all():
        k = np.load(g.F / "decoupe.npz")["k"].astype(np.float32)   # on prolonge le fond, jamais l'animal : sinon une patte « coule »
        fond = (cv2.dilate(k, np.ones((9, 9))) < .05).astype(np.float32)
        moyenne = cv2.GaussianBlur(brute * fond[..., None], (0, 0), 40) / np.maximum(cv2.GaussianBlur(fond, (0, 0), 40), 1e-3)[..., None]
        m = cv2.GaussianBlur(1 - fond, (0, 0), 3)[..., None]
        z = cv2.warpAffine((brute * (1 - m) + moyenne * m).astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        dist = cv2.distanceTransform((~dans).astype(np.uint8), cv2.DIST_L2, 5)
        t = np.clip(dist / 10, 0, 1)[..., None]
        o = o * (1 - t) + z * t
        for s in (12, 30, 70):
            flou = cv2.GaussianBlur(cv2.resize(o, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), s / 4)
            f = np.clip((dist - s * .6) / (2.2 * s), 0, 1)[..., None]
            o = o * (1 - f) + cv2.resize(flou, (W, H), interpolation=cv2.INTER_CUBIC) * f
        o += np.where(dans[..., None], 0, np.random.default_rng(2).normal(0, 1.6, (H, W, 1)))
    np.save(C / "photo.npy", np.clip(o + .5, 0, 255).astype(np.uint8))


def tirage(x4):
    """Le petit tirage posé devant le cadre."""
    x, y, l = g.R["tirage"]
    im, haut = entiere, round(l * .1008 / .0982)
    if x4 is not None:
        a, b, d, h = g.R["nette"]
        if x >= a and y >= b and x + l <= d and y + haut <= h:
            im, x, y, l, haut = x4, 4 * (x - a), 4 * (y - b), 4 * l, 4 * haut
    z = im[y:y + haut, x:x + l].astype(np.float32)
    if z.shape[0] < haut or z.shape[1] < l:
        raise SystemExit(f"« tirage » dépasse la photo ({im.shape[1]} x {im.shape[0]})")
    z = cv2.resize(z, (1200, 1232), interpolation=cv2.INTER_AREA if l > 1200 else cv2.INTER_CUBIC)
    cv2.imwrite(str(g.F / "tirage.png"), cv2.cvtColor(np.clip(z + .5, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))


if sys.argv[1:] != ["photo"]:
    peinture()
x4 = photo_nette()
photo_au_cadre(x4)
tirage(x4)
print(f"couches : {time.time() - t0:.0f} s")
