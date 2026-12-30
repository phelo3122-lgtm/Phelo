#!/usr/bin/env python3
"""
Source CJdropshipping : les produits que le plus de boutiques vendent, en stock en Europe.

Accès officiel et gratuit : https://developers.cjdropshipping.com (compte gratuit, clé « API Key »).
La clé vient de la variable d'environnement CJ_API_KEY (secret GitHub). Elle ne s'écrit ni dans ce
dépôt, ni dans les messages du robot.

CJ ne donne pas le nombre de ventes. Le robot se sert de ce que CJ donne vraiment :
- « listedNum » : combien de boutiques ont mis le produit en vente ;
- la liste « tendance » de CJ (productFlag = 0) ;
- la progression : le robot note listedNum chaque jour dans historique.json. Un produit ajouté par
  40 boutiques de plus en une semaine est en train de monter.

Seuls les produits en stock dans l'Union européenne sont gardés : pas de douane, livraison courte.
CJ les range dans deux listes, que le robot lit toutes les deux :
- /product/listV2 : les entrepôts de CJ (fin 2026, presque uniquement du maquillage en Europe) ;
- /product/list : des fournisseurs installés en Europe. Beaucoup ne livrent que leur propre pays :
  seul le calcul du port jusqu'en France dit lesquels sont utilisables.

Le « radar » regarde en plus ce que les boutiques du monde entier vendent le plus, d'où que parte le
colis. Il dit quel genre d'objet chercher en Europe ; rien n'y est à importer tel quel.

Règles de CJ pour un compte gratuit : 1 appel par seconde et 50 000 points par jour (une liste coûte
50 points, une fiche ou un calcul de port 10). Une recherche complète en utilise moins de 12 000.
Sans aucun achat pendant 30 jours, CJ met l'accès en pause (code 1600014) ; il se rouvre dans My CJ, page API.
"""

import html
import http.client
import json
import math
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

API = "https://developers.cjdropshipping.com/api2.0/v1"
SITE = "https://cjdropshipping.com"
TAUX_BCE = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"

# Un colis qui part de l'Union européenne n'a ni douane ni frais d'import en arrivant en France.
UE = {
    "FR": "France", "DE": "Allemagne", "BE": "Belgique", "ES": "Espagne", "IT": "Italie",
    "NL": "Pays-Bas", "PL": "Pologne", "CZ": "Tchéquie", "AT": "Autriche", "LU": "Luxembourg",
    "PT": "Portugal", "SK": "Slovaquie", "SI": "Slovénie", "HU": "Hongrie", "HR": "Croatie",
    "RO": "Roumanie", "BG": "Bulgarie", "GR": "Grèce", "DK": "Danemark", "SE": "Suède",
    "FI": "Finlande", "EE": "Estonie", "LV": "Lettonie", "LT": "Lituanie", "IE": "Irlande",
    "MT": "Malte", "CY": "Chypre",
}

# La boutique vend des cadeaux et de la déco : le reste n'a rien à y faire, même très vendu.
_NICHE = re.compile(
    r"\b(gifts?|decors?|decorations?|decorative|ornaments?|vases?|flowers?|floral|roses?|tulips?"
    r"|bouquets?|candles?|candlesticks?|lamps?|(night|fairy|string|sunset|galaxy|moon|star)[\s-]?lights?"
    r"|lanterns?|projectors?|music(al)?[\s-]?box(es)?|jewel(le)?ry[\s-]?(box(es)?|organizers?|holders?)"
    r"|trinkets?|(photo|picture)[\s-]?(frames?|albums?)|scrapbooks?|puzzles?|building[\s-]?blocks?"
    r"|bricks?|figurines?|statues?|sculptures?|wall[\s-]?(art|hangings?|clocks?|stickers?)|wind[\s-]?chimes?"
    r"|dream[\s-]?catchers?|cushions?|pillow[\s-]?(covers?|cases?)|blankets?|mugs?|coasters?|clocks?"
    r"|hourglass(es)?|snow[\s-]?globes?|crystals?|terrariums?|planters?|flower[\s-]?pots?|incense"
    r"|keepsakes?|engraved|personali[sz]ed|customi[sz]ed|couples?|valentines?|weddings?|anniversary"
    r"|christmas|tapestr(y|ies)|bookends?|book[\s-]?nooks?|miniatures?|resin"
    r"|necklaces?|bracelets?|key[\s-]?(chains?|rings?)|plush(es|ies)?|teddy|tea[\s-]?(sets?|pots?)|teapots?"
    r"|(wine|whiske?y)[\s-]?(glass(es)?|sets?|openers?|holders?|racks?)|decanters?|diffusers?|humidifiers?|newton"
    r"|desk[\s-]?(toys?|ornaments?|organizers?|decorations?)|journals?|levitating)\b")
