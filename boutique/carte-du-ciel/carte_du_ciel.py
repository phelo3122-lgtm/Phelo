"""Carte du ciel personnalisée : le ciel réel au-dessus d'un lieu, à une date et une heure.

Exemple :
    python3 carte_du_ciel.py --ville Paris --date 2025-02-14 --heure 21:30 \
        --noms "Léa & Tom" --phrase "Le soir où tout a commencé" --style brun \
        --format A3 --sortie carte.png

- Le lieu se donne avec --ville (villes de plus de 15 000 habitants, paquet geonamescache)
  ou avec --lat, --lon et --fuseau (ex. Europe/Paris) + --lieu pour le texte affiché.
- L'heure est l'heure locale du lieu ; l'heure d'été est prise en compte (zoneinfo).
- Sortie : PNG à 300 points par pouce, au format A4, A3 ou A2, prêt pour l'imprimeur.
- Avec --photo, la photo du client entre dans l'affiche : --disposition centre (rond au milieu des
  étoiles), coeur (même place, en forme de cœur) ou haut (en grand, au-dessus d'un ciel plus petit).
  Le programme prévient si la photo est trop petite pour être nette une fois imprimée.

Dépendances : numpy, pillow, skia-python, geonamescache (seulement pour --ville).
Données : d3-celestial (Olaf Frohn, licence BSD 3 clauses), voir donnees/LICENCE-d3-celestial.txt.
"""
import argparse
import datetime as dt
import json
import math
import re
import unicodedata
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np

ICI = Path(__file__).resolve().parent
DONNEES = ICI / "donnees"
POLICES = ICI / "polices"

# Charte Trouvaille : brun, crème, bleu bébé.
STYLES = {
    "brun": dict(fond="#3B2418", ciel="#2A180F", bord="#F6EEE3", etoile="#FFF9EF", ligne="#9CC4E8",
                 texte="#F6EEE3", second="#CDB9A3", lactee="#B98F6B", grille="#F6EEE3"),
    "creme": dict(fond="#F6EEE3", ciel="#3B2418", bord="#3B2418", etoile="#FFF9EF", ligne="#9CC4E8",
                  texte="#3B2418", second="#6B4F3A", lactee="#B98F6B", grille="#F6EEE3"),
    "bleu": dict(fond="#9CC4E8", ciel="#3B2418", bord="#3B2418", etoile="#FFF9EF", ligne="#9CC4E8",
                 texte="#3B2418", second="#4A3022", lactee="#B98F6B", grille="#F6EEE3"),
}
FORMATS = {"A4": (210, 297), "A3": (297, 420), "A2": (420, 594)}
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()


# ---------- astronomie ----------
def jour_julien(utc: dt.datetime) -> float:
    return utc.timestamp() / 86400.0 + 2440587.5


def precession(ra, dec, jj):
    """Coordonnées J2000 → équateur moyen de la date (formules IAU 1976). Angles en radians."""
    t = (jj - 2451545.0) / 36525.0
    s = math.radians(1 / 3600)
    zeta = (2306.2181 * t + 0.30188 * t * t + 0.017998 * t ** 3) * s
    z = (2306.2181 * t + 1.09468 * t * t + 0.018203 * t ** 3) * s
    theta = (2004.3109 * t - 0.42665 * t * t - 0.041833 * t ** 3) * s
    a = np.cos(dec) * np.sin(ra + zeta)
    b = math.cos(theta) * np.cos(dec) * np.cos(ra + zeta) - math.sin(theta) * np.sin(dec)
    c = math.sin(theta) * np.cos(dec) * np.cos(ra + zeta) + math.cos(theta) * np.sin(dec)
    return np.arctan2(a, b) + z, np.arcsin(np.clip(c, -1, 1))


def temps_sideral(jj, lon):
    """Temps sidéral local, en radians (lon en degrés, positive vers l'est)."""
    t = (jj - 2451545.0) / 36525.0
    gmst = 280.46061837 + 360.98564736629 * (jj - 2451545.0) + 0.000387933 * t * t - t ** 3 / 38710000
    return math.radians((gmst + lon) % 360)


