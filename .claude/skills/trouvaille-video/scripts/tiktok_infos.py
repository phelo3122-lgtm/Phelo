#!/usr/bin/env python3
"""Infos publiques d'une vidéo TikTok à partir de son lien : légende, chiffres, son.

    python3 tiktok_infos.py https://vm.tiktok.com/XXXXXXX/ [autre lien…]
    python3 tiktok_infos.py --json LIEN          # tout en JSON (pour comparer)

Donne l'auteur et ses abonnés, la date, la durée, la légende, les hashtags, le son,
les vues, j'aime, commentaires, partages et enregistrements, plus les taux pour 100
vues. Ces taux servent à comparer des vidéos entre elles : on regarde surtout les
partages et les enregistrements, signes que le produit intéresse vraiment.
Le script ne télécharge pas la vidéo. Pour analyser les images, l'utilisateur
l'enregistre dans TikTok (Partager → Enregistrer la vidéo) et l'envoie, ou envoie
des captures.
Besoin : accès réseau à www.tiktok.com et vm.tiktok.com.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import urllib.error
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


def lire_page(lien):
    req = urllib.request.Request(lien, headers={"User-Agent": UA, "Accept": "text/html",
                                                "Accept-Language": "fr-FR,fr;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.geturl(), r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"TikTok a répondu {e.code} pour {lien}. Réessaie, ou envoie des captures.")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise SystemExit(f"Impossible d'ouvrir {lien} ({e}). Si le réseau bloque tiktok.com, "
                         "il faut l'autoriser dans les réglages de l'environnement ; sinon, envoie des captures.")


def extraire(lien):
    url, html = lire_page(lien)
    m = re.search(r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise SystemExit("Page TikTok illisible (vérification anti-robot ?). Envoie plutôt des captures.")
    detail = json.loads(m.group(1)).get("__DEFAULT_SCOPE__", {}).get("webapp.video-detail", {})
    item = (detail.get("itemInfo") or {}).get("itemStruct")
    if not item:
        raise SystemExit(f"Vidéo introuvable (privée, supprimée ou lien de profil ?) : {url}")
    st = {k: int(v) for k, v in (item.get("stats") or {}).items() if str(v).isdigit()}
    video, musique, auteur = item.get("video") or {}, item.get("music") or {}, item.get("author") or {}
    date = dt.datetime.fromtimestamp(int(item.get("createTime") or 0), dt.timezone.utc)
    return {
        "lien": url.split("?")[0],
        "auteur": auteur.get("uniqueId"),
        "abonnes": (item.get("authorStats") or {}).get("followerCount"),
        "date": date.strftime("%d/%m/%Y"),
        "duree_s": video.get("duration"),
        "diaporama_photos": "imagePost" in item,
        "legende": item.get("desc", ""),
        "hashtags": [t["hashtagName"] for t in item.get("textExtra") or [] if t.get("hashtagName")],
        "son": f"{musique.get('title', '?')} — {musique.get('authorName', '?')}"
               + (" (son original)" if musique.get("original") else ""),
        "publicite": bool(item.get("isAd")),
        "vues": st.get("playCount", 0), "jaime": st.get("diggCount", 0),
        "commentaires": st.get("commentCount", 0), "partages": st.get("shareCount", 0),
        "enregistrements": st.get("collectCount", 0),
    }


def ent(n):
    return f"{n:,}".replace(",", " ") if isinstance(n, int) else str(n)


def taux(n, vues):
    return f"{100 * n / vues:.1f} %".replace(".", ",") if vues else "—"


def afficher(i):
    v = i["vues"]
    print(f"🎬 {i['lien']}")
    print(f"   @{i['auteur']} ({ent(i['abonnes'])} abonnés) · publiée le {i['date']} · "
          f"{i['duree_s']} s{' · diaporama photo' if i['diaporama_photos'] else ''}"
          f"{' · sponsorisée' if i['publicite'] else ''}")
    print(f"   Légende : {i['legende'] or '(vide)'}")
    if i["hashtags"]:
        print("   Hashtags : " + " ".join("#" + h for h in i["hashtags"]))
    print(f"   Son : {i['son']}")
    print(f"   Vues {ent(v)} · j'aime {ent(i['jaime'])} ({taux(i['jaime'], v)}) · "
          f"commentaires {ent(i['commentaires'])} ({taux(i['commentaires'], v)}) · "
          f"partages {ent(i['partages'])} ({taux(i['partages'], v)}) · "
          f"enregistrements {ent(i['enregistrements'])} ({taux(i['enregistrements'], v)})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("liens", nargs="+")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    resultats = []
    for lien in a.liens:
        try:
            resultats.append(extraire(lien.strip()))
        except SystemExit as e:
            print(f"⚠️  {e}", file=sys.stderr)
    if a.json:
        print(json.dumps(resultats, ensure_ascii=False, indent=2))
    else:
        for i in resultats:
            afficher(i)
    if not resultats:
        sys.exit(1)


if __name__ == "__main__":
    main()