_HORS_NICHE = re.compile(
    r"\b(phones?|iphone|tablet|laptop|dress(es)?|t?[\s-]?shirts?|blouses?|pants|trousers|jeans|shorts"
    r"|skirts?|shoes?|sneakers?|boots?|sandals?|slippers?|bras?|underwear|lingerie|panties|hoodies?"
    r"|jackets?|coats?|sweaters?|cardigans?|pajamas?|socks?|stockings?|swimsuits?|bikinis?|jumpsuits?"
    r"|leash(es)?|(dog|cat|pet)[\s-]?(collars?|beds?|toys?|bowls?|food|clothes|hair|supplies|litter)"
    r"|car|cars|vehicles?|motorcycles?|bikes?|bicycles?|drills?|wrench(es)?|cables?|chargers?|adapters?"
    r"|nails?|lash(es)?|eyelash(es)?|wigs?|makeup|fitness|yoga|dumbbells?|knife|knives|guns?|vapes?"
    r"|sexy?|vibrators?|costumes?|cosplay|mattress(es)?|duvets?|quilts?|(bed|fitted)[\s-]?sheets?"
    r"|(hand|shoulder|crossbody|tote|shopper|waist|belt|chest)[\s-]?bags?|backpacks?"
    r"|(round|v|crew)[\s-]?neck|two[\s-]?piece[\s-](sets?|suits?|outfits?)"
    r"|shears?|secateurs?|pruners?|pruning|hedges?|lawn|mowers?|flashlights?|torch(es)?|ceiling|facial|steamers?|puppy|kitten|pets[\s-]accessories|for[\s-](dogs?|cats?|pets?)"
    r"|wicks?|mou?lds?|(candle|soap|resin|jewel(le)?ry)[\s-]making"          # fournitures, pas des cadeaux
    r"|soccer|football|hoses?|(?<!baby )(?<!baby-)shower|nesting[\s-](gift[\s-])?box(es)?|waterproof[\s-]storage"
    r"|moisturi[sz]ing|whitening|skin[\s-]?(care|sets?)|body[\s-]?(wash|lotions?|scrubs?|creams?|cleaning|care)"
    r"|acne|yoni|(female|feminine|intimate)[\s-](care|hygiene)|toilets?|cleaners?|cleaning[\s-](agents?|sprays?|kits?)"
    r"|(repair|wall)[\s-]pastes?|putty|sealants?|powders?(?![\s-](blue|pink|coated|room))"
    r"|smart[\s-]?bracelets?|(wrist)?watch(es)?(?![\s-]?(box(es)?|holders?|stands?|cases?|organizers?)))\b")

# Le rayon donné par CJ rattrape un titre trompeur (« Gift Ready » sur un kit anti-acné, « Rose » sur un nettoyant)
_RAYON_EXCLU = re.compile(r"\b(body|skin|hair|nails?|make-?up|beauty|health|razors?|essential oils?|bathroom|cleaning"
                          r"|medical|pets?|dogs?|automobiles?|motorcycles?|phones?)\b")


class ErreurCJ(Exception):
    """CJ refuse ou ne répond pas : la recherche CJ s'arrête, le reste du robot continue."""


class AccesEnPause(ErreurCJ):
    """Compte sans achat depuis 30 jours : ce n'est pas une panne, l'utilisateur rouvre l'accès."""


class QuotaCJ(ErreurCJ):
    """Trop d'appels, ou points du jour épuisés : on garde ce qui est déjà trouvé."""


# --------------------------------------------------------------------------
# Lecture tolérante : CJ mélange nombres, textes et fourchettes de prix
# --------------------------------------------------------------------------

def nombre(val, defaut=0.0):
    """« 3.20-4.80 » -> 3.2 ; « 1,234 » -> 1234 ; None ou texte sans chiffre -> defaut."""
    texte = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", str(val if val is not None else ""))
    m = re.search(r"\d+(?:\.\d+)?", texte)
    return float(m.group()) if m else defaut


def en_liste(val):
    """Liste, texte JSON (« ["a","b"] »), texte simple ou rien -> liste."""
    if isinstance(val, list):
        return val
    if isinstance(val, dict):
        for cle in ("list", "content", "data"):
            if isinstance(val.get(cle), list):
                return val[cle]
        return [val]
    texte = str(val or "").strip()
    if texte.startswith("["):
        try:
            lu = json.loads(texte)
            return lu if isinstance(lu, list) else []
        except ValueError:
            return []
    return [t.strip() for t in texte.split(",") if t.strip()]


