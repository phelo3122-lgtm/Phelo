"""Envoie des images ou des vidéos dans Shopify (Contenu → Fichiers) pour le thème : logo, bannière, film…

Usage :
    export SHOPIFY_FLAG_STORE=<boutique>.myshopify.com
    source scripts/env.sh
    python3 scripts/fichier.py <image.png> [<image2.png> ...] [--alt "texte alternatif"]

Pour chaque fichier, affiche la valeur à mettre dans les réglages du thème, par exemple
"logo": "shopify://shop_images/trouvaille-logo-brun.png" ou "shopify://files/videos/film.mp4".
Une image dont le nom existe déjà dans Fichiers n'est pas renvoyée (Shopify ajouterait un
suffixe au nom) : donner un nouveau nom à chaque nouvelle version (…-brun.png, …-v2.png).
Rien n'est visible des clients tant que le thème ne s'en sert pas.
"""
import os, sys, time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fiche  # noqa: E402  (connexion, envoi de fichier)

TROUVER = """query($q: String!) { files(first: 10, query: $q) { nodes {
  id fileStatus ... on MediaImage { image { url } } ... on Video { filename } } } }"""
ETAT = """query($id: ID!) { node(id: $id) { ... on MediaImage { fileStatus image { url } } ... on Video { fileStatus filename } } }"""
CREER = """mutation($f: [FileCreateInput!]!) { fileCreate(files: $f) {
  files { id fileStatus } userErrors { field message } } }"""


def nom_cdn(url):
    return os.path.basename(urllib.parse.urlparse(url or "").path)


def deja_la(nom):
    for n in fiche.gql(TROUVER, {"q": f"filename:{nom}"})["files"]["nodes"]:
        if (n.get("filename") or nom_cdn((n.get("image") or {}).get("url"))) == nom:
            return n
    return None


def envoyer(chemin, alt):
    nom = os.path.basename(chemin)
    n = deja_la(nom)
    if n:
        print(f"Déjà dans Fichiers : {nom}")
        return nom
    source = fiche.televerser(chemin)
    d = fiche.gql(CREER, {"f": [{"originalSource": source, "contentType": "VIDEO" if fiche.est_video(chemin) else "IMAGE", "alt": alt}]})
    fid = fiche.verifier(d["fileCreate"], "fileCreate")["files"][0]["id"]
    for _ in range(100 if fiche.est_video(chemin) else 40):
        n = fiche.gql(ETAT, {"id": fid})["node"] or {}
        if n.get("fileStatus") == "READY" and n.get("filename"):
            return n["filename"]
        if n.get("fileStatus") == "READY" and (n.get("image") or {}).get("url"):
            return nom_cdn(n["image"]["url"])
        if n.get("fileStatus") == "FAILED":
            raise SystemExit(f"Shopify a refusé {nom}")
        time.sleep(3)
    raise SystemExit(f"{nom} : toujours en traitement chez Shopify, relancer plus tard")


def main():
    args, alt = sys.argv[1:], "Logo Trouvaille"
    if "--alt" in args:
        i = args.index("--alt")
        if i + 1 >= len(args):
            raise SystemExit("--alt : il manque le texte")
        alt = args[i + 1]
        del args[i:i + 2]
    images = [a for a in args if not a.startswith("--")]
    if not images:
        raise SystemExit(__doc__)
    for chemin in images:
        if not os.path.isfile(chemin):
            raise SystemExit(f"Fichier introuvable : {chemin}")
        nom = envoyer(chemin, alt=alt)
        print(f"✅ {os.path.basename(chemin)} → shopify://{'files/videos' if fiche.est_video(chemin) else 'shop_images'}/{nom}")


if __name__ == "__main__":
    main()
