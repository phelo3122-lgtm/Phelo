#!/usr/bin/env python3
"""
Source AliExpress (programme d'affiliation, Open Platform) : ce que les clients achètent le plus.

Contrairement à CJ, AliExpress donne de vrais chiffres : les ventes des 30 derniers jours. Il ne dit pas
d'où part le colis (il faudrait l'autorisation « Advanced API »), et la plupart partent de Chine. Le
résultat est donc un « radar » : des idées à chercher chez un fournisseur européen, jamais des produits à
importer tels quels. Le réglage « delivery_days » ne prouve rien : AliExpress renvoie les mêmes produits
avec ou sans lui (essayé le 30/12/2026).

Les clés viennent de l'environnement : ALI_APP_KEY, ALI_APP_SECRET, ALI_TRACKING_ID (secrets GitHub).
Elles ne s'écrivent ni dans ce fichier, ni dans les journaux, qui sont publics. Les liens d'affiliation
non plus : le robot garde seulement l'adresse simple du produit.

    python3 ali.py [DOSSIER]     # contrôle les clés : ce qu'AliExpress autorise
    ALI_RECHERCHES="custom star map; photo puzzle" python3 ali.py [DOSSIER]     # combien se vend ce genre d'objet ?
    ALI_STOCK_EUROPE=true python3 ali.py [DOSSIER]                              # déjà en France, Espagne, Allemagne, Pologne
"""

import hashlib
import hmac
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import cj

API = "https://api-sg.aliexpress.com/sync"
# Les meilleures ventes demandent l'autorisation « Advanced API » ; la recherche normale, triée par
# nombre de ventes, est ouverte à toutes les applications.
MEILLEURES_VENTES = "aliexpress.affiliate.hotproduct.query"
RECHERCHE = "aliexpress.affiliate.product.query"
VARIANTES = "aliexpress.affiliate.product.sku.detail.get"      # « Advanced API » aussi
PORT = "aliexpress.affiliate.product.shipping.get"             # « Advanced API » aussi
PROMOTIONS = "aliexpress.affiliate.featuredpromo.get"          # les sélections d'AliExpress, par nom
PRODUITS_PROMO = "aliexpress.affiliate.featuredpromo.products.get"
CATEGORIES = "aliexpress.affiliate.category.get"

# AliExpress publie des sélections « stock local » par pays : AEB_FR_LocalStock_…, AEB_Poland_LocalStock_…
STOCK_LOCAL = re.compile(r"(?:^|_)(FR|ES|DE|IT|PL|BE|NL|CZ|France|Spain|Germany|Italy|Poland|Belgium|Netherlands|Czech)_LocalStock", re.I)
PAYS = {"FR": "France", "ES": "Espagne", "DE": "Allemagne", "IT": "Italie", "PL": "Pologne", "BE": "Belgique", "NL": "Pays-Bas",
        "CZ": "Tchéquie", "FRANCE": "France", "SPAIN": "Espagne", "GERMANY": "Allemagne", "ITALY": "Italie", "POLAND": "Pologne",
        "BELGIUM": "Belgique", "NETHERLANDS": "Pays-Bas", "CZECH": "Tchéquie"}
RAYONS_UTILES = re.compile(r"home & garden|toys|hobb|light|jewel|school|wedding|event|furniture|gift|novelt", re.I)


class ErreurAli(Exception):
    """AliExpress ne répond pas, ou refuse la demande."""


class AccesRefuse(ErreurAli):
    """L'application n'a pas l'autorisation nécessaire pour cet appel."""