def vrai(val):
    return str(val).strip().lower() in ("1", "true", "yes")


def texte_simple(source, limite=1200):
    """Description du fournisseur sans balises HTML ni images."""
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", str(source or ""))
    t = re.sub(r"(?i)<(br|/p|/div|/li|/tr)[^>]*>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\xa0", " ")
    lignes = [re.sub(r"[ \t]+", " ", l).strip() for l in t.splitlines()]
    return "\n".join(l for l in lignes if l)[:limite]


def dans_la_niche(titre, categorie=""):
    t = titre.lower()
    return bool(_NICHE.search(t)) and not _HORS_NICHE.search(t) and not _RAYON_EXCLU.search(categorie.lower())


def lien_produit(numero, titre):
    """Même forme de lien que le site de CJ."""
    nom = re.sub(r" ?&|[,'?]", "", titre.lower()).replace(" ", "-")
    return f"{SITE}/product/{urllib.parse.quote(nom)}-p-{urllib.parse.quote(str(numero))}.html"


# --------------------------------------------------------------------------
# Accès à CJ
# --------------------------------------------------------------------------

class ClientCJ:
    def __init__(self, cle, base="", pause=1.1, attente_quota=20):
        self.cle = cle.strip()
        self.base = (base or os.environ.get("CJ_API_BASE") or API).rstrip("/")
        self.pause = pause                   # 1 appel par seconde pour un compte gratuit
        self.attente_quota = attente_quota
        self.jeton, self.dernier = "", 0.0
        self.appels, self.points = 0, {}

    def connecter(self):
        data = self.envoyer("/authentication/getAccessToken", {"apiKey": self.cle})
        self.jeton = (data or {}).get("accessToken", "") if isinstance(data, dict) else ""
        if not self.jeton:
            raise ErreurCJ("CJ n'a pas donné d'accès : vérifie le secret CJ_API_KEY")

    def lire(self, chemin, **params):
        params = {k: v for k, v in params.items() if v not in ("", None)}
        return self._appel(chemin + ("?" + urllib.parse.urlencode(params) if params else ""))

    def envoyer(self, chemin, corps):
        return self._appel(chemin, json.dumps(corps).encode())

    def _appel(self, chemin, donnees=None):
        # Le 28/12/2026, CJ annonçait encore 50 000 points « restants » après en avoir compté 25 160 : on calcule
        total, utilises = nombre(self.points.get("total"), 1e9), nombre(self.points.get("usedToday"))
        if self.points and min(nombre(self.points.get("remaining"), 1e9), total - utilises) < 500:
            raise QuotaCJ("points CJ du jour presque épuisés")
        entetes = {"User-Agent": "product-research-bot/1.0", "Accept": "application/json"}
        if donnees is not None:
            entetes["Content-Type"] = "application/json"
        if self.jeton:
            entetes["CJ-Access-Token"] = self.jeton
        souci = "pas de réponse"
        for essai in range(3):
            time.sleep(max(0.0, self.pause - (time.monotonic() - self.dernier)))
            statut, rep = self._ouvrir(chemin, donnees, entetes)
            self.dernier = time.monotonic()
            self.appels += 1
            if isinstance(rep.get("pointsInfo"), dict):
                self.points = rep["pointsInfo"]
            code = rep.get("code")
            if statut < 400 and (rep.get("result") is True or rep.get("success") is True or code in (0, 200)):
                return rep.get("data")
            if str(code) == "1600014":
                raise AccesEnPause("accès en pause, sans doute parce que le compte n'a rien acheté depuis 30 jours. "
                                   "Il se rouvre sur cjdropshipping.com : My CJ, puis API")
            # La clé ne doit jamais apparaître dans le journal, même si CJ la répète
            souci = f"{code or statut} {rep.get('message') or ''}".strip()
            souci = souci.replace(self.cle, "***") if self.cle else souci
            trop = statut == 429 or str(code) == "1600200"
            if not trop and statut < 500:
                raise ErreurCJ(souci)
            if essai < 2:
                time.sleep(self.attente_quota * (essai + 1) if trop else min(5, self.attente_quota))
        raise (QuotaCJ if trop else ErreurCJ)(souci)

    def _ouvrir(self, chemin, donnees, entetes):
        req = urllib.request.Request(self.base + chemin, data=donnees, headers=entetes)
        try:
            with urllib.request.urlopen(req, timeout=40) as rep:
                statut, brut = rep.status, rep.read()
        except urllib.error.HTTPError as e:
            statut, brut = e.code, e.read()
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError) as e:
            return 599, {"message": f"connexion impossible ({type(e).__name__})"}
        try:
            lu = json.loads(brut.decode("utf-8", "replace"))
        except ValueError:
            lu = None
        return statut, lu if isinstance(lu, dict) else {"message": "réponse illisible"}


