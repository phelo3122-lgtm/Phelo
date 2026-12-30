"""Prépare le fichier d'impression d'une affiche de naissance, à partir de ce que le client a écrit sur la fiche.

    python3 commande.py --prenom "Jade" --date "15/08/2024" --heure "6h42" --ville "Lyon, France" \
        --poids "3,280 kg" --taille-bebe "49 cm" --couleur "Brun" --taille "30×42 cm" --sortie DOSSIER/1001.png

La date, l'heure et la ville sont lues par le même code que la carte du ciel (il faut Node). Heure, poids, taille du
bébé et phrase sont facultatifs : une case vide n'est pas écrite sur l'affiche. En cas de doute, rien n'est fabriqué
et le programme dit quoi demander. Les fichiers des clients ne vont jamais dans ce dépôt (il est public).
"""
import argparse
import datetime as dt
import importlib.util
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent / "carte-du-ciel")]
import affiche_naissance as an  # noqa: E402
import carte_du_ciel as cc  # noqa: E402

_spec = importlib.util.spec_from_file_location("commande_ciel", ICI.parent / "carte-du-ciel" / "commande.py")
ciel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ciel)

STYLES = (("brun", "brun"), ("cr", "creme"), ("bleu", "bleu"))
FORMATS = (("21", "A4"), ("30", "A3"), ("42", "A2"), ("A4", "A4"), ("A3", "A3"), ("A2", "A2"))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("prenom", "date", "ville", "couleur", "taille", "sortie"):
        p.add_argument(f"--{k}", required=True)
    for k in ("heure", "poids", "taille-bebe", "phrase"):
        p.add_argument(f"--{k}", default="")
    p.add_argument("--fuseau", help="si la ville n'est pas dans la liste, ex. Europe/Paris")
    p.add_argument("--dpi", type=int, default=300)
    a = p.parse_args()
    phrase = a.phrase.strip() or "La Lune de ta naissance"
    textes = f"{phrase} {a.poids} {a.taille_bebe}"
    v = ciel.lire(dict(prenoms=a.prenom, date=a.date, heure=a.heure, ville=a.ville, phrase=textes))
    if a.fuseau:
        v["lieu"], v["pays"], v["existe"] = dict(lieu=a.ville.split(",")[0].strip(), fuseau=a.fuseau), "", True
    style = next((s for m, s in STYLES if cc.sans_accent(a.couleur).startswith(m)), None)
    fmt = next((f for m, f in FORMATS if a.taille.startswith(m)), None)
    soucis = [m for m, faux in ((f"date illisible : {a.date}", not v["date"]), (f"heure illisible : {a.heure}", not v["heure"]),
                                (f"ville introuvable : {a.ville} (donner --fuseau)", not v["lieu"]),
                                ("cette heure n'existe pas ce jour-là (passage à l'heure d'été)", a.heure and v.get("existe") is False),
                                (f"caractères impossibles à imprimer : {' '.join(v['interdits'])}", v["interdits"]),
                                (f"couleur inconnue : {a.couleur}", not style), (f"taille inconnue : {a.taille}", not fmt)) if faux]
    if soucis:
        raise SystemExit("À demander au client avant d'imprimer :\n- " + "\n- ".join(soucis))
    d, h, avec_heure = v["date"], v["heure"], not v["heure"].get("defaut")
    quand = dt.datetime(d["a"], d["m"], d["j"], *((h["h"], h["min"]) if avec_heure else (12, 0)), tzinfo=cc.ZoneInfo(v["lieu"]["fuseau"]))
    if quand > dt.datetime.now(tz=quand.tzinfo):
        print("⚠️  Cette date est dans le futur : à confirmer avec le client.")
    im = an.rendre(quand, cc.propre(a.prenom), v["lieu"]["lieu"], cc.propre(a.poids), cc.propre(a.taille_bebe), cc.propre(phrase),
                   style, fmt, a.dpi, avec_heure)
    im.save(a.sortie, dpi=(a.dpi, a.dpi))
    e = an.lune.etat(quand)
    print(f"✅ {a.sortie} : {fmt} {style}, {im.width} × {im.height} points\n   {cc.propre(a.prenom)} | {cc.propre(phrase)} | {v['lieu']['lieu']}"
          f"{' (' + v['pays'] + ')' if v['pays'] else ''} | {cc.date_longue(quand) if avec_heure else f'{quand:%d/%m/%Y}, heure non donnée'}"
          f" | {a.poids or 'sans poids'} | {a.taille_bebe or 'sans taille'}"
          f"\n   {an.lune.nom_phase(e['cycle'])}, éclairée à {e['eclairee']:.0f} %{' : affiche très sombre, prévenir le client' if e['eclairee'] < 4 else ''}")


if __name__ == "__main__":
    main()
