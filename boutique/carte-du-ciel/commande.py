"""Prépare le fichier d'impression d'une commande, à partir de ce que le client a écrit sur la fiche.

    python3 commande.py --prenoms "Léa ❤️ Tom" --date "14/02/2025" --heure "21h30" --ville "Paris, France" \
        --phrase "Le soir où tout a commencé" --couleur "Bleu bébé" --taille "30×42 cm" --sortie DOSSIER/1001.png

--taille "Fichier à imprimer" --sortie DOSSIER/1001 : fabrique les trois fichiers à envoyer par e-mail (PDF A4, PDF A3, JPG).

La date, l'heure et la ville sont lues par le même code que l'aperçu de la boutique (apercu/assets/apercu-ciel.js,
lancé avec Node) : l'affiche imprimée est donc celle que le client a vue. En cas de doute, le programme s'arrête et
dit quoi demander au client. Les fichiers des clients ne vont jamais dans ce dépôt (il est public).
"""
import argparse
import datetime as dt
import json
import subprocess
from pathlib import Path

import carte_du_ciel as cc
import fichiers_client

ICI = Path(__file__).resolve().parent
LIRE = """
import { lireDate, lireHeure, lireLieu, indexer, instant, interdits, nomPays } from '%(js)s/apercu-ciel.js';
import villes from '%(js)s/ciel-villes.js'; import communes from '%(js)s/ciel-communes.js';
const c = JSON.parse(process.argv.at(-1)), ix = indexer(villes);
const date = lireDate(c.date), heure = lireHeure(c.heure); let lieu = lireLieu(c.ville, ix);
if (!lieu) lieu = lireLieu(c.ville, indexer(communes, ix));
const i = date && heure && lieu ? instant(date, heure, lieu.fuseau) : null;
console.log(JSON.stringify({ date, heure, lieu, pays: lieu && nomPays(lieu.pays), utc: i?.utc, existe: i?.existe, interdits: interdits(c.prenoms, c.phrase) }));
"""


def lire(client):
    r = subprocess.run(["node", "--input-type=module", "-e", LIRE % {"js": (ICI / "apercu" / "assets").as_uri()}, "--", json.dumps(client)],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr[-600:])
    return json.loads(r.stdout)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("prenoms", "date", "ville", "couleur", "taille", "sortie"):
        p.add_argument(f"--{k}", required=True)
    p.add_argument("--heure", default="")
    p.add_argument("--phrase", default="")
    p.add_argument("--lat", type=float, help="si la ville n'est pas dans la liste")
    p.add_argument("--lon", type=float)
    p.add_argument("--fuseau", default="Europe/Paris")
    p.add_argument("--dpi", type=int, default=300)
    a = p.parse_args()
    v = lire({k: getattr(a, k) for k in ("prenoms", "date", "heure", "ville", "phrase")})
    if a.lat is not None and a.lon is not None:
        v["lieu"] = dict(lieu=a.ville.split(",")[0].strip(), lat=a.lat, lon=a.lon, fuseau=a.fuseau, pays="")
        v["pays"], v["existe"] = "", True
    soucis = [m for m, faux in ((f"date illisible : {a.date}", not v["date"]), (f"heure illisible : {a.heure}", not v["heure"]),
                                (f"ville introuvable : {a.ville} (donner --lat, --lon et --fuseau)", not v["lieu"]),
                                ("cette heure n'existe pas ce jour-là (passage à l'heure d'été)", v.get("existe") is False),
                                (f"caractères impossibles à imprimer : {' '.join(v['interdits'])}", v["interdits"])) if faux]
    style = next((s for m, s in (("brun", "brun"), ("cr", "creme"), ("bleu", "bleu")) if cc.sans_accent(a.couleur).startswith(m)), None)
    fmt = next((f for m, f in (("21", "A4"), ("30", "A3"), ("42", "A2"), ("A4", "A4"), ("A3", "A3"), ("A2", "A2")) if a.taille.startswith(m)), None)
    fichier = cc.sans_accent(a.taille).startswith("fichier")                  # envoyé par e-mail, le client l'imprime lui-même
    fmt = "A3" if fichier else fmt
    if not style:
        soucis.append(f"couleur inconnue : {a.couleur}")
    if not fmt:
        soucis.append(f"taille inconnue : {a.taille}")
    if soucis:
        raise SystemExit("À demander au client avant de continuer :\n- " + "\n- ".join(soucis))
    d, h, lieu = v["date"], v["heure"], v["lieu"]
    quand = dt.datetime(d["a"], d["m"], d["j"], h["h"], h["min"], tzinfo=cc.ZoneInfo(lieu["fuseau"]))
    if v.get("utc") is not None and v["lieu"].get("pays") and abs(quand.timestamp() * 1000 - v["utc"]) > 1000:
        raise SystemExit("L'aperçu et le générateur ne trouvent pas la même heure : à vérifier avant d'imprimer.")
    im = cc.rendre(lieu["lat"], lieu["lon"], quand, a.prenoms, a.phrase, lieu["lieu"], style, fmt, 300 if fichier else a.dpi)
    if fichier:
        fichiers_client.enregistrer(im, f"{a.sortie.removesuffix('.png')}-carte-du-ciel", "Carte du ciel personnalisée")
    else:
        im.save(a.sortie, dpi=(a.dpi, a.dpi))
        print(f"✅ {a.sortie} : {fmt} {style}, {im.width} × {im.height} points")
    print(f"   {cc.propre(a.prenoms)} | {cc.propre(a.phrase) or '(sans phrase)'} | {lieu['lieu']}"
          f"{' (' + v['pays'] + ')' if v['pays'] else ''} | {cc.date_longue(quand)}{' (heure non donnée : 22 h)' if h.get('defaut') else ''}")


if __name__ == "__main__":
    main()