# --------------------------------------------------------------------------
# Recherche
# --------------------------------------------------------------------------

def pays_europe(client, cfg):
    """Pays de l'UE où CJ a un entrepôt, la France d'abord."""
    if cfg.get("cj_pays"):
        return [c for c in cfg["cj_pays"] if c in UE]
    try:
        entrepots = en_liste(client.lire("/product/globalWarehouseList"))
    except QuotaCJ:
        raise
    except ErreurCJ as e:
        print(f"  liste des entrepôts CJ indisponible ({e}) : pays habituels")
        entrepots = []
    codes = {str(e.get("countryCode") or "").upper() for e in entrepots
             if isinstance(e, dict) and not vrai(e.get("disabled"))}
    return [c for c in UE if c in codes] or ["FR", "DE", "ES", "PL", "IT", "CZ"]


def lire_liste(data):
    """data.content[].productList[] (format documenté), ou une simple liste."""
    produits = []
    for bloc in en_liste(data):
        if isinstance(bloc, dict) and isinstance(bloc.get("productList"), list):
            produits.extend(p for p in bloc["productList"] if isinstance(p, dict))
        elif isinstance(bloc, dict) and (bloc.get("id") or bloc.get("pid")):
            produits.append(bloc)
    return produits


def noter_produit(trouves, b, pays, nom, tendance=False, fournisseur=""):
    numero, titre = str(b.get("id") or b.get("pid") or ""), str(b.get("nameEn") or b.get("productNameEn") or "")
    if not numero or not titre:
        return
    f = trouves.setdefault(numero, {
        "id": numero, "titre": " ".join(titre.split()), "boutiques": 0, "tendance": False,
        "prix_usd": nombre(b.get("sellPrice") or b.get("nowPrice")),
        "image": b.get("bigImage") or b.get("productImage") or "",
        "categorie": b.get("twoCategoryName") or b.get("threeCategoryName") or b.get("oneCategoryName")
        or b.get("categoryName") or "",
        "stock": 0, "pays": [], "recherches": [], "fournisseur": fournisseur})
    f["boutiques"] = max(f["boutiques"], int(nombre(b.get("listedNum"))))
    f["stock"] = max(f["stock"], int(nombre(b.get("warehouseInventoryNum"))))
    f["tendance"] = f["tendance"] or tendance
    if pays and pays not in f["pays"]:
        f["pays"].append(pays)
    if nom not in f["recherches"]:
        f["recherches"].append(nom)


def total_annonce(data, recus):
    """Nombre de produits que CJ dit avoir pour cette recherche, toutes pages comprises."""
    data = data if isinstance(data, dict) else {}
    return int(nombre(data.get("totalRecords", data.get("total")), recus))


def chercher(client, cfg, trouves, pays, taux, mots="", tendance=False, taille=100):
    """Entrepôts de CJ, produits repris par le plus de boutiques d'abord. Sans pays : le monde entier (radar)."""
    data = client.lire(
        "/product/listV2", page=1, size=taille, countryCode=pays, isWarehouse="true" if pays else None,
        keyWord=mots, productFlag=0 if tendance else None, orderBy=1, sort="desc",
        startWarehouseInventory=cfg["cj_stock_min"] if pays else None,
        # Les prix de CJ sont en dollars HT, ceux des réglages en euros TTC
        startSellPrice=round(cfg["prix_achat_min"] / taux, 2),
        endSellPrice=round(cfg["prix_achat_max"] / taux, 2),
        features="enable_category")
    produits = lire_liste(data)
    for b in produits:
        noter_produit(trouves, b, pays, mots or ("tendances CJ" if tendance else "entrepôt CJ"), tendance)
    return len(produits), total_annonce(data, len(produits))


def chercher_fournisseurs(client, cfg, trouves, pays, taux, mots=""):
    """Produits envoyés par des fournisseurs installés dans ce pays."""
    data = client.lire("/product/list", pageNum=1, pageSize=200, countryCode=pays, productNameEn=mots,
                       orderBy="listedNum", sort="desc")
    produits = [b for b in en_liste(data) if isinstance(b, dict)]
    for b in produits:
        if cfg["prix_achat_min"] <= nombre(b.get("sellPrice")) * taux <= cfg["prix_achat_max"]:
            noter_produit(trouves, b, pays, mots or "fournisseurs CJ",
                          fournisseur=str(b.get("supplierId") or b.get("supplierName") or "inconnu"))
    return len(produits), total_annonce(data, len(produits))