class ClientAli:
    def __init__(self, cle, secret, suivi="default", base=None, pause=1.0):
        self.cle, self.secret, self.suivi = cle.strip(), secret.strip(), (suivi or "default").strip()
        self.base = base or os.environ.get("ALI_API_BASE") or API
        self.pause, self.dernier, self.appels = pause, 0.0, 0

    def signer(self, params):
        """HMAC-SHA256 des paramètres triés (format de l'Open Platform)."""
        chaine = "".join(f"{k}{params[k]}" for k in sorted(params))
        return hmac.new(self.secret.encode(), chaine.encode(), hashlib.sha256).hexdigest().upper()

    def masquer(self, texte):
        texte = str(texte)
        for secret in (self.secret, self.cle):
            if secret:
                texte = texte.replace(secret, "***")
        return texte

    def _envoyer(self, params):
        req = urllib.request.Request(self.base, data=urllib.parse.urlencode(params).encode(), headers={
            "Content-Type": "application/x-www-form-urlencoded;charset=utf-8"})
        with urllib.request.urlopen(req, timeout=30) as rep:
            return json.loads(rep.read().decode())

    def appel(self, methode, **metier):
        """Le contenu utile de la réponse (« result »). Lève ErreurAli si AliExpress refuse."""
        for essai in range(4):
            time.sleep(max(0.0, self.pause - (time.monotonic() - self.dernier)))
            params = {"app_key": self.cle, "method": methode, "sign_method": "sha256",
                      "timestamp": str(int(time.time() * 1000)),
                      **{k: str(v) for k, v in metier.items() if v not in ("", None)}}
            params["sign"] = self.signer(params)
            self.appels += 1
            try:
                rep = self._envoyer(params)
            except (OSError, ValueError) as e:                   # coupure, réponse illisible
                if essai == 3:
                    raise ErreurAli(self.masquer(f"pas de réponse ({e})")) from None
                time.sleep(2 * (essai + 1) * min(1, self.pause))
                continue
            finally:
                self.dernier = time.monotonic()
            err = rep.get("error_response") or (rep if rep.get("code") not in (None, "0", 0, 200) else None)
            if not err:
                return self._resultat(rep)
            code = str(err.get("code", ""))
            detail = " ".join(str(err[c]) for c in ("msg", "message", "sub_code", "sub_msg") if err.get(c))
            if "limit" in code.lower() and essai < 3:            # trop d'appels d'un coup
                time.sleep(2 * (essai + 1) * min(1, self.pause))
                continue
            refus = "permission" in (code + detail).lower()
            raise (AccesRefuse if refus else ErreurAli)(self.masquer(f"{code} : {detail}"))
        raise ErreurAli("trop d'appels")

    def _resultat(self, rep):
        corps = next((v for k, v in rep.items() if k.endswith("_response") and isinstance(v, dict)), rep)
        bloc = corps.get("resp_result", corps)
        if isinstance(bloc, str):
            bloc = json.loads(bloc)
        code = str((bloc or {}).get("resp_code", 200))
        if code == "405":                                        # « The result is empty »
            return {}
        if code != "200":
            raise ErreurAli(self.masquer(f"{code} : {bloc.get('resp_msg', '')}"))
        return (bloc or {}).get("result") or {}


def liste(contenu, *cles):
    """AliExpress range ses listes de deux façons : [..] ou {"product": [..]}."""
    for c in cles:
        contenu = contenu.get(c) if isinstance(contenu, dict) else contenu
    if isinstance(contenu, dict):
        contenu = next((v for v in contenu.values() if isinstance(v, list)), [])
    return [e for e in contenu or [] if isinstance(e, dict)]


# --------------------------------------------------------------------------
# Radar : les ventes des 30 derniers jours, dans la niche de la boutique
# --------------------------------------------------------------------------

def reglages(client, **autres):
    # Titres en anglais : les filtres (niche, marques, rayons) sont faits pour cette langue
    return {"target_currency": "EUR", "target_language": "EN", "ship_to_country": "FR",
            "tracking_id": client.suivi, "sort": "LAST_VOLUME_DESC", "page_size": 50, **autres}