def horizontal(ra_deg, dec_deg, jj, lat, lon):
    """Ascension droite et déclinaison J2000 (degrés) → hauteur et azimut (radians, azimut depuis le nord vers l'est)."""
    ra, dec = precession(np.radians(np.asarray(ra_deg, float)), np.radians(np.asarray(dec_deg, float)), jj)
    h = temps_sideral(jj, lon) - ra
    phi = math.radians(lat)
    sin_alt = np.sin(dec) * math.sin(phi) + np.cos(dec) * math.cos(phi) * np.cos(h)
    az = np.arctan2(-np.sin(h) * np.cos(dec), np.sin(dec) * math.cos(phi) - np.cos(dec) * np.cos(h) * math.sin(phi))
    return np.arcsin(np.clip(sin_alt, -1, 1)), az % (2 * math.pi)


def projeter(alt, az):
    """Projection stéréographique depuis le zénith. Rayon 1 = horizon, nord en haut, est à gauche
    (on regarde le ciel d'en dessous, comme allongé dans l'herbe)."""
    r = np.tan((math.pi / 2 - alt) / 2)
    return -r * np.sin(az), -r * np.cos(az)


# ---------- lieu et date ----------
def sans_accent(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn").replace("-", " ").strip()


def trouver_ville(nom, pays="FR"):
    import geonamescache
    voulu = sans_accent(nom)
    villes = geonamescache.GeonamesCache().get_cities().values()
    ok = [v for v in villes if sans_accent(v["name"]) == voulu or voulu in map(sans_accent, v.get("alternatenames", []))]
    if not ok:
        raise SystemExit(f"Ville « {nom} » introuvable. Donne --lat, --lon, --fuseau et --lieu.")
    v = max(ok, key=lambda v: (v["countrycode"] == pays, v["population"]))
    affiche = v["name"] if sans_accent(v["name"]) == voulu else nom      # « Le Caire » reste « Le Caire », pas « Cairo »
    return affiche, v["latitude"], v["longitude"], v["timezone"], v["countrycode"]


def heure_douteuse(quand):
    """Message si l'heure tombe pendant un changement d'heure (elle n'existe pas, ou existe deux fois)."""
    retour = quand.astimezone(dt.timezone.utc).astimezone(quand.tzinfo)
    if retour.replace(tzinfo=None) != quand.replace(tzinfo=None):
        return "cette heure n'existe pas ce jour-là (passage à l'heure d'été) : redemander l'heure au client"
    if quand.replace(fold=1).utcoffset() != quand.utcoffset():
        return "cette heure existe deux fois ce jour-là (passage à l'heure d'hiver) : la première est utilisée"
    return ""


def coordonnees(lat, lon):
    def dms(x):
        s = round(abs(x) * 3600)
        return f"{s // 3600}° {s % 3600 // 60:02d}′ {s % 60:02d}″"
    return f"{dms(lat)} {'N' if lat >= 0 else 'S'}   {dms(lon)} {'E' if lon >= 0 else 'O'}"


def date_longue(d):
    return f"{'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]} {d.year}, {d.hour} h {d.minute:02d}"


# ---------- caractères ----------
COEURS = re.compile("[\u2665\u2764\U0001F493-\U0001F49F\U0001F90D\U0001F90E\U0001F5A4\U0001F9E1\U0001FA75-\U0001FA77\U0001F48C]\uFE0F?")
SYMBOLES = "❤♥♡★∞"                          # absents de la police des prénoms : pris dans Inter, un peu plus petits


def propre(s):
    """Apostrophes d'imprimerie, tous les cœurs (même en emoji) → un cœur imprimable, espaces propres."""
    s = COEURS.sub("❤", s.replace("'", "’")).replace("\uFE0F", "").replace("\u200D", "")
    return re.sub(r"\s+", " ", s).strip()


# ---------- dessin ----------
def fond_lacte():
    """Intensité de la Voie lactée (0 à 1) pour tout le ciel : déclinaison de haut en bas, ascension droite de gauche à droite."""
    from PIL import Image, ImageDraw, ImageFilter
    L, H = 1440, 720
    somme = np.zeros((H, L), np.float32)
    for f in json.loads((DONNEES / "mw.json").read_text())["features"]:
        zone = np.zeros((H, L), bool)              # règle pair-impair : un anneau dans un anneau = un trou
        for poly in f["geometry"]["coordinates"]:
            for anneau in poly:
                p = np.array(anneau, float)
                x = np.unwrap(np.radians(p[:, 0])) * L / (2 * math.pi)
                y = (90 - p[:, 1]) * H / 180
                if abs(x[-1] - x[0]) > L / 2:      # l'anneau fait le tour du ciel : fermé par le pôle nord
                    x, y = np.r_[x, x[-1], x[0]], np.r_[y, 0, 0]
                im = Image.new("L", (L, H), 0)
                d = ImageDraw.Draw(im)
                for k in (-L, 0, L):
                    d.polygon(list(zip(x + k, y)), fill=1)
                zone ^= np.asarray(im, bool)
        somme += zone
    im = Image.fromarray((somme / max(somme.max(), 1) * 255).astype(np.uint8))
    large = Image.new("L", (L + 80, H))
    large.paste(im, (40, 0)); large.paste(im.crop((L - 40, 0, L, H)), (0, 0)); large.paste(im.crop((0, 0, 40, H)), (L + 40, 0))
    return np.asarray(large.filter(ImageFilter.GaussianBlur(9)).crop((40, 0, L + 40, H)), np.float32) / 255


def voie_lactee(jj, lat, lon, n, doux=None):
    """Intensité de la Voie lactée (0 à 1) sur un carré n × n centré sur le zénith."""
    doux = fond_lacte() if doux is None else doux
    H, L = doux.shape
    # projection inverse : pour chaque point du disque, quelle zone du ciel ?
    v = np.linspace(-1, 1, n)
    X, Y = np.meshgrid(v, v)
    r = np.hypot(X, Y)
    alt = math.pi / 2 - 2 * np.arctan(np.minimum(r, 1))
    az = np.arctan2(-X, -Y)
    phi = math.radians(lat)
    dec = np.arcsin(np.clip(np.sin(alt) * math.sin(phi) + np.cos(alt) * math.cos(phi) * np.cos(az), -1, 1))
    h = np.arctan2(-np.sin(az) * np.cos(alt), np.sin(alt) * math.cos(phi) - np.cos(alt) * np.cos(az) * math.sin(phi))
    ra = np.degrees(temps_sideral(jj, lon) - h) % 360
    i = np.clip(((90 - np.degrees(dec)) * H / 180).astype(int), 0, H - 1)
    j = (ra * L / 360).astype(int) % L
    return np.where(r <= 1, doux[i, j], 0)


def ouvrir_photo(chemin):
    """Photo du client, tournée dans le bon sens et ramenée aux couleurs standard (sRGB)."""
    import io
    from PIL import Image, ImageCms, ImageOps, UnidentifiedImageError
    try:
        im = Image.open(chemin)
    except UnidentifiedImageError:
        raise SystemExit("Photo illisible (format HEIC de l'iPhone ?) : demander un JPEG ou un PNG.")
    profil = im.info.get("icc_profile")
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA", "P"):                     # transparence : sur du blanc
        im = im.convert("RGBA")
        fond = Image.new("RGBA", im.size, "white")
        fond.alpha_composite(im)
        im = fond
    im = im.convert("RGB")
    if profil:                                             # photos d'iPhone : Display P3
        try:
            im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(profil)), ImageCms.createProfile("sRGB"))
        except ImageCms.PyCMSError:
            pass
    return im