# --------------------------------------------------------------------------
# Détail d'un produit : variantes, stock en Europe, port jusqu'en France, avis
# --------------------------------------------------------------------------

def stocks_par_variante(source, pays):
    """{vid: stock dans ce pays}, quel que soit l'endroit où CJ range l'inventaire."""
    stocks = {}
    source = source if isinstance(source, dict) else {}
    entrees = []
    for cle in ("variants", "variantList", "variantInventory", "variantInventories"):
        entrees += [e for e in en_liste(source.get(cle)) if isinstance(e, dict)]
    for e in entrees:
        blocs = next((e[c] for c in ("inventories", "inventory") if isinstance(e.get(c), list)), [])
        ici = [b for b in blocs if isinstance(b, dict) and str(b.get("countryCode") or "").upper() == pays]
        if ici:
            stocks[str(e.get("vid"))] = int(sum(
                nombre(b.get("totalInventory", b.get("totalInventoryNum"))) for b in ici))
    return stocks


def lire_variantes(client, detail, numero, pays, stock_min):
    variantes = [v for v in en_liste(detail.get("variants") or detail.get("variantList")) if isinstance(v, dict)]
    stocks = stocks_par_variante(detail, pays)
    if not stocks and str(detail.get("productType")) == "SUPPLIER_SHIPPED_PRODUCT":
        # Produit d'un fournisseur : CJ donne un seul stock, celui du fournisseur
        stocks = {str(v.get("vid")): int(nombre(v["inventoryNum"])) for v in variantes
                  if v.get("inventoryNum") is not None}
    if variantes and not stocks:
        try:
            stocks = stocks_par_variante(client.lire("/product/stock/getInventoryByPid", pid=numero), pays)
        except QuotaCJ:
            raise
        except ErreurCJ:
            stocks = {}
    propres = []
    for v in variantes:
        prix, vid = nombre(v.get("variantSellPrice")), str(v.get("vid") or "")
        stock = stocks.get(vid) if stocks else None        # None = CJ ne le dit pas : à vérifier
        if not vid or not prix or (stocks and (stock or 0) < stock_min):
            continue
        cotes = [nombre(v.get(c)) for c in ("variantLength", "variantWidth", "variantHeight")]
        propres.append({
            "vid": vid, "sku": v.get("variantSku") or "", "prix_usd": prix, "stock": stock,
            "nom": str(v.get("variantKey") or v.get("variantNameEn") or "")[:80],
            "image": v.get("variantImage") or "", "poids_g": nombre(v.get("variantWeight")),
            "colis_mm": "x".join(f"{c:g}" for c in cotes) if all(cotes) else ""})
    return propres


def choisir_port(client, pays, vid, jours_max, destination="FR", quantite=1):
    """Le transporteur le moins cher parmi ceux qui livrent assez vite."""
    options = []
    for o in en_liste(client.envoyer("/logistic/freightCalculate", {
            "startCountryCode": pays, "endCountryCode": destination,
            "products": [{"quantity": quantite, "vid": vid}]})):
        if not isinstance(o, dict) or not o.get("logisticName") or o.get("logisticPrice") is None:
            continue
        jours = [int(j) for j in re.findall(r"\d+", str(o.get("logisticAging") or ""))]
        options.append({
            "nom": str(o["logisticName"]), "delai": str(o.get("logisticAging") or ""),
            "jours": max(jours) if jours else 99,
            # Certains transporteurs ajoutent taxes et dédouanement à côté du prix affiché
            "prix_usd": max(nombre(o.get("totalPostageFee")), nombre(o["logisticPrice"])
                            + nombre(o.get("taxesFee")) + nombre(o.get("clearanceOperationFee")))})
    rapides = [o for o in options if o["jours"] <= jours_max]
    return min(rapides or options, key=lambda o: o["prix_usd"], default=None)


def lire_avis(client, numero):
    """(note sur 100, nombre d'avis) ; (None, 0) s'il y a moins de 3 avis."""
    try:
        data = client.lire("/product/productComments", pid=numero, pageNum=1, pageSize=50)
    except QuotaCJ:
        raise
    except ErreurCJ:
        return None, 0
    notes = [nombre(a.get("score")) for a in en_liste(data) if isinstance(a, dict) and a.get("score")]
    total = int(nombre(data.get("total"), len(notes))) if isinstance(data, dict) else len(notes)
    return (round(sum(notes) / len(notes) * 20, 1), max(total, len(notes))) if len(notes) >= 3 else (None, total)