def fiche(b, mots):
    numero = str(b.get("product_id", ""))
    return {"id": numero, "titre": str(b.get("product_title") or "").strip(),
            "ventes_30j": int(cj.nombre(b.get("lastest_volume"))), "prix": cj.nombre(b.get("target_sale_price")),
            "avis_pct": cj.nombre(b.get("evaluate_rate")), "image": b.get("product_main_image_url") or "",
            "recherche": mots, "lien": f"https://fr.aliexpress.com/item/{numero}.html"}


def sans_doublon(fiches):
    """Le même objet est souvent vendu par dix vendeurs, sous presque le même titre : on garde le plus vendu.
    Les ventes ne s'additionnent pas, AliExpress donne parfois le même chiffre à deux vendeurs."""
    gardees = []
    for f in fiches:
        mots = set(re.findall(r"[a-z]{3,}", f["titre"].lower()))
        jumeau = next((g for m, g in gardees if len(mots & m) >= 0.6 * len(mots | m)), None)
        if jumeau:
            jumeau["vendeurs"] += 1
        else:
            gardees.append((mots, dict(f, vendeurs=1)))
    return [g for _, g in gardees]


def recolter(client, cfg, garder, chemin_historique, jour, pages=1, melanger=None):
    """Les objets les plus achetés. « garder(numero, titre) » écarte marques, hors saison et déjà vus ;
    « melanger(fiches) » fait alterner les rayons. Renvoie (radar, bilan)."""
    methode, trouves, erreurs = MEILLEURES_VENTES, {}, {}
    for mots in cfg["recherches_supplementaires"]:
        for page in range(1, pages + 1):
            demande = reglages(client, keywords=mots, page_no=page)
            try:
                try:
                    recus = liste(client.appel(methode, **demande), "products")
                except AccesRefuse:
                    if methode == RECHERCHE:
                        raise
                    methode = RECHERCHE
                    recus = liste(client.appel(methode, **demande), "products")
            except AccesRefuse:
                raise
            except ErreurAli as e:
                erreurs[mots] = str(e)
                break
            for b in recus:
                f = fiche(b, mots)
                if f["id"] and f["titre"]:
                    trouves.setdefault(f["id"], f)
            if len(recus) < 20:                                  # dernière page
                break
    if erreurs and not trouves:
        raise ErreurAli(next(iter(erreurs.values())))

    histo = cj.noter_historique(cj.lire_historique(chemin_historique),
                                {n: {"id": n, "boutiques": f["ventes_30j"]} for n, f in trouves.items()}, jour)
    os.makedirs(os.path.dirname(os.path.abspath(chemin_historique)), exist_ok=True)
    with open(chemin_historique, "w", encoding="utf-8") as f:
        json.dump(histo, f, separators=(",", ":"))

    radar = [f for f in trouves.values() if f["ventes_30j"] >= cfg["ventes_min"]
             and cj.dans_la_niche(f["titre"]) and garder(f["id"], f["titre"])]
    for f in radar:
        f["progression"] = cj.progression(histo, f["id"], jour)
    radar = sans_doublon(sorted(radar, key=lambda f: -f["ventes_30j"]))
    if melanger:
        radar = melanger(radar)
    print(f"  {len(trouves)} produits différents, {len(radar)} dans la niche cadeaux et déco"
          + (f", {len(erreurs)} recherches sans réponse" if erreurs else ""))
    return radar[:40], {"appels": client.appels, "advanced_api": methode == MEILLEURES_VENTES,
                        "produits_differents": len(trouves), "dans_la_niche": len(radar), "erreurs": erreurs}


# --------------------------------------------------------------------------
# Contrôle des clés (lancement à la main, onglet Actions)
# --------------------------------------------------------------------------

