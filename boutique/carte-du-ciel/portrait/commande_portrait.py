"""Prépare une commande de portrait d'animal, à partir de ce que le client a écrit et de sa photo.

    python3 commande_portrait.py --photo DOSSIER/1001.jpg --nom "Caramel" --date "18/06/2022" --heure "23h30" \\
        --ville "Nantes, France" --phrase "Le soir où tu as choisi le canapé" --couleur "Bleu" --taille "30×42 cm" --sortie DOSSIER/1001

Deux fichiers : DOSSIER/1001-apercu.jpg, à envoyer au client par e-mail, et DOSSIER/1001-impression.png, à donner à
l'imprimeur seulement après son « oui ». L'aperçu est une réduction du fichier d'impression : le client valide exactement
ce qui sera imprimé. La date, l'heure et la ville sont lues par le même code que la carte du ciel (il faut Node).

--taille "Fichier à imprimer" : l'aperçu porte le mot « aperçu » en grand, et DOSSIER/1001-impression.png est remplacé par
les trois fichiers à envoyer par e-mail après le « oui » (PDF A4, PDF A3, JPG).

--cadre g,h,d,b : ne garder qu'une partie de la photo, par exemple la tête et le poitrail (parts de 0 à 1).
--essai : l'aperçu seul, en 30 secondes, pour choisir le cadre et la couleur.
En cas de doute, rien n'est fabriqué et le programme dit quoi demander. Rien de ce qui vient d'un client ne va dans ce
dépôt (il est public) : la photo et les deux fichiers sont supprimés après la livraison.
"""
import argparse
import datetime as dt
import importlib.util
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent)]
import carte_du_ciel as cc  # noqa: E402
import fichiers_client  # noqa: E402
import portrait_ciel as pc  # noqa: E402

_spec = importlib.util.spec_from_file_location("commande_ciel", ICI.parent / "commande.py")
ciel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ciel)

COULEURS = (("violet", "nuit"), ("bleu", "bleu"), ("brun", "brun"))
FORMATS = (("21", "A4", 2480), ("30", "A3", 3508), ("42", "A2", 4961), ("A4", "A4", 2480), ("A3", "A3", 3508), ("A2", "A2", 4961))
HAUTEUR = dict(A4=3508, A3=4961, A2=7016)                    # points exacts à 300 par pouce, comme la carte du ciel
PEINTE = 2480                                              # largeur de la peinture ; au-delà, elle est agrandie