def en_euros(usd, cfg, taux):
    """Dollars HT -> euros TTC : change, frais de change de la carte, TVA que la micro-entreprise ne récupère pas."""
    return round(usd * taux * (1 + cfg["cj_change_pct"]) * (1 + cfg["cj_tva_pct"]), 2)


def completer(client, f, cfg, taux):
    """Produit prêt pour l'analyse du robot, ou None s'il n'est pas livrable depuis l'Europe.
    f["refus"] dit alors pourquoi : « stock » ou « port »."""
    meilleur = None
    f["refus"] = "stock"
    for pays in f["pays"][:2]:
        detail = client.lire("/product/query", pid=f["id"], countryCode=pays)
        detail = detail[0] if isinstance(detail, list) and detail else detail
        if not isinstance(detail, dict):
            continue
        variantes = lire_variantes(client, detail, f["id"], pays, cfg["cj_stock_min"])
        if not variantes:
            continue
        base = min(variantes, key=lambda v: v["prix_usd"])
        port = choisir_port(client, pays, base["vid"], cfg["cj_jours_max"])
        if not port:
            f["refus"] = "port"
        if port and (meilleur is None or base["prix_usd"] + port["prix_usd"] < meilleur["total"]):
            meilleur = {"total": base["prix_usd"] + port["prix_usd"], "pays": pays, "detail": detail,
                        "variantes": variantes, "base": base, "port": port}
    if meilleur is None:
        return None
    detail, base, port = meilleur["detail"], meilleur["base"], meilleur["port"]
    try:
        # Deux exemplaires dans le même colis : souvent à peine plus cher, donc un bon lot à proposer
        port_2 = choisir_port(client, meilleur["pays"], base["vid"], cfg["cj_jours_max"], quantite=2)
    except ErreurCJ:
        port_2 = None
    note, nb_avis = lire_avis(client, f["id"])
    if not f["titre"]:                                   # produit demandé par son numéro : la fiche dit le reste
        f["titre"] = " ".join(str(detail.get("productNameEn") or f["id"]).split())
        f["categorie"] = str(detail.get("categoryName") or "")
        f["boutiques"] = int(nombre(detail.get("listedNum")))
    photos = en_liste(detail.get("productImageSet") or detail.get("productImage"))
    photos = [str(u) for u in photos if str(u).startswith("http")] or [f["image"]]
    stocks = [v["stock"] for v in meilleur["variantes"] if v["stock"] is not None]
    return {
        "product_id": f["id"], "product_title": f["titre"], "second_level_category_name": f["categorie"],
        "target_sale_price": en_euros(base["prix_usd"], cfg, taux),
        "shipping_fee": en_euros(port["prix_usd"], cfg, taux),
        "_livraison_2": en_euros(port_2["prix_usd"], cfg, taux) if port_2 else None,
        "evaluate_rate": note, "product_main_image_url": f["image"] or photos[0],
        "product_small_image_urls": photos, "product_detail_url": lien_produit(f["id"], f["titre"]),
        "_source": "CJdropshipping", "_frais_import": 0.0, "_recherche": ", ".join(f["recherches"]),
        "_boutiques": f["boutiques"], "_tendance": f["tendance"], "_nb_avis": nb_avis,
        "_pays_stock": meilleur["pays"], "_stock": sum(stocks) if stocks else None,
        "_delai": port["delai"], "_transporteur": port["nom"],
        "_variantes": [dict(v, prix_eur=en_euros(v["prix_usd"], cfg, taux)) for v in meilleur["variantes"][:20]],
        "_description": texte_simple(detail.get("description") or detail.get("descriptionEn")),
    }


# --------------------------------------------------------------------------
# Taux de change et historique
# --------------------------------------------------------------------------

def taux_dollar(secours):
    """Combien d'euros vaut 1 dollar : taux du jour de la BCE, sinon celui de config.json."""
    try:
        with urllib.request.urlopen(os.environ.get("TAUX_BCE_URL") or TAUX_BCE, timeout=20) as rep:
            m = re.search(r"currency=['\"]USD['\"]\s+rate=['\"]([\d.]+)['\"]", rep.read().decode())
        taux = 1 / float(m.group(1))
        return taux if 0.5 < taux < 1.5 else secours
    except (OSError, AttributeError, ValueError, ZeroDivisionError):
        return secours