def etudier(client, recherches):
    """Avant de créer une fiche : combien se vend ce genre d'objet ? Les plus vendus de chaque recherche, sans
    filtre, et la part des 50 premiers vraiment achetés (plus de 100 ventes en 30 jours)."""
    etude = {}
    for mots in recherches:
        try:
            recus = [fiche(b, mots) for b in liste(client.appel(RECHERCHE, **reglages(client, keywords=mots, page_no=1)), "products")]
        except AccesRefuse:
            raise
        except ErreurAli as e:
            etude[mots] = {"erreur": str(e)}
            continue
        recus.sort(key=lambda f: -f["ventes_30j"])
        etude[mots] = {"produits": len(recus), "ventes_30j": sum(f["ventes_30j"] for f in recus),
                       "plus_de_100": sum(f["ventes_30j"] > 100 for f in recus),
                       "premiers": [{k: f[k] for k in ("titre", "ventes_30j", "prix", "avis_pct", "lien", "image")} for f in recus[:12]]}
    return etude


def stock_europe(client, garder=lambda titre: True, pages=30, grande_selection=3000, pages_par_rayon=6):
    """Les produits des sélections « stock local » d'un pays de l'Union européenne, du plus vendu au moins vendu.
    Une petite sélection est lue en entier ; une grande, rayon par rayon. Renvoie {pays: {selection, lus, produits}}."""
    selections = {}
    for p in liste(client.appel(PROMOTIONS, fields="promo_name,promo_desc,product_num"), "promos"):
        m = STOCK_LOCAL.search(str(p.get("promo_name")))
        if m:
            selections[PAYS[m.group(1).upper()]] = (p["promo_name"], int(cj.nombre(p.get("product_num"))))
    rayons = [None]
    if any(n > grande_selection for _, n in selections.values()):
        rayons = [str(c["category_id"]) for c in liste(client.appel(CATEGORIES), "categories")
                  if not c.get("parent_category_id") and RAYONS_UTILES.search(str(c.get("category_name")))] or [None]
    resultat = {}
    for pays, (nom, nombre) in sorted(selections.items()):
        trouves, erreur, lus = {}, "", 0
        grande = nombre > grande_selection
        for rayon in rayons if grande else [None]:
            for page in range(1, (pages_par_rayon if grande else pages) + 1):
                try:
                    recus = liste(client.appel(PRODUITS_PROMO, promotion_name=nom, category_id=rayon, page_no=page, page_size=50,
                                               sort="volumeDesc", country="FR", target_currency="EUR", target_language="EN",
                                               tracking_id=client.suivi), "products")
                except ErreurAli as e:
                    erreur = str(e)
                    break
                lus += len(recus)
                for b in recus:
                    f = dict(fiche(b, nom), categorie=str(b.get("second_level_category_name") or b.get("first_level_category_name") or ""))
                    if f["id"] and f["titre"] and garder(f["titre"]):
                        trouves.setdefault(f["id"], dict(f, niche=cj.dans_la_niche(f["titre"], f["categorie"])))
                if len(recus) < 20:
                    break
        resultat[pays] = {"selection": nom, "annonces": nombre, "lus": lus, "erreur": erreur,
                          "produits": sorted(trouves.values(), key=lambda f: -f["ventes_30j"])}
    return resultat