def teinter(im):
    """Photo en tons bruns, pour aller avec toutes les couleurs d'affiche."""
    from PIL import Image
    a = np.asarray(im, np.float32) / 255
    g = a @ np.array([.30, .59, .11], np.float32)
    bas, haut = np.percentile(g, (1, 99))
    g = np.clip((g - bas) / max(haut - bas, .05), 0, 1)
    pts = np.array([(0, 30, 17, 10), (.30, 92, 60, 40), (.62, 178, 138, 106), (1, 250, 240, 224)], np.float32)
    return Image.fromarray(np.stack([np.interp(g, pts[:, 0], pts[:, k]) for k in (1, 2, 3)], -1).astype(np.uint8))


def recadrer(im, rapport, x=.5, y=.5, zoom=1.):
    """Morceau de la photo au bon rapport largeur / hauteur. (x, y) = point à garder au milieu, de 0 à 1."""
    larg = min(im.width, im.height * rapport) / max(zoom, 1)
    haut = larg / rapport
    g, h = (min(max(c * t - d / 2, 0), t - d) for c, t, d in ((x, im.width, larg), (y, im.height, haut)))
    return g, h, larg, haut


def rendre(lat, lon, quand, noms, phrase, lieu, style="brun", fmt="A3", dpi=300, constellations=True,
           photo=None, disposition="centre", cadrage=(.5, .5, 1.), teinte="couleur"):
    """Renvoie une image Pillow. `quand` : datetime avec fuseau horaire. `photo` : image Pillow ou None."""
    import skia as sk
    from PIL import Image
    s = STYLES[style]
    noms, phrase, lieu = map(propre, (noms, phrase, lieu))
    larg_mm, haut_mm = FORMATS[fmt]
    ech = larg_mm / 297.0                      # le dessin est pensé pour un A3 (297 mm de large)
    mm = dpi / 25.4 * ech
    W, H = round(larg_mm * dpi / 25.4), round(haut_mm * dpi / 25.4)
    jj = jour_julien(quand.astimezone(dt.timezone.utc))

    def coul(hexa, a=1.0):
        n = int(hexa[1:], 16)
        return sk.ColorSetARGB(round(a * 255), n >> 16 & 255, n >> 8 & 255, n & 255)

    surf = sk.Surface(W, H)
    c = surf.getCanvas()
    c.clear(coul(s["fond"]))
    cx, cy, R = W / 2, 158 * mm, 122 * mm
    en_haut = photo is not None and disposition == "haut"
    if en_haut:                                # le ciel passe sous la photo, en plus petit
        cy, R = 221 * mm, 68 * mm
    fin = max(R / (122 * mm), .72)             # traits et étoiles plus fins quand le ciel est petit

    def poser_photo(x, y, larg, haut):
        """Dessine la photo dans ce rectangle, sans la déformer, et dit si elle est assez grande."""
        im = teinter(photo) if teinte == "brun" else photo
        g, h, l, t = recadrer(im, larg / haut, *cadrage)
        nette = l / larg * dpi                 # points de la photo par pouce de papier
        print(f"   photo : {l:.0f} × {t:.0f} points pour {larg / dpi * 2.54:.1f} × {haut / dpi * 2.54:.1f} cm, soit {nette:.0f} points par pouce"
              + (" ⚠️  trop petite : demander une photo plus grande au client" if nette < 120 else " (juste, à regarder de près)" if nette < 170 else " ✅"))
        rgba = np.dstack([np.asarray(im), np.full((im.height, im.width), 255, np.uint8)])
        choix = sk.SamplingOptions(sk.CubicResampler.Mitchell()) if nette < dpi else sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear)
        c.drawImageRect(sk.Image.fromarray(rgba, colorType=sk.ColorType.kRGBA_8888_ColorType), sk.Rect.MakeXYWH(g, h, l, t),
                        sk.Rect.MakeXYWH(x, y, larg, haut), choix)

    if en_haut:                                # la photo se fond dans la couleur de l'affiche
        bas = 206 * mm
        poser_photo(0, 0, W, bas)
        c.drawRect(sk.Rect.MakeXYWH(0, 0, W, bas + 1), sk.Paint(Shader=sk.GradientShader.MakeLinear(
            [(0, bas - 78 * mm), (0, bas - 4 * mm)], [coul(s["fond"], 0), coul(s["fond"])])))
        c.drawCircle(cx, cy, R + 9.5 * mm, sk.Paint(AntiAlias=True, Color=coul(s["fond"])))

    # disque du ciel
    c.drawCircle(cx, cy, R, sk.Paint(AntiAlias=True, Color=coul(s["ciel"])))
    c.save()
    disque = sk.Path()
    disque.addCircle(cx, cy, R)
    c.clipPath(disque, sk.ClipOp.kIntersect, True)
    n = 900
    mw = voie_lactee(jj, lat, lon, n)
    lac = int(s["lactee"][1:], 16)
    rgba = np.zeros((n, n, 4), np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = lac >> 16 & 255, lac >> 8 & 255, lac & 255
    rgba[..., 3] = (mw * 105).astype(np.uint8)
    img = sk.Image.fromarray(rgba, colorType=sk.ColorType.kRGBA_8888_ColorType)
    c.drawImageRect(img, sk.Rect.MakeXYWH(cx - R, cy - R, 2 * R, 2 * R), sk.SamplingOptions(sk.CubicResampler.Mitchell()))

    # grille : cercles de hauteur et directions
    g = sk.Paint(AntiAlias=True, Color=coul(s["grille"], .13), Style=sk.Paint.kStroke_Style, StrokeWidth=.18 * mm)
    for h in (30, 60):
        c.drawCircle(cx, cy, R * math.tan(math.radians(90 - h) / 2), g)
    for a in range(0, 180, 45):
        dx, dy = math.sin(math.radians(a)) * R, math.cos(math.radians(a)) * R
        c.drawLine(cx - dx, cy - dy, cx + dx, cy + dy, g)

    # constellations
    if constellations:
        p = sk.Paint(AntiAlias=True, Color=coul(s["ligne"], .72), Style=sk.Paint.kStroke_Style, StrokeWidth=.33 * mm * fin,
                     StrokeCap=sk.Paint.kRound_Cap, StrokeJoin=sk.Paint.kRound_Join)
        for f in json.loads((DONNEES / "constellations.lines.json").read_text())["features"]:
            for ligne in f["geometry"]["coordinates"]:
                for (r0, d0), (r1, d1) in zip(ligne, ligne[1:]):
                    r1 = r0 + (r1 - r0 + 180) % 360 - 180
                    u = np.linspace(0, 1, 25)
                    alt, az = horizontal(r0 + (r1 - r0) * u, d0 + (d1 - d0) * u, jj, lat, lon)
                    x, y = projeter(alt, az)
                    vis = alt > 0
                    ch, trace = sk.Path(), False
                    for xi, yi, ok in zip(x, y, vis):
                        if ok:
                            (ch.lineTo if trace else ch.moveTo)(cx + xi * R, cy + yi * R)
                        trace = bool(ok)
                    c.drawPath(ch, p)

    # étoiles
    et = np.load(DONNEES / "etoiles.npz")
    mag = et["mag"]
    alt, az = horizontal(et["ra"], et["dec"], jj, lat, lon)
    x, y = projeter(alt, az)
    limite = 7.4 + 2 * math.log(R / (122 * mm)) / math.log(3)       # petit ciel : moins d'étoiles faibles, même densité
    for i in np.where((alt > 0) & (mag <= limite + 1e-6))[0]:
        rayon = max(.085, 1.15 * 10 ** (-.15 * (mag[i] + 1.0)) * fin) * mm
        px, py = cx + x[i] * R, cy + y[i] * R
        if mag[i] < 2.2:
            c.drawCircle(px, py, rayon * 3.2, sk.Paint(AntiAlias=True, Shader=sk.GradientShader.MakeRadial(
                (px, py), rayon * 3.2, [coul(s["etoile"], .34), coul(s["etoile"], 0)])))
        c.drawCircle(px, py, rayon, sk.Paint(AntiAlias=True, Color=coul(s["etoile"], float(np.interp(mag[i], (4.5, 7.4), (1, .45))))))
    c.restore()

    # photo au milieu des étoiles, dans un rond ou dans un cœur
    if photo is not None and not en_haut:
        def contour(marge=0.):
            ch = sk.Path()
            if disposition == "coeur":
                l, h = (118 + 2 * marge) * mm, (108 + 2 * marge) * mm
                y0 = cy + 3 * mm
                ch.moveTo(cx, y0 + .5 * h)
                for q in (-1, 1):
                    pts = [(.20, .30), (.50, .09), (.50, -.19), (.50, -.385), (.385, -.5), (.255, -.5), (.145, -.5), (.045, -.435), (0, -.315)]
                    if q == 1:
                        pts = [(.045, -.435), (.145, -.5), (.255, -.5), (.385, -.5), (.50, -.385), (.50, -.19), (.50, .09), (.20, .30), (0, .5)]
                    for k in range(0, 9, 3):
                        ch.cubicTo(*[v for px, py in pts[k:k + 3] for v in (cx + q * px * l, y0 + py * h)])
                ch.close()
            else:
                ch.addCircle(cx, cy, (55 + marge) * mm)
            return ch
        c.drawPath(contour(2.6), sk.Paint(AntiAlias=True, Color=coul(s["ciel"])))
        c.save()
        c.clipPath(contour(), sk.ClipOp.kIntersect, True)
        b = contour().computeTightBounds()
        poser_photo(b.left(), b.top(), b.width(), b.height())
        c.restore()
        for marge, trait in ((0, .55), (2.6, .22)):
            c.drawPath(contour(marge), sk.Paint(AntiAlias=True, Color=coul(s["grille"]), Style=sk.Paint.kStroke_Style,
                                                StrokeWidth=trait * mm, StrokeJoin=sk.Paint.kRound_Join))

    # couronne : anneau, graduations, points cardinaux
    trait = sk.Paint(AntiAlias=True, Color=coul(s["bord"]), Style=sk.Paint.kStroke_Style, StrokeWidth=.55 * mm)
    c.drawCircle(cx, cy, R, trait)
    trait.setStrokeWidth(.22 * mm)
    c.drawCircle(cx, cy, R + 5.2 * mm, trait)
    for a in range(0, 360, 5):
        if a % 90 == 0:
            continue
        long = 2.6 if a % 45 == 0 else 1.9 if a % 15 == 0 else 1.1
        dx, dy = math.sin(math.radians(a)), math.cos(math.radians(a))
        c.drawLine(cx + dx * (R + 5.2 * mm), cy + dy * (R + 5.2 * mm), cx + dx * (R + (5.2 - long) * mm), cy + dy * (R + (5.2 - long) * mm), trait)
    inter = sk.Typeface.MakeFromFile(str(POLICES / "Inter-Medium.otf"))
    serif = sk.Typeface.MakeFromFile(str(POLICES / "InstrumentSerif-Italic.ttf"))

    def texte(t, y, taille, police, couleur, x=None, largeur_max=None):
        # un cœur au milieu des prénoms est pris dans Inter ; une lettre qu'aucune police n'a arrête tout (sinon : carré vide imprimé)
        parts = [(q, inter if q in SYMBOLES else police) for q in re.split(f"([{SYMBOLES}])", t) if q]
        for q, pol in parts:
            absents = [ch for ch in q if pol.unicharToGlyph(ord(ch)) == 0]
            if absents:
                raise SystemExit(f"Impossible d'imprimer {' '.join(absents)} dans « {t} » : demander un autre texte au client.")
        def fonte(pol):
            f = sk.Font(pol, taille * mm * (.62 if pol is inter and police is serif else 1))
            f.setSubpixel(True)
            return f
        def larg():
            return sum(fonte(pol).measureText(q) for q, pol in parts)
        while largeur_max and larg() > largeur_max * mm:
            taille *= .97
        px = (cx if x is None else x) - larg() / 2
        for q, pol in parts:
            c.drawString(q, px, y, fonte(pol), sk.Paint(AntiAlias=True, Color=coul(couleur)))
            px += fonte(pol).measureText(q)

    m = 2.6
    for nom, dx, dy in (("N", 0, -1), ("S", 0, 1), ("E", -1, 0), ("O", 1, 0)):
        bx, by = cx + dx * (R + m * mm), cy + dy * (R + m * mm)
        c.drawCircle(bx, by, 4.1 * mm, sk.Paint(AntiAlias=True, Color=coul(s["fond"])))
        texte(nom, by + 1.75 * mm, 4.9, inter, s["texte"], x=bx)

    # textes (sans phrase, le bloc se resserre)
    d = 0 if phrase else 7
    c.translate(0, 4 * mm if en_haut else 0)
    texte(noms, (330 + d) * mm, 31, serif, s["texte"], largeur_max=240)
    if phrase:
        texte(phrase, 348 * mm, 8.2, inter, s["texte"], largeur_max=230)
    c.drawLine(cx - 9 * mm, (359.5 - d) * mm, cx + 9 * mm, (359.5 - d) * mm, sk.Paint(AntiAlias=True, Color=coul(s["ligne"] if style == "brun" else s["bord"]), StrokeWidth=.6 * mm))
    texte(f"{lieu} · {date_longue(quand)}", (373 - d) * mm, 6.0, inter, s["texte"], largeur_max=230)
    texte(coordonnees(lat, lon), (384 - d) * mm, 4.6, inter, s["second"], largeur_max=230)
    a = surf.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
    return Image.fromarray(a[..., :3])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ville"); p.add_argument("--pays", default="FR", help="pays préféré si plusieurs villes ont le même nom")
    p.add_argument("--lat", type=float); p.add_argument("--lon", type=float)
    p.add_argument("--fuseau"); p.add_argument("--lieu", help="texte du lieu affiché sur l'affiche")
    p.add_argument("--date", required=True, help="AAAA-MM-JJ"); p.add_argument("--heure", default="22:00", help="heure locale, HH:MM")
    p.add_argument("--noms", required=True); p.add_argument("--phrase", default="")
    p.add_argument("--style", choices=STYLES, default="brun"); p.add_argument("--format", choices=FORMATS, default="A3")
    p.add_argument("--photo", help="photo du client (jamais dans ce dépôt)")
    p.add_argument("--disposition", choices=("centre", "coeur", "haut"), default="centre")
    p.add_argument("--cadrage", default="0.5,0.5,1", help="point de la photo à garder au milieu (x,y de 0 à 1) et zoom")
    p.add_argument("--teinte", choices=("couleur", "brun"), default="couleur", help="couleurs de la photo")
    p.add_argument("--dpi", type=int, default=300); p.add_argument("--sans-constellations", action="store_true")
    p.add_argument("--sortie", required=True)
    a = p.parse_args()
    if a.lat is not None and a.lon is not None:
        if not a.fuseau:
            raise SystemExit("Avec --lat et --lon, indique aussi --fuseau (ex. Europe/Paris).")
        nom, lat, lon, fuseau, pays = a.lieu or "", a.lat, a.lon, a.fuseau, ""
    elif a.ville:
        nom, lat, lon, fuseau, pays = trouver_ville(a.ville, a.pays)
    else:
        raise SystemExit("Indique --ville, ou --lat, --lon et --fuseau.")
    quand = dt.datetime.fromisoformat(f"{a.date}T{a.heure}").replace(tzinfo=ZoneInfo(a.fuseau or fuseau))
    if heure_douteuse(quand):
        print("⚠️ ", heure_douteuse(quand))
    im = rendre(lat, lon, quand, a.noms, a.phrase, a.lieu or nom, a.style, a.format, a.dpi, not a.sans_constellations,
                ouvrir_photo(a.photo) if a.photo else None, a.disposition, tuple(map(float, a.cadrage.split(","))), a.teinte)
    im.save(a.sortie, dpi=(a.dpi, a.dpi))
    print(f"✅ {a.sortie}  {im.width}x{im.height}  {a.lieu or nom}{f' ({pays})' if pays else ''}, {date_longue(quand)} ({quand.tzname()})")


if __name__ == "__main__":
    main()