def lire_historique(chemin):
    try:
        with open(chemin, encoding="utf-8") as f:
            lu = json.load(f)
        return lu if isinstance(lu, dict) else {}
    except (OSError, ValueError):
        return {}


def noter_historique(histo, trouves, jour, garder=15):
    """Ajoute le nombre de boutiques du jour ; oublie les mesures de plus de 15 jours."""
    for f in trouves.values():
        if f["boutiques"]:
            histo.setdefault(f["id"], {})[jour] = f["boutiques"]
    limite = date.fromisoformat(jour).toordinal() - garder
    for numero in list(histo):
        histo[numero] = {j: n for j, n in histo[numero].items() if date.fromisoformat(j).toordinal() >= limite}
        if not histo[numero]:
            del histo[numero]
    return histo


def progression(histo, numero, jour):
    """Boutiques gagnées en une semaine ; None tant qu'on n'a pas au moins 3 jours de recul."""
    mesures = {date.fromisoformat(j).toordinal(): n for j, n in histo.get(numero, {}).items()}
    aujourdhui = date.fromisoformat(jour).toordinal()
    if aujourdhui not in mesures:
        return None
    avant = [j for j in mesures if 3 <= aujourdhui - j <= 10]
    if not avant:
        return None
    ref = min(avant, key=lambda j: abs(aujourdhui - j - 7))
    return round((mesures[aujourdhui] - mesures[ref]) * 7 / (aujourdhui - ref))


# --------------------------------------------------------------------------
# Tout enchaîner
# --------------------------------------------------------------------------

def chercher_en_europe(client, cfg, trouves, taux):
    """Remplit « trouves ». Les recherches par mot ne servent que si une seule page ne montre pas tout."""
    bilan = {}
    for pays in pays_europe(client, cfg):
        n, total = chercher(client, cfg, trouves, pays, taux)
        chercher(client, cfg, trouves, pays, taux, tendance=True)
        if total > n:
            for mots in cfg["cj_recherches"]:
                chercher(client, cfg, trouves, pays, taux, mots=mots)
        bilan[pays] = {"entrepot": total}
    for pays in [c for c in UE if not cfg.get("cj_pays") or c in cfg["cj_pays"]]:
        n, total = chercher_fournisseurs(client, cfg, trouves, pays, taux)
        if total > n:
            for mots in cfg["cj_recherches"]:
                chercher_fournisseurs(client, cfg, trouves, pays, taux, mots=mots)
        if total:
            bilan.setdefault(pays, {})["fournisseurs"] = total
    for pays, b in bilan.items():
        print(f"  {UE[pays]} : {b.get('entrepot', 0)} produits en entrepôt, {b.get('fournisseurs', 0)} chez des fournisseurs")
    return bilan


def lire_demandes(texte):
    """« 1983480170059292673:RO, https://…-p-1980.html:DE » -> [("1983480170059292673", "RO"), ("1980", "DE")]"""
    demandes = []
    for mot in re.split(r"[\s,;]+", texte.strip()):
        m = re.fullmatch(r"(?:https?://\S+-p-)?([\w-]+?)(?:\.html)?:([A-Za-z]{2})", mot)
        if not m or m.group(2).upper() not in UE:
            raise ErreurCJ(f"demande illisible : « {mot[:80]} ». Écris numéro:PAYS, par exemple 1983480170059292673:RO")
        demandes.append((m.group(1), m.group(2).upper()))
    return demandes


def verifier(cle, cfg, demandes, client=None):
    """Contrôle complet de produits choisis, sans refaire toute la recherche (environ 40 points chacun)."""
    client = client or ClientCJ(cle)
    client.connecter()
    taux = taux_dollar(cfg["usd_eur"])
    bruts, refus = [], []
    for numero, pays in demandes:
        f = {"id": numero, "titre": "", "categorie": "", "boutiques": 0, "tendance": False, "image": "",
             "pays": [pays], "recherches": ["vérification"], "fournisseur": ""}
        try:
            b = completer(client, f, cfg, taux)
            raison = {"stock": f"pas assez de stock ({UE[pays]})",
                      "port": "aucun transporteur jusqu'en France"}[f["refus"]]
        except AccesEnPause:
            raise
        except ErreurCJ as e:
            b, raison = None, str(e)
        if b:
            bruts.append(b)
        else:
            refus.append({"id": numero, "pays": pays, "raison": raison})
    return bruts, {"refus": refus, "appels": client.appels, "points": client.points, "usd_eur": round(taux, 4)}