def controler(client):
    """Essaie chaque appel utile, une fois. Ne garde ni clé, ni lien d'affiliation, ni nom de vendeur."""
    rapport = {"date": time.strftime("%Y-%m-%d %H:%M"), "autorisations": {}, "port": None}

    def essayer(nom, methode, **metier):
        try:
            resultat = client.appel(methode, **metier)
            rapport["autorisations"][nom] = "ok"
            return resultat
        except ErreurAli as e:
            rapport["autorisations"][nom] = str(e)
            return {}

    trouves = liste(essayer("recherche", RECHERCHE, **reglages(client, keywords="candle holder", page_no=1)), "products")
    # Ce qu'AliExpress dit de chaque produit, et le délai annoncé vers la France : y a-t-il un signe d'un stock en Europe ?
    rapport["champs"] = sorted({c for p in trouves for c in p})
    delais = [str(p.get("ship_to_days") or "?") for p in trouves]
    rapport["delais"] = {d: delais.count(d) for d in sorted(set(delais))}
    rapport["promotions"] = {str(p.get("promo_name")): p.get("product_num") for p in liste(
        essayer("sélections", PROMOTIONS, fields="promo_name,promo_desc,product_num"), "promos")}
    essayer("meilleures ventes", MEILLEURES_VENTES, **reglages(client, keywords="candle holder", page_no=1))
    if trouves:
        p = trouves[0]
        lieu = {"target_currency": "EUR", "target_language": "FR", "ship_to_country": "FR"}
        essayer("variantes", VARIANTES, product_id=p["product_id"], need_deliver_info="Yes", **lieu)
        # Le jour où cet appel est autorisé, sa réponse dira comment lire le pays de départ
        rapport["port"] = essayer("port et pays de départ", PORT, product_id=p["product_id"], sku_id=p.get("sku_id"),
                                  target_sale_price=p.get("target_sale_price"), tax_rate=p.get("tax_rate"), **lieu)
    return rapport


def main():
    cle, secret = os.environ.get("ALI_APP_KEY", ""), os.environ.get("ALI_APP_SECRET", "")
    if not cle or not secret:
        sys.exit("Il manque ALI_APP_KEY ou ALI_APP_SECRET dans les secrets GitHub.")
    client = ClientAli(cle, secret, os.environ.get("ALI_TRACKING_ID", ""))
    # Un copier-coller raté se voit à la forme, sans rien montrer de la clé
    print(f"App Key : {'forme habituelle' if client.cle.isdigit() else 'pas seulement des chiffres, à recopier'} ; App Secret : "
          f"{'forme habituelle' if client.secret.isalnum() and len(client.secret) >= 20 else 'forme inattendue, à recopier'}")
    dossier = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(dossier, exist_ok=True)
    if os.environ.get("ALI_STOCK_EUROPE", "").lower() == "true":
        import bot
        stock = stock_europe(client, bot.titre_autorise)
        for pays, s in stock.items():
            print(f"{pays} : {s['lus']} produits lus sur {s['annonces']} annoncés, {len(s['produits'])} gardés, "
                  f"{sum(f['niche'] for f in s['produits'])} dans la niche" + (f", {s['erreur']}" if s["erreur"] else ""))
            s["produits"] = [{k: f[k] for k in ("titre", "ventes_30j", "prix", "avis_pct", "categorie", "niche", "lien", "image")}
                             for f in s["produits"] if f["ventes_30j"] >= 3][:500]
        with open(os.path.join(dossier, "aliexpress-stock-europe.json"), "w", encoding="utf-8") as f:
            json.dump({"date": time.strftime("%Y-%m-%d"), "pays": stock}, f, ensure_ascii=False, indent=1)
        return
    recherches = [r.strip() for r in os.environ.get("ALI_RECHERCHES", "").split(";") if r.strip()]
    if recherches:
        etude = etudier(client, recherches[:40])
        for mots, e in etude.items():
            print(f"{mots} : " + (e.get("erreur") or f"{e['ventes_30j']} ventes en 30 jours pour {e['produits']} produits"))
        with open(os.path.join(dossier, "aliexpress-etude.json"), "w", encoding="utf-8") as f:
            json.dump({"date": time.strftime("%Y-%m-%d"), "recherches": etude}, f, ensure_ascii=False, indent=1)
        return
    rapport = controler(client)
    for nom, etat in rapport["autorisations"].items():
        print(f"{nom} : {etat}")
    with open(os.path.join(dossier, "aliexpress-controle.json"), "w", encoding="utf-8") as f:
        json.dump(rapport, f, ensure_ascii=False, indent=1)
    if rapport["autorisations"].get("recherche") != "ok":
        sys.exit("Les clés ne marchent pas encore.")


if __name__ == "__main__":
    main()
