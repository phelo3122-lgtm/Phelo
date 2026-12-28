"""La Lune telle qu'elle était à une date donnée : phase, inclinaison du Soleil et balancement (libration) réels.

    from lune import etat, rendre_lune
    e = etat(datetime avec fuseau horaire)      # phase, éclairement, position du Soleil…
    a = rendre_lune(e, 1200)                    # tableau 1200 × 1200 : lumière (0 à 1) et sol (0 à 1)

Données (domaine public, USGS et NASA, voir donnees/SOURCES.txt) : couleur du sol de la sonde Clementine,
relief mesuré par le laser LOLA de la sonde LRO. Calcul des positions : paquet `ephem`.
Le nord de la Lune est en haut, comme on la voit depuis la France quand elle est au plus haut.
"""
import datetime as dt
import functools
import math
from pathlib import Path

import numpy as np

DONNEES = Path(__file__).resolve().parent / "donnees"
RAYON = 1737400.0                                   # mètres


def etat(quand: dt.datetime) -> dict:
    """État de la Lune vue du centre de la Terre. `quand` doit avoir un fuseau horaire."""
    import ephem
    if quand.tzinfo is None:
        raise ValueError("la date doit avoir un fuseau horaire")
    d = ephem.Date(quand.astimezone(dt.timezone.utc).replace(tzinfo=None))
    lune, soleil = ephem.Moon(), ephem.Sun()
    lune.compute(d, epoch=d)
    soleil.compute(d, epoch=d)
    ecart = math.degrees(ephem.Ecliptic(lune, epoch=d).lon - ephem.Ecliptic(soleil, epoch=d).lon) % 360
    return dict(
        cycle=ecart,                                # 0 = nouvelle Lune, 90 = premier quartier, 180 = pleine Lune, 270 = dernier quartier
        eclairee=float(lune.phase),                 # part éclairée du disque, en %
        lib_lon=math.degrees(lune.libration_long), lib_lat=math.degrees(lune.libration_lat),
        soleil_lon=90 - math.degrees(lune.colong), soleil_lat=math.degrees(lune.subsolar_lat),
        ra=math.degrees(lune.ra), dec=math.degrees(lune.dec),
    )


def nom_phase(cycle: float) -> str:
    """Les 4 grandes phases portent leur nom pendant une journée (12 heures avant et après l'instant exact)."""
    for centre, nom in ((0, "nouvelle Lune"), (90, "premier quartier"), (180, "pleine Lune"), (270, "dernier quartier"), (360, "nouvelle Lune")):
        if abs(cycle - centre) <= 6.1:              # la Lune avance d'environ 12,2° par jour par rapport au Soleil
            return nom
    return ("premier croissant", "gibbeuse croissante", "gibbeuse décroissante", "dernier croissant")[int(cycle // 90)]


@functools.lru_cache(maxsize=2)
def cartes(cote_utile):
    """Sol (0 à 1), pente vers l'est et pente vers le nord, pour les longitudes et latitudes de -90° à 90°.
    Les cartes sont réduites à la finesse utile : sans cela, une petite Lune serait pleine de points parasites."""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    def ouvrir(nom, mode):
        im = Image.open(DONNEES / nom).convert(mode)
        return im.resize((cote_utile, cote_utile), Image.LANCZOS) if cote_utile < im.width else im
    sol = np.asarray(ouvrir("lune-sol.webp", "L"), np.float32) / 255
    pentes = np.asarray(ouvrir("lune-pentes.webp", "RGB"), np.float32)
    # pente = tangente de l'angle ; rangée en racine carrée pour garder les pentes douces des mers
    v = (pentes[..., :2] - 128) / 127
    p = np.sign(v) * v * v * 1.2
    return sol, p[..., 0], p[..., 1]


def echantillon(carte, lon, lat):
    """Valeur de la carte à ces longitudes et latitudes (degrés), entre les points voisins."""
    n = carte.shape[0]
    x = np.clip((lon + 90) * n / 180 - .5, 0, n - 1.001)
    y = np.clip((90 - lat) * n / 180 - .5, 0, n - 1.001)
    i, j = y.astype(np.int32), x.astype(np.int32)
    fy, fx = (y - i).astype(np.float32), (x - j).astype(np.float32)
    return ((carte[i, j] * (1 - fx) + carte[i, j + 1] * fx) * (1 - fy) + (carte[i + 1, j] * (1 - fx) + carte[i + 1, j + 1] * fx) * fy)


def direction(lon, lat):
    lon, lat = math.radians(lon), math.radians(lat)
    return np.array([math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)], np.float32)


def rendre_lune(e: dict, cote: int, relief: float = 1.6):
    """Renvoie (lumiere, sol, bord) : trois tableaux cote × cote, de 0 à 1. `bord` = opacité du disque (contour lissé)."""
    c = (np.arange(cote, dtype=np.float32) + .5) * 2 / cote - 1
    u, v = np.meshgrid(c, -c)
    r2 = u * u + v * v
    bord = np.clip((1 - np.sqrt(r2)) * cote / 2 + .5, 0, 1)
    k = 1 / np.sqrt(np.maximum(r2, 1))              # hors du disque : prendre le point du bord
    u, v = u * k * .99999, v * k * .99999
    w = np.sqrt(np.maximum(1 - u * u - v * v, 0))
    vue = direction(e["lib_lon"], e["lib_lat"])     # vers la Terre
    droite = np.array([-math.sin(math.radians(e["lib_lon"])), math.cos(math.radians(e["lib_lon"])), 0], np.float32)
    haut = np.cross(vue, droite)
    p = u[..., None] * droite + v[..., None] * haut + w[..., None] * vue
    lon, lat = np.degrees(np.arctan2(p[..., 1], p[..., 0])), np.degrees(np.arcsin(np.clip(p[..., 2], -1, 1)))
    sol, est, nord = (echantillon(x, lon, lat) for x in cartes(int(cote * 180 / 114.6 * 1.25) // 64 * 64 + 64))
    # tout au bord, on voit le sol presque à plat : le relief s'efface (et rien n'est inventé au-delà des mesures)
    doux = np.clip(w / .45, 0, 1) ** 1.5 * np.clip((90 - np.abs(lon)) / 2, 0, 1)
    est, nord = est * doux, nord * doux
    cl = np.maximum(np.hypot(p[..., 0], p[..., 1]), 1e-4)
    e_est = np.stack([-p[..., 1] / cl, p[..., 0] / cl, np.zeros_like(cl)], -1)
    e_nord = np.cross(p, e_est)
    n = p - relief * (est[..., None] * e_est + nord[..., None] * e_nord)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    s = direction(e["soleil_lon"], e["soleil_lat"])
    mu0, mu, lisse = n @ s, np.maximum(n @ vue, .02), p @ s
    # loi de lumière lunaire (McEwen) : disque plat à la pleine Lune, dégradé vers l'ombre aux quartiers
    alpha = math.degrees(math.acos(float(np.clip(vue @ s, -1, 1))))
    part = min(max(1 - .019 * alpha + 2.42e-4 * alpha ** 2 - 1.46e-6 * alpha ** 3, 0), 1)
    jour = np.maximum(mu0, 0)
    lum = 2 * part * jour / (jour + mu) + (1 - part) * jour
    seuil = np.clip((lisse + .06) / .09, 0, 1)      # au-delà de la ligne d'ombre, seuls les sommets proches sont éclairés
    lum *= seuil * seuil * (3 - 2 * seuil)
    return np.clip(lum, 0, 1.3), sol, bord
