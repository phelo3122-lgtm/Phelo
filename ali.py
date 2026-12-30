#!/usr/bin/env python3
"""
AliExpress (programme d'affiliation, Open Platform) : ce qui se vend le plus, livrable en France.

Les clés viennent de l'environnement : ALI_APP_KEY, ALI_APP_SECRET, ALI_TRACKING_ID (secrets GitHub).
Elles ne s'écrivent ni dans ce fichier, ni dans les journaux, qui sont publics.

    python3 ali.py [DOSSIER]     # contrôle les clés : ce qu'AliExpress autorise et ce qu'il renvoie
"""

import hashlib
import hmac
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api-sg.aliexpress.com/sync"
# Les meilleures ventes demandent l'autorisation « Advanced API » ; la recherche normale, triée par
# nombre de ventes, est ouverte à toutes les applications.
MEILLEURES_VENTES = "aliexpress.affiliate.hotproduct.query"
RECHERCHE = "aliexpress.affiliate.product.query"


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
# Contrôle des clés (lancement à la main, onglet Actions)
# --------------------------------------------------------------------------

FRANCE = {"target_currency": "EUR", "target_language": "FR", "ship_to_country": "FR"}


def controler(client):
    """Essaie chaque appel utile. Ne garde ni clé, ni lien d'affiliation, ni nom de vendeur."""
    rapport = {"date": time.strftime("%Y-%m-%d %H:%M"), "autorisations": {}, "livraison": [], "champs": [],
               "exemples": [], "detail": {}}
    commun = {**FRANCE, "tracking_id": client.suivi, "page_size": 50, "page_no": 1, "sort": "LAST_VOLUME_DESC"}

    def essayer(nom, methode, **metier):
        try:
            resultat = client.appel(methode, **metier)
            rapport["autorisations"][nom] = "ok"
            return resultat
        except ErreurAli as e:
            rapport["autorisations"][nom] = str(e)
            return {}

    essayer("meilleures ventes", MEILLEURES_VENTES, keywords="home decor gift", **commun)
    base = liste(essayer("recherche", RECHERCHE, keywords="home decor gift", **commun), "products")
    if rapport["autorisations"]["recherche"] != "ok":
        return rapport
    rapport["champs"] = sorted({c for p in base for c in p})
    for mots in ("home decor gift", "3d wooden puzzle", "mug gift", "candle holder"):
        for reglage in ({}, {"delivery_days": 10}, {"delivery_days": 7}, {"delivery_days": 5}, {"delivery_days": 3},
                        {"platform_product_type": "PLAZA"}):
            try:
                r = client.appel(RECHERCHE, keywords=mots, **commun, **reglage)
            except ErreurAli as e:
                rapport["livraison"].append({"mots": mots, **reglage, "erreur": str(e)})
                continue
            produits = liste(r, "products")
            rapport["livraison"].append({"mots": mots, **reglage, "total": r.get("total_record_count"), "recus": len(produits)})
            garder = ("product_id", "product_title", "target_sale_price", "lastest_volume", "evaluate_rate", "ship_to_days",
                      "platform_product_type", "tax_rate", "second_level_category_name")
            rapport["exemples"] += [{"mots": mots, **reglage, **{c: p.get(c) for c in garder}} for p in produits[:4]]
    if base:
        numero = base[0]["product_id"]
        for nom, methode, autres in (
                ("fiche", "aliexpress.affiliate.productdetail.get", {"product_ids": numero, "country": "FR"}),
                ("variantes", "aliexpress.affiliate.product.sku.detail.get",
                 {"product_id": numero, "ship_to_country": "FR", "need_deliver_info": "Yes"}),
                ("port", "aliexpress.affiliate.product.shipping.get",
                 {"product_id": numero, "ship_to_country": "FR", "tax_rate": "0.2"})):
            r = essayer(nom, methode, target_currency="EUR", target_language="FR", tracking_id=client.suivi, **autres)
            rapport["detail"][nom] = structure(r)
    rapport["appels"] = client.appels
    return rapport


def structure(valeur, niveau=0):
    """Les noms des champs et le type de chaque valeur, sans les valeurs (sauf pays et délais)."""
    if isinstance(valeur, dict):
        return {c: (v if any(m in c for m in ("country", "days", "delivery", "ship")) and not isinstance(v, (dict, list))
                    else structure(v, niveau + 1)) for c, v in valeur.items()} if niveau < 6 else "…"
    if isinstance(valeur, list):
        return [structure(v, niveau + 1) for v in valeur[:2]]
    return type(valeur).__name__


def main():
    cle, secret = os.environ.get("ALI_APP_KEY", ""), os.environ.get("ALI_APP_SECRET", "")
    if not cle or not secret:
        sys.exit("Il manque ALI_APP_KEY ou ALI_APP_SECRET dans les secrets GitHub.")
    client = ClientAli(cle, secret, os.environ.get("ALI_TRACKING_ID", ""))
    # Un copier-coller raté se voit à la forme, sans rien montrer de la clé
    print(f"App Key : {'forme habituelle' if client.cle.isdigit() else 'pas seulement des chiffres, à recopier'} ; App Secret : "
          f"{'forme habituelle' if client.secret.isalnum() and len(client.secret) >= 20 else 'forme inattendue, à recopier'}")
    rapport = controler(client)
    for nom, etat in rapport["autorisations"].items():
        print(f"{nom} : {etat}")
    for l in rapport["livraison"]:
        print(l)
    dossier = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(dossier, exist_ok=True)
    with open(os.path.join(dossier, "aliexpress-controle.json"), "w", encoding="utf-8") as f:
        json.dump(rapport, f, ensure_ascii=False, indent=1)
    if rapport["autorisations"].get("recherche") != "ok":
        sys.exit("Les clés ne marchent pas encore.")


if __name__ == "__main__":
    main()