def apercu(im, sortie, largeur=1000, fichier=False):
    """Petite image pour l'e-mail : assez pour juger, pas pour imprimer. Quand c'est le fichier lui-même qui est vendu,
    le mot « aperçu » traverse l'image : il disparaît dans les fichiers envoyés après le « oui »."""
    p = im.resize((largeur, round(largeur * im.height / im.width)), Image.LANCZOS).convert("RGBA")
    f = ImageFont.truetype(str(cc.POLICES / "Inter-Medium.otf"), 26)
    calque = Image.new("RGBA", p.size, (0, 0, 0, 0))
    mot = "Aperçu Trouvaille, à valider avant " + ("de recevoir le fichier" if fichier else "l’impression")
    ImageDraw.Draw(calque).text((largeur / 2, p.height - 32), mot, font=f, fill=(59, 36, 24, 120), anchor="mm")
    p = Image.alpha_composite(p, calque)
    if fichier:
        grand = ImageFont.truetype(str(cc.POLICES / "InstrumentSerif-Italic.ttf"), largeur // 6)
        for couleur, ecart in (((59, 36, 24, 46), 3), ((255, 255, 255, 104), 0)):            # ombre puis mot : lisible sur clair et sur foncé
            calque = Image.new("RGBA", p.size, (0, 0, 0, 0))
            for y in (.2, .42, .64):                                                    # jamais sur le nom : le client doit relire l'orthographe
                ImageDraw.Draw(calque).text((largeur / 2 + ecart, p.height * y + ecart), "aperçu", font=grand, fill=couleur, anchor="mm")
            p = Image.alpha_composite(p, calque.rotate(24, Image.BICUBIC))
    p.convert("RGB").save(sortie, quality=88)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("photo", "nom", "date", "ville", "couleur", "taille", "sortie"):
        p.add_argument(f"--{k}", required=True)
    for k in ("heure", "phrase", "cadre"):
        p.add_argument(f"--{k}", default="")
    p.add_argument("--lat", type=float, help="si la ville n'est pas dans la liste")
    p.add_argument("--lon", type=float)
    p.add_argument("--fuseau", default="Europe/Paris")
    p.add_argument("--graine", type=int, default=1, help="un autre nombre change les taches de peinture")
    p.add_argument("--essai", action="store_true")
    a = p.parse_args()
    v = ciel.lire(dict(prenoms=a.nom, date=a.date, heure=a.heure, ville=a.ville, phrase=a.phrase))
    if a.lat is not None and a.lon is not None:
        v["lieu"], v["existe"] = dict(lieu=a.ville.split(",")[0].strip(), lat=a.lat, lon=a.lon, fuseau=a.fuseau), True
    amb = next((s for m, s in COULEURS if cc.sans_accent(a.couleur).startswith(m)), None)
    fichier = cc.sans_accent(a.taille).startswith("fichier")                  # envoyé par e-mail, le client l'imprime lui-même
    fmt = ("A3", 3508) if fichier else next(((f, l) for m, f, l in FORMATS if a.taille.startswith(m)), None)
    soucis = [m for m, faux in ((f"date illisible : {a.date}", not v["date"]), (f"heure illisible : {a.heure}", not v["heure"]),
                                (f"ville introuvable : {a.ville} (donner --lat, --lon et --fuseau)", not v["lieu"]),
                                ("cette heure n'existe pas ce jour-là (passage à l'heure d'été)", v.get("existe") is False),
                                (f"caractères impossibles à imprimer : {' '.join(v['interdits'])}", v["interdits"]),
                                (f"couleur inconnue : {a.couleur}", not amb), (f"taille inconnue : {a.taille}", not fmt),
                                (f"photo absente : {a.photo}", not Path(a.photo).is_file())) if faux]
    if soucis:
        raise SystemExit("À demander au client avant de commencer :\n- " + "\n- ".join(soucis))
    d, h, lieu = v["date"], v["heure"], v["lieu"]
    quand = dt.datetime(d["a"], d["m"], d["j"], h["h"], h["min"], tzinfo=cc.ZoneInfo(lieu["fuseau"]))
    if quand > dt.datetime.now(tz=quand.tzinfo):
        print("⚠️  Cette date est dans le futur : à confirmer avec le client.")
    photo, k = pc.preparer(a.photo, a.cadre)
    im = pc.affiche(photo, k, a.nom, a.phrase, lieu["lieu"], quand, lieu["lat"], lieu["lon"], amb, 1000 if a.essai else PEINTE,
                    a.graine, finale=0 if a.essai else fmt[1])
    base = Path(a.sortie)
    apercu(im, base.with_name(base.name + "-apercu.jpg"), fichier=fichier)
    print(f"✅ {base.name}-apercu.jpg : à regarder (oreilles, yeux, bas de l'image), puis à envoyer au client")
    if not a.essai:
        fini = Image.new("RGB", (im.width, HAUTEUR[fmt[0]]), im.getpixel((0, im.height - 1)))   # A4 : 1 point de papier en plus
        fini.paste(im, (0, 0))
        im = fini
        if fichier:
            print("Seulement après le « oui » du client :")
            fichiers_client.enregistrer(im, f"{base}-portrait", "Portrait d'animal personnalisé")
        else:
            im.save(base.with_name(base.name + "-impression.png"), dpi=(300, 300))
            print(f"✅ {base.name}-impression.png : {fmt[0]}, {im.width} × {im.height} points, pour l'imprimeur après le « oui »")
    print(f"   {cc.propre(a.nom)} | {cc.propre(a.phrase) or '(sans phrase)'} | {lieu['lieu']} | {cc.date_longue(quand)}"
          f"{' (heure non donnée : 22 h)' if h.get('defaut') else ''} | ciel {a.couleur.lower()}")


if __name__ == "__main__":
    main()