def interet(f):
    """Ce qui marche le mieux d'abord ; une tendance ou une forte progression passe devant."""
    return (math.log10(max(f["boutiques"], 1)) + (0.3 if f["tendance"] else 0)
            + min(max(f.get("progression") or 0, 0) / 50, 0.6))


def recolter(cle, cfg, garder, chemin_historique, jour, client=None, melanger=None, trop_cher=None):
    """Produits CJ au format du robot. « garder(numero, titre) » écarte marques et déjà vus ;
    « melanger(fiches) » fait alterner les rayons, pour ne pas vérifier 40 lampes ;
    « trop_cher(titre, achat, port) » évite de vérifier un objet qui ne se vendrait pas à ce prix.
    Le bilan contient le « radar » : les objets que le plus de boutiques vendent dans le monde."""
    client = client or ClientCJ(cle)
    client.connecter()
    taux = taux_dollar(cfg["usd_eur"])
    trouves, monde, par_pays, quota = {}, {}, {}, False
    try:
        par_pays = chercher_en_europe(client, cfg, trouves, taux)
        for mots in cfg["cj_recherches"] if cfg.get("cj_radar", True) else []:
            chercher(client, cfg, monde, "", taux, mots=mots, taille=50)
    except QuotaCJ as e:
        quota = True
        print(f"  CJ demande une pause ({e}) : je continue avec ce qui est trouvé")

    histo = noter_historique(lire_historique(chemin_historique), {**monde, **trouves}, jour)
    os.makedirs(os.path.dirname(os.path.abspath(chemin_historique)), exist_ok=True)
    with open(chemin_historique, "w", encoding="utf-8") as f:
        json.dump(histo, f, separators=(",", ":"))

    listes = []
    for source in (trouves, monde):
        fiches = [f for f in source.values()
                  if dans_la_niche(f["titre"], str(f["categorie"])) and garder(f["id"], f["titre"])]
        for f in fiches:
            f["progression"] = progression(histo, f["id"], jour)
        listes.append(sorted(fiches, key=interet, reverse=True))
    candidats, radar = listes
    if melanger:
        candidats, radar = melanger(candidats), melanger(radar)
    print(f"  {len(trouves)} produits différents, {len(candidats)} dans la niche cadeaux et déco")

    bruts, verifies, refuses, sans_livraison, ports, trop_chers = [], 0, 0, {}, {}, 0
    for f in candidats:
        if verifies >= cfg["cj_details"]:
            break
        # Deux objets sans transporteur vers la France : le fournisseur ne livre que chez lui
        if f["fournisseur"] and sans_livraison.get(f["fournisseur"], 0) >= 2:
            continue
        # Le port d'un fournisseur change peu d'un objet à l'autre : un seul suffit pour estimer les suivants
        if trop_cher and f["fournisseur"] in ports and trop_cher(
                f["titre"], en_euros(f["prix_usd"], cfg, taux), ports[f["fournisseur"]]):
            trop_chers += 1
            continue
        verifies += 1
        try:
            b = completer(client, f, cfg, taux)
        except QuotaCJ as e:
            quota = True
            print(f"  CJ demande une pause ({e}) : {len(bruts)} fiches complètes")
            break
        except ErreurCJ as e:
            print(f"  {f['titre'][:40]} : illisible ({e})")
            b = None
        if b:
            b["_progression"] = f["progression"]
            bruts.append(b)
            if f["fournisseur"]:
                ports[f["fournisseur"]] = min(b["shipping_fee"], ports.get(f["fournisseur"], b["shipping_fee"]))
        else:
            refuses += 1
            if f.get("refus") == "port":
                sans_livraison[f["fournisseur"]] = sans_livraison.get(f["fournisseur"], 0) + 1
    print(f"  {len(bruts)} produits livrables en France depuis l'Europe, {refuses} écartés"
          + (f", {trop_chers} trop chers à cause du port (pas vérifiés)" if trop_chers else ""))
    bilan = {"appels": client.appels, "points": client.points, "resultats_par_pays": par_pays,
             "produits_differents": len(trouves), "dans_la_niche": len(candidats), "verifies": verifies,
             "livrables": len(bruts), "trop_chers": trop_chers, "quota_atteint": quota, "usd_eur": round(taux, 4),
             "radar": [{"id": f["id"], "titre": f["titre"], "boutiques": f["boutiques"],
                        "progression": f["progression"], "prix_usd": f["prix_usd"], "image": f["image"],
                        "recherche": f["recherches"][0], "lien": lien_produit(f["id"], f["titre"])}
                       for f in radar[:40]]}
    return bruts, bilan
