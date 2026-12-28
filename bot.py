#!/usr/bin/env python3
"""
Bot de recherche de produits gagnants (dropshipping).

1. Récupère les produits les plus vendus par les accès officiels dont on a la clé :
   - CJdropshipping (cj.py) : les produits que le plus de boutiques vendent, en stock en Europe ;
   - AliExpress Affiliate (aliexpress.affiliate.hotproduct.query) : les ventes des 30 derniers jours.
2. Calcule un prix de revente rentable (coût + livraison + frais + URSSAF + pub + marge).
3. Donne un score à chaque produit et sort un classement :
   - resultats.csv           (tableau complet)
   - rapport.html            (rapport visuel avec images)
   - shopify_import.csv      (fichier prêt à importer dans Shopify)
   - produits.json           (top 30 avec toutes les photos, pour créer les fiches)

Usage :
    python3 bot.py --demo                       # test sans clé API
    python3 bot.py                              # toutes les sources dont on a la clé
    python3 bot.py --mots-cles "gadget cuisine" --pages 3
    python3 bot.py --categories 15,44 --pays FR --devise EUR
    python3 bot.py --fichier export.xls         # sans clé : fichier exporté depuis Portals
"""

import argparse
import csv
import hashlib
import hmac
import html
import json
import math
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from dataclasses import dataclass, asdict, field

import cj

API_URL = "https://api-sg.aliexpress.com/sync"
DOSSIER = os.path.dirname(os.path.abspath(__file__))


# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------

def charger_config(chemin):
    config = {
        "app_key": os.environ.get("ALI_APP_KEY", ""),
        "app_secret": os.environ.get("ALI_APP_SECRET", ""),
        "tracking_id": os.environ.get("ALI_TRACKING_ID", ""),
        "cj_api_key": os.environ.get("CJ_API_KEY", ""),
        # Paramètres de prix (modifiables dans config.json)
        "livraison_par_defaut": 2.50,   # coût livraison estimé si inconnu
        # Ajoutés par AliExpress au paiement si le colis part de Chine :
        # douane 3 € + traitement 2 € + TVA. 0 pour un produit déjà en Europe (--stock-europe).
        "frais_import": 6.00,
        "frais_paiement_pct": 0.03,     # Stripe/PayPal/Shopify Payments ~3 %
        "frais_fixe_commande": 0.30,    # frais fixe par transaction
        "cotisations_pct": 0.124,       # URSSAF : 12,4 % du prix de vente (micro-entreprise)
        "cout_pub_par_vente": 6.00,     # coût d'acquisition (Facebook/TikTok Ads)
        "marge_nette_cible_pct": 0.13,  # 13 % de bénéfice net après tout, pub comprise
        "multiplicateur_min": 2.5,      # prix de vente >= 2,5 x coût produit
        "prix_achat_min": 2.0,          # ignore les produits trop bon marché
        "prix_achat_max": 40.0,         # ignore les produits trop chers
        "note_min_pct": 90.0,           # avis positifs minimum
        "ventes_min": 100,              # ventes minimum (30 derniers jours)
        # Recherche « meilleures ventes toutes catégories » quand aucun mot-clé n'est donné.
        # Mettre false pour ne chercher que dans la niche (recherches_supplementaires).
        "recherche_generale": True,
        # Recherches lancées en plus de la recherche principale (mots-clés en anglais)
        "recherches_supplementaires": ["building blocks"],
        # CJdropshipping : produits en stock dans l'Union européenne
        "cj_recherches": ["gift", "home decor", "music box", "vase", "puzzle"],
        "cj_pays": [],                  # vide = tous les pays de l'UE où CJ a un entrepôt
        "cj_details": 40,               # produits vérifiés en détail (stock, port, avis)
        "cj_radar": True,               # suit aussi ce que les boutiques du monde entier vendent le plus
        "maxi_par_rayon": 2,            # variété : pas plus de 2 lampes, 2 vases… dans le top 10
        "prix_maxi_par_rayon": {},      # ex : {"Bijoux": 35} écarte un bijou qu'il faudrait vendre 45 €
        "cj_stock_min": 20,             # pièces en stock dans le pays de départ
        "cj_jours_max": 12,             # livraison en France, en jours
        "cj_tva_pct": 0.20,             # prix CJ hors taxes : TVA ajoutée par prudence
        "cj_change_pct": 0.02,          # frais de change de la carte bancaire
        "usd_eur": 0.95,                # secours si le taux du jour de la BCE est indisponible
        # Prix barré dans l'export Shopify : interdit s'il n'a jamais été pratiqué
        # (en France, il doit être le prix le plus bas des 30 jours avant la promo)
        "prix_barre_shopify": False,
    }
    # config.local.json (ignoré par git) passe en dernier : mets-y tes clés secrètes
    for fichier in (chemin, os.path.join(DOSSIER, "config.local.json")):
        if os.path.exists(fichier):
            with open(fichier, encoding="utf-8") as f:
                config.update({k: v for k, v in json.load(f).items() if v not in ("", None)})
    return config


# --------------------------------------------------------------------------
# API AliExpress (Open Platform / Affiliate)
# --------------------------------------------------------------------------

class ErreurSource(Exception):
    """Une source ne répond pas : les autres continuent."""


def signer(params, secret):
    """Signature HMAC-SHA256 des paramètres triés (format AliExpress Open Platform)."""
    chaine = "".join(f"{k}{params[k]}" for k in sorted(params))
    return hmac.new(secret.encode(), chaine.encode(), hashlib.sha256).hexdigest().upper()


def appel_api(methode, params_metier, config):
    params = {
        "app_key": config["app_key"],
        "method": methode,
        "sign_method": "sha256",
        "timestamp": str(int(time.time() * 1000)),
        **{k: str(v) for k, v in params_metier.items() if v not in ("", None)},
    }
    params["sign"] = signer(params, config["app_secret"])
    donnees = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(
        API_URL, data=donnees,
        headers={"Content-Type": "application/x-www-form-urlencoded;charset=utf-8"},
    )
    with urllib.request.urlopen(req, timeout=30) as rep:
        return json.loads(rep.read().decode())


def produits_tendance(config, mots_cles="", categories="", pays="FR", devise="EUR",
                      langue="FR", pages=1, par_page=50):
    """Produits les plus vendus, triés par volume de ventes récent."""
    resultats = []
    for page in range(1, pages + 1):
        rep = appel_api("aliexpress.affiliate.hotproduct.query", {
            "keywords": mots_cles,
            "category_ids": categories,
            "sort": "LAST_VOLUME_DESC",
            "page_no": page,
            "page_size": par_page,
            "target_currency": devise,
            "target_language": langue,
            "ship_to_country": pays,
            "tracking_id": config.get("tracking_id", ""),
        }, config)

        if "error_response" in rep:
            err = rep["error_response"]
            raise ErreurSource(f"{err.get('code')} — {err.get('msg')}")

        corps = rep.get("aliexpress_affiliate_hotproduct_query_response", {})
        resultat = corps.get("resp_result", {}).get("result", {}) or {}
        produits = (resultat.get("products") or {}).get("product", [])
        if not produits:
            break
        resultats.extend(produits)
        print(f"  page {page} : {len(produits)} produits")
        time.sleep(1)  # reste poli avec l'API
    return resultats


# --------------------------------------------------------------------------
# Fichiers exportés depuis AliExpress Portals (sans clé API)
# Centre publicitaire -> Tout sélectionner -> Exporter la sélection
# --------------------------------------------------------------------------

def lignes_tableau(chemin):
    """Lignes d'un tableau .xls, .xlsx ou .csv, en dictionnaires {colonne: valeur}."""
    ext = os.path.splitext(chemin)[1].lower()
    try:
        if ext == ".xls":
            import xlrd
            feuille = xlrd.open_workbook(chemin).sheet_by_index(0)
            lignes = [feuille.row_values(i) for i in range(feuille.nrows)]
        elif ext == ".xlsx":
            import openpyxl
            feuille = openpyxl.load_workbook(chemin, read_only=True).worksheets[0]
            lignes = [list(ligne) for ligne in feuille.iter_rows(values_only=True)]
        elif ext == ".csv":
            with open(chemin, newline="", encoding="utf-8-sig") as f:
                entete = f.readline()
                f.seek(0)
                lignes = list(csv.reader(f, delimiter=max(",;\t", key=entete.count)))
        else:
            sys.exit(f"Format non pris en charge : {chemin} (attendu : .xls, .xlsx ou .csv)")
    except ImportError as e:
        sys.exit(f"Il manque un outil pour lire ce fichier : pip install {e.name}")
    if not lignes:
        return []
    titres = [str(t or "").strip() for t in lignes[0]]
    return [dict(zip(titres, ligne)) for ligne in lignes[1:]]


def montant(texte):
    """« EUR 1,234.50 » -> 1234.5"""
    m = re.search(r"\d[\d.,]*", str(texte or ""))
    if not m:
        return 0.0
    n = m.group().rstrip(".,")
    return nombre(n.replace(",", "") if "," in n and "." in n else n)


def lire_exports_portals(chemins):
    """Met les exports de Portals au format de l'API, sans doublon entre les fichiers."""
    bruts, vus = [], set()
    for chemin in chemins:
        lignes = lignes_tableau(chemin)
        if not lignes or not {"ProductId", "Product Desc", "Sales180Day"} <= set(lignes[0]):
            sys.exit(f"{chemin} n'est pas un export de produits AliExpress Portals.")
        for l in lignes:
            numero = l["ProductId"]
            numero = str(int(numero)) if isinstance(numero, (int, float)) else str(numero or "").strip()
            if not numero or numero in vus:
                continue
            vus.add(numero)
            bruts.append({
                "product_id": numero,
                "product_title": str(l["Product Desc"] or ""),
                "target_sale_price": montant(l.get("Discount Price")) or montant(l.get("Origin Price")),
                # Portals donne les ventes sur 180 jours, le bot raisonne sur 30 jours
                "lastest_volume": round(nombre(l["Sales180Day"]) / 6),
                "evaluate_rate": l.get("Positive Feedback"),
                "product_main_image_url": l.get("Image Url") or "",
                "product_video_url": l.get("Video Url") or "",
                "product_detail_url": f"https://fr.aliexpress.com/item/{numero}.html",
                "_recherche": "export Portals",
            })
    return bruts


# --------------------------------------------------------------------------
# Analyse : prix de revente + score
# --------------------------------------------------------------------------

@dataclass
class Produit:
    id: str
    titre: str
    categorie: str
    prix_achat: float
    livraison: float
    ventes_30j: int
    note_pct: float
    image: str
    lien_fournisseur: str
    images: list = field(default_factory=list)   # toutes les photos du vendeur
    video: str = ""
    lien_produit: str = ""                       # page produit AliExpress (sans affiliation)
    boutique: str = ""
    recherche: str = ""                          # mots-clés qui ont trouvé le produit
    rayon: str = ""                              # famille d'objets, pour varier le classement
    frais_import: float = 0.0
    prix_vente: float = 0.0
    prix_barre: float = 0.0
    benefice_net: float = 0.0
    marge_pct: float = 0.0
    multiplicateur: float = 0.0
    benefice_sans_pub: float = 0.0               # ventes venues de vidéos gratuites
    score: float = 0.0
    source: str = "AliExpress"
    boutiques: int = 0                           # CJ : combien de boutiques le vendent
    progression: int = None                      # CJ : boutiques gagnées en une semaine
    tendance: bool = False
    nb_avis: int = 0
    pays_stock: str = ""
    stock: int = None
    delai: str = ""
    transporteur: str = ""
    livraison_2: float = None                    # port pour 2 exemplaires dans le même colis
    variantes: list = field(default_factory=list)
    description: str = ""
    alertes: list = field(default_factory=list)

    @property
    def cout(self):
        """Ce que le produit coûte vraiment, livré chez le client."""
        return self.prix_achat + self.livraison + self.frais_import

    @property
    def demande(self):
        """Ce qu'on sait des ventes, en une phrase."""
        if self.source != "CJdropshipping":
            return f"{self.ventes_30j:,} ventes/30 j".replace(",", " ")
        texte = f"{self.boutiques:,} boutiques le vendent".replace(",", " ")
        if self.progression:
            texte += f" ({self.progression:+d} en 7 jours)"
        return texte + (", tendance CJ" if self.tendance else "")


def nombre(val, defaut=0.0):
    try:
        return float(str(val).replace("%", "").replace(",", ".").strip())
    except (TypeError, ValueError):
        return defaut


def arrondi_psychologique(prix):
    """19.37 -> 19.99 ; 23.10 -> 24.99 ; arrondi au X,99 supérieur (ou X9,99 si > 50)."""
    if prix >= 50:
        return math.ceil((prix + 0.01) / 10) * 10 - 0.01
    return math.ceil(prix + 0.01) - 0.01


def calculer_prix(p: Produit, cfg):
    cout = p.cout
    # Prix minimum pour couvrir : coût + pub + frais + URSSAF, et garder la marge cible
    denom = 1 - cfg["frais_paiement_pct"] - cfg["cotisations_pct"] - cfg["marge_nette_cible_pct"]
    prix = (cout + cfg["cout_pub_par_vente"] + cfg["frais_fixe_commande"]) / denom
    prix = max(prix, p.prix_achat * cfg["multiplicateur_min"])
    p.prix_vente = round(arrondi_psychologique(prix), 2)
    p.prix_barre = round(arrondi_psychologique(p.prix_vente * 1.6), 2)  # "ancien prix"
    frais = p.prix_vente * (cfg["frais_paiement_pct"] + cfg["cotisations_pct"]) + cfg["frais_fixe_commande"]
    p.benefice_sans_pub = round(p.prix_vente - cout - frais, 2)
    p.benefice_net = round(p.prix_vente - cout - frais - cfg["cout_pub_par_vente"], 2)
    p.marge_pct = round(100 * p.benefice_net / p.prix_vente, 1)
    p.multiplicateur = round(p.prix_vente / cout, 2) if cout else 0


def trop_cher_pour_son_rayon(cfg):
    """Vrai si l'objet devrait être vendu au-dessus du prix que ce rayon accepte (« prix_maxi_par_rayon »)."""
    def juger(titre, achat, port):
        plafond = cfg["prix_maxi_par_rayon"].get(rayon(titre))
        if not plafond:
            return False
        p = Produit("", titre, "", achat, port, 0, 0, "", "")
        calculer_prix(p, cfg)
        return p.prix_vente > plafond
    return juger


def calculer_score(p: Produit):
    """Score sur 100 : demande (ventes), confiance (avis), rentabilité, prix "impulsif"."""
    if p.source == "CJdropshipping":
        demande = (min(math.log10(max(p.boutiques, 1)) / 3, 1) * 30          # 1 000 boutiques = max
                   + (5 if p.tendance else 0) + min(max(p.progression or 0, 0) / 20, 1) * 5)
    else:
        demande = min(math.log10(max(p.ventes_30j, 1)) / 4, 1) * 40          # 10 000 ventes = max
    # 85 % -> 0, 100 % -> max ; sans avis chez CJ, on ne donne que la moitié des points
    confiance = 10 if p.source == "CJdropshipping" and not p.note_pct else (
        max(min((p.note_pct - 85) / 15, 1), 0) * 20)
    rentab = max(min(p.benefice_net / 15, 1), 0) * 25                # 15 € net = max
    # Les achats impulsifs marchent mieux entre 15 et 45 €
    impulsif = 15 if 15 <= p.prix_vente <= 45 else (8 if p.prix_vente < 60 else 2)
    p.score = round(demande + confiance + rentab + impulsif, 1)


# Rayons de la boutique, du plus précis au plus large : le premier qui correspond gagne.
RAYONS = [(nom, re.compile(rf"\b({motif})\b")) for nom, motif in (
    ("À monter et à jouer", r"puzzles?|building[\s-]?blocks?|bricks?|briques?|music(al)?[\s-]?box(es)?|boites? a musique"
                            r"|book[\s-]?nooks?|maquettes?|miniatures?|newton|board[\s-]?games?|jeux?|plush(es|ies)?|peluches?"),
    ("Bijoux", r"jewel(le)?ry|necklaces?|bracelets?|rings?|earrings?|brooch(es)?|trinkets?|key[\s-]?(chains?|rings?)|bijoux|colliers?|porte[\s-]cles?"),
    ("Fleurs", r"flowers?|floral|roses?|tulips?|bouquets?|fleurs?|terrariums?|planters?|vases?"),
    ("Lumière", r"lamps?|lights?|lanterns?|projectors?|lampes?|veilleuses?|projecteurs?|guirlandes?"),
    ("Cuisine et café", r"mugs?|cups?|coasters?|tea[\s-]?(sets?|pots?)|teapots?|(wine|whiske?y|beer)|decanters?|tasses?|verres?"),
    ("Cocooning", r"candles?|candlesticks?|incense|diffusers?|humidifiers?|blankets?|throws?|cushions?|pillows?"
                  r"|bougies?|bougeoirs?|encens|plaids?|coussins?"),
    ("Souvenirs", r"photos?|pictures?|frames?|albums?|scrapbooks?|personali[sz]ed|customi[sz]ed|engraved|keepsakes?|cadres?"),
)]


def rayon(titre):
    texte = sans_accents(titre)
    return next((nom for nom, motif in RAYONS if motif.search(texte)), "Déco")


def varier(elements, rayon_de, maxi=2):
    """Même classement, mais les rayons alternent : d'abord les `maxi` meilleurs de chaque rayon,
    puis les `maxi` suivants… Sans cela, dix lampes peuvent remplir tout le top 10."""
    vus, places = {}, []
    for e in elements:
        nom = rayon_de(e)
        places.append((vus.get(nom, 0) // maxi, e))
        vus[nom] = vus.get(nom, 0) + 1
    return [e for _, e in sorted(places, key=lambda x: x[0])]


# Un produit avec une de ces alertes finit en bas du classement, hors du top et de l'export Shopify.
MOTS_A_ECARTER = ("contrefaçon", "à éviter", "pas rentable", "trop cher")


def lire_decisions(chemin, jour):
    """Produits déjà examinés (gardés ou refusés) : ne pas les proposer à nouveau."""
    try:
        with open(chemin, encoding="utf-8") as f:
            decisions = json.load(f)
    except (OSError, ValueError):
        return set()
    # « jusqu_au » : refus provisoire (rupture, prix trop haut), à revoir après cette date
    return {numero for numero, d in decisions.items()
            if isinstance(d, dict) and d.get("jusqu_au", "9999-12-31") >= jour}


def titre_autorise(titre):
    """Ni marque, ni licence, ni produit de santé ou cosmétique."""
    return not (marque_detectee(titre) or _MOTIF_LICENCES.search(sans_accents(titre))
                or any("à éviter" in r for r in risques_reglementaires(titre)))


def a_ecarter(p: Produit):
    return any(mot in alerte for alerte in p.alertes for mot in MOTS_A_ECARTER)


def analyser(bruts, cfg):
    produits = []
    for b in bruts:
        p = Produit(
            id=str(b.get("product_id", "")),
            titre=b.get("product_title", "").strip(),
            categorie=b.get("second_level_category_name") or b.get("first_level_category_name", ""),
            prix_achat=nombre(b.get("target_sale_price") or b.get("sale_price")),
            livraison=nombre(b.get("shipping_fee"), cfg["livraison_par_defaut"]),
            ventes_30j=int(nombre(b.get("lastest_volume"))),
            note_pct=nombre(b.get("evaluate_rate"), 0),
            image=b.get("product_main_image_url", ""),
            lien_fournisseur=b.get("promotion_link") or b.get("product_detail_url", ""),
            images=liste_images(b),
            video=b.get("product_video_url", "") or "",
            lien_produit=b.get("product_detail_url", "") or "",
            boutique=b.get("shop_url", "") or "",
            recherche=b.get("_recherche", ""),
            rayon=rayon(b.get("product_title", "")),
            frais_import=nombre(b.get("_frais_import"), cfg["frais_import"]),
            source=b.get("_source", "AliExpress"),
            boutiques=b.get("_boutiques", 0),
            progression=b.get("_progression"),
            tendance=b.get("_tendance", False),
            nb_avis=b.get("_nb_avis", 0),
            pays_stock=b.get("_pays_stock", ""),
            stock=b.get("_stock"),
            delai=b.get("_delai", ""),
            transporteur=b.get("_transporteur", ""),
            livraison_2=b.get("_livraison_2"),
            variantes=b.get("_variantes", []),
            description=b.get("_description", ""),
        )
        cj_ = p.source == "CJdropshipping"
        if not (cfg["prix_achat_min"] <= p.prix_achat <= cfg["prix_achat_max"]):
            continue
        if not cj_ and p.ventes_30j < cfg["ventes_min"]:
            continue
        calculer_prix(p, cfg)
        if p.note_pct and p.note_pct < cfg["note_min_pct"]:
            p.alertes.append("avis moyens")
        if p.benefice_net <= 0:
            p.alertes.append("pas rentable")
        if cj_ and p.stock is None:
            p.alertes.append("stock en Europe à vérifier")
        plafond = cfg["prix_maxi_par_rayon"].get(p.rayon)
        if plafond and p.prix_vente > plafond:
            p.alertes.append(f"trop cher : ce rayon se vend {plafond:g} € au plus")
        marque = marque_detectee(p.titre)
        if marque:
            p.alertes.append(f"marque déposée ({marque}) : risque contrefaçon")
        elif _MOTIF_LICENCES.search(sans_accents(p.titre)):
            p.alertes.append("licence probable (animé, film ou jeu) : risque contrefaçon")
        p.alertes.extend(risques_reglementaires(p.titre))
        calculer_score(p)
        # Électrique, jouet : vendable, mais avec des formalités en plus
        p.score = round(p.score - 10 * sum("obligatoires" in a for a in p.alertes), 1)
        produits.append(p)
    produits.sort(key=lambda x: (a_ecarter(x), -x.score))
    return produits


# Marques déposées : un produit qui les cite est très probablement une copie.
MARQUES = [
    # High-tech
    "apple", "iphone", "airpods", "ipad", "samsung", "sony", "playstation", "xbox",
    "nintendo", "joy con", "dyson", "bose", "jbl", "beats", "gopro",
    # Mode et luxe
    "nike", "adidas", "jordan", "yeezy", "puma", "new balance", "lacoste",
    "ralph lauren", "the north face", "moncler", "gucci", "louis vuitton", "chanel",
    "dior", "hermes", "prada", "balenciaga", "rolex", "cartier", "stanley", "pandora",
    "swarovski", "tiffany", "van cleef", "bulgari", "bvlgari", "versace", "burberry",
    "vivienne westwood", "chrome hearts", "ray ban", "crocs", "ugg",
    # Jouets, licences et personnages
    "lego", "lepin", "duplo", "ninjago", "playmobil", "barbie", "hot wheels", "disney",
    "star wars", "minecraft", "hello kitty", "labubu", "pop mart", "sanrio", "kuromi",
    "cinnamoroll", "super mario", "zelda", "takara tomy", "beyblade", "bandai", "gundam",
    "kayou", "my little pony", "gabby dollhouse", "paw patrol", "peppa pig", "bluey",
    "squishmallow", "jellycat", "sylvanian", "funko", "nerf", "tamagotchi", "bubu dudu",
    "snoopy", "minions", "roblox", "fortnite", "skibidi", "edgerunners", "genshin",
    "lightning mcqueen", "chick hicks", "miss fritter",
    # Films et séries (« marval », « harried potter » : fautes faites exprès par des vendeurs)
    "marvel", "marval", "spider man", "deadpool", "iron man", "avengers", "batman", "superman",
    "killer croc", "harry potter", "harried potter", "hogwarts", "gryffindor", "slytherin",
    "hermione", "malfoy", "lord of the rings", "olog hai", "hunger games", "vampire diaries",
    "breaking bad", "stranger things", "squid game", "game of thrones",
    # Mangas et animés
    "pokemon", "pikachu", "charizard", "eevee", "mewtwo", "naruto", "naruta", "akatsuki",
    "kakashi", "dragon ball", "saiyan", "luffy", "jujutsu kaisen", "demon slayer", "kimetsu",
    "sailor moon", "ghibli", "totoro", "hatsune miku", "evangelion",
    # Voitures (les maquettes et sets "voiture de sport" copient souvent ces marques)
    "bugatti", "ferrari", "lamborghini", "porsche", "mercedes", "bmw", "audi",
    "tesla", "mclaren", "bentley", "rolls royce",
]


def sans_accents(texte):
    return "".join(c for c in unicodedata.normalize("NFD", texte)
                   if unicodedata.category(c) != "Mn").lower()


_MOTIF_MARQUES = re.compile(
    r"\b(" + "|".join(re.escape(m).replace(r"\ ", r"[\s-]?") for m in MARQUES) + r")s?\b")


# Ces mots annoncent presque toujours un personnage sous licence, même sans nom de marque.
_MOTIF_LICENCES = re.compile(r"\b(animes?|mangas?|cosplay|movies?)\b")


def marque_detectee(titre):
    """Renvoie la marque trouvée dans le titre (mot entier, sans accents), sinon ''."""
    trouve = _MOTIF_MARQUES.search(sans_accents(titre))
    return trouve.group(1) if trouve else ""


# Catégories réglementées en France / UE : le produit reste dans la liste, mais il est signalé.
RISQUES = [
    (r"usb|led|rechargeables?|batter(y|ies|ie)|piles?|electriques?|electric|lampes?|lamps?|veilleuses?"
     r"|chargeurs?|bluetooth|enceintes?|speakers?|projecteurs?|projectors?|humidifi\w*"
     r"|massage\w*|connecte\w*|smart|montres?|watch(es)?|fontaines?|blenders?|mixeurs?|ecouteurs?"
     r"|earbuds?|headphones?|casques?|ventilateurs?|(electric|cooling|desk|mini|portable|handheld|neck) fans?"
     r"|night[\s-]?lights?|(string|fairy|strip) lights?",
     "électrique : marquage CE + inscription DEEE (éco-organisme) obligatoires"),
    (r"kids?|child|children|baby|bebes?|toddlers?|enfants?|toys?|jouets?",
     "jouet ou enfant : marquage CE jouet et avertissements obligatoires"),
    # « cream » seul est surtout une couleur (boîte cadeau, table de nuit)
    (r"(face|facial|hand|body|eye|skin|hair|foot|day|night|sun|bb|whitening|moisturi[sz]ing|repair|anti[\s-]?aging)[\s-]creams?"
     r"|cremes?[\s-](visage|mains?|corps|hydratantes?)|serums?|makeup|maquillage|lipsticks?|cosmetiques?|cosmetics?|parfums?"
     r"|perfumes?|skincare",
     "cosmétique : réglementation stricte, à éviter"),
    # Ce qui se mange ou se boit, pas l'objet qui sert à le servir : un mug « for coffee and tea » est un cadeau
    (r"foods?(?![\s-]*(grade|safe|contact|presentation|storage|containers?|covers?|trays?|boards?))"
     r"|(herbal|green|black|white|fruit|organic|detox|loose|slimming|weight[\s-]loss)[\s-]teas?"
     r"|teas?[\s-](bags?|leaf|leaves|powders?)|matcha[\s-]powders?|tisanes?"
     r"|supplements?|capsules?|vitamins?|(?<!qualite )(?<!contact )alimentaires?|complements?|medical|medicale?s?|therap\w*"
     r"|posture|correcteurs?|orthopedi\w*|minceur|slimming",
     "alimentaire ou santé : à éviter"),
    (r"s?925|sterling",
     "argent 925 annoncé : souvent faux à petit prix, et déclaration au bureau de garantie : à éviter"),
]
_MOTIFS_RISQUES = [(re.compile(r"\b(" + m + r")\b"), texte) for m, texte in RISQUES]


def risques_reglementaires(titre):
    t = sans_accents(titre)
    return [texte for motif, texte in _MOTIFS_RISQUES if motif.search(t)]


def liste_images(b):
    """Photos du vendeur fournies par l'API (principale d'abord, sans doublon)."""
    autres = b.get("product_small_image_urls") or []
    if isinstance(autres, dict):
        autres = autres.get("string") or []
    if isinstance(autres, str):
        autres = [autres]
    vues, images = set(), []
    for url in [b.get("product_main_image_url", "")] + list(autres):
        if url and url not in vues:
            vues.add(url)
            images.append(url)
    return images


# --------------------------------------------------------------------------
# Exports
# --------------------------------------------------------------------------

def export_csv(produits, chemin):
    with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Rang", "Score", "Titre", "Catégorie", "Prix achat", "Livraison",
                    "Frais import", "Prix de vente", "Prix barré", "Bénéfice sans pub",
                    "Bénéfice net", "Marge %", "x coût", "Demande", "Avis %", "Source",
                    "Stock en", "Pièces", "Délai", "Alertes", "Lien fournisseur", "Image"])
        for i, p in enumerate(produits, 1):
            w.writerow([i, p.score, p.titre, p.categorie, p.prix_achat, p.livraison,
                        p.frais_import, p.prix_vente, p.prix_barre, p.benefice_sans_pub,
                        p.benefice_net, p.marge_pct, p.multiplicateur, p.demande, p.note_pct or "",
                        p.source, cj.UE.get(p.pays_stock, ""), p.stock if p.stock is not None else "",
                        p.delai, ", ".join(p.alertes), p.lien_fournisseur, p.image])


def export_shopify(produits, chemin, top=20, prix_barre=False):
    """CSV au format d'import produits Shopify (en brouillon, à relire avant publication)."""
    colonnes = ["Handle", "Title", "Body (HTML)", "Vendor", "Type", "Published",
                "Variant Price", "Variant Compare At Price", "Variant Cost",
                "Variant Inventory Policy", "Variant Fulfillment Service",
                "Variant Requires Shipping", "Image Src", "Status"]
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=colonnes)
        w.writeheader()
        for p in produits[:top]:
            ascii_ = unicodedata.normalize("NFKD", p.titre.lower()).encode("ascii", "ignore").decode()
            handle = "-".join("".join(c if c.isalnum() else " " for c in ascii_).split())[:60].strip("-")
            w.writerow({
                "Handle": f"{handle}-{p.id[-5:]}",
                "Title": p.titre[:120],
                "Body (HTML)": f"<p>{html.escape(p.titre)}</p>",
                "Vendor": "Trouvaille", "Type": p.categorie, "Published": "FALSE",
                "Variant Price": f"{p.prix_vente:.2f}",
                "Variant Compare At Price": f"{p.prix_barre:.2f}" if prix_barre else "",
                "Variant Cost": f"{p.cout:.2f}",
                "Variant Inventory Policy": "continue",
                "Variant Fulfillment Service": "manual",
                "Variant Requires Shipping": "TRUE",
                "Image Src": p.image, "Status": "draft",
            })


def export_json(produits, chemin, recherches, demo=False, top=30, bilan=None):
    """Données complètes du top (photos comprises) : sert à créer les fiches Shopify."""
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump({"date": time.strftime("%Y-%m-%d"), "demo": demo, "recherches": recherches,
                   "bilan": bilan or {}, "produits": [asdict(p) for p in produits[:top]]},
                  f, ensure_ascii=False, indent=1)


def lignes_radar(radar, maxi=8):
    """Ce que les boutiques vendent le plus dans le monde : des idées à trouver en Europe."""
    if not radar:
        return []
    lignes = ["\n## Radar : ce que les boutiques vendent le plus\n",
              "Objets repris par le plus de boutiques sur CJdropshipping, tous pays de départ. "
              "À ne pas importer tels quels : ils partent souvent de Chine (douane, TVA à l'importation). "
              "Ils disent quoi chercher chez un fournisseur européen.\n"]
    for r in radar[:maxi]:
        monte = f", {r['progression']:+d} en une semaine" if r.get("progression") else ""
        titre = r["titre"][:70].replace("[", "(").replace("]", ")")
        nombre_boutiques = f"{r['boutiques']:,}".replace(",", " ")
        lignes.append(f"- {r['rayon']} : [{titre}]({r['lien']}), {nombre_boutiques} boutiques{monte}")
    return lignes


def export_markdown(produits, chemin, devise, demo=False, top=10, radar=()):
    """Résumé du top produits en Markdown (utilisé pour la notification GitHub)."""
    s = "€" if devise == "EUR" else " " + devise
    lignes = []
    if demo:
        lignes.append("> ⚠️ **Mode démo** : produits d'exemple inventés. Ajoute une clé (CJ ou "
                      "AliExpress) dans les secrets GitHub pour avoir les vrais produits.\n")
    lignes.append(f"**{len(produits)} produits retenus.** Top {min(top, len(produits))} :\n")
    for i, p in enumerate(produits[:top], 1):
        titre = p.titre[:70].replace("[", "(").replace("]", ")")
        lignes.append(f"### {i}. [{titre}]({p.lien_fournisseur})")
        lignes.append(f"💶 Achat **{p.cout:.2f}{s}** → Vente **{p.prix_vente:.2f}{s}** "
                      f"→ Bénéfice **{p.benefice_sans_pub:+.2f}{s}** sans pub, "
                      f"{p.benefice_net:+.2f}{s} avec pub  ")
        avis = f" · ⭐ {p.note_pct:g} % d'avis positifs" if p.note_pct else ""
        lignes.append(f"🗂️ {p.rayon} · 📈 {p.demande}{avis} · Score **{p.score}**/100")
        if p.pays_stock:
            pieces = f" ({p.stock} pièces)" if p.stock is not None else ""
            par_deux = f", port de {p.livraison_2:.2f}{s} pour 2 au lieu de {2 * p.livraison:.2f}{s}" \
                if p.livraison_2 and p.livraison_2 < 2 * p.livraison - 1 else ""
            lignes.append(f"🚚 En stock : {cj.UE.get(p.pays_stock, p.pays_stock)}{pieces}, "
                          f"livré en {p.delai or '?'} jours{par_deux}")
        if p.alertes:
            lignes.append(f"⚠️ {', '.join(p.alertes)}")
        lignes.append("")
    if not produits:
        lignes[-1] = "**Aucun produit prêt aujourd'hui** : rien n'est à la fois en Europe, livrable et rentable.\n"
    lignes.extend(lignes_radar(radar))
    lignes.append("\nAchat = produit + livraison + frais d'import. Bénéfice = après frais de paiement et "
                  "URSSAF (12,4 %) ; « avec pub » compte 6 € de publicité par vente. Prix CJ convertis en "
                  "euros, TVA de 20 % ajoutée par prudence.")
    with open(chemin, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")


def export_html(produits, chemin, devise):
    s = "€" if devise == "EUR" else devise + " "
    lignes = []
    for i, p in enumerate(produits, 1):
        alertes = "".join(f'<span class="alerte">{html.escape(a)}</span>' for a in p.alertes)
        couleur = "#1a7f37" if p.score >= 70 else ("#9a6700" if p.score >= 50 else "#cf222e")
        lignes.append(f"""
        <tr>
          <td class="rang">{i}</td>
          <td>{f'<img src="{html.escape(p.image)}" loading="lazy" alt="">' if p.image else '<div class="noimg"></div>'}</td>
          <td class="titre"><a href="{html.escape(p.lien_fournisseur)}" target="_blank" rel="noopener">{html.escape(p.titre[:90])}</a>
              <div class="cat">{html.escape(p.categorie)}{' · stock ' + html.escape(cj.UE.get(p.pays_stock, '')) if p.pays_stock else ''}</div>{alertes}</td>
          <td><b style="color:{couleur}">{p.score}</b></td>
          <td>{html.escape(p.demande)}</td>
          <td>{f'{p.note_pct:g} %' if p.note_pct else '—'}</td>
          <td>{p.cout:.2f} {s}</td>
          <td><b>{p.prix_vente:.2f} {s}</b><div class="barre">{p.prix_barre:.2f} {s}</div></td>
          <td style="color:{'#1a7f37' if p.benefice_net > 0 else '#cf222e'}">{p.benefice_net:+.2f} {s}<div class="cat">{p.marge_pct} %</div></td>
        </tr>""")
    page = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Produits gagnants — {time.strftime('%d/%m/%Y')}</title>
<style>
 body{{font-family:system-ui,sans-serif;margin:0;padding:24px;background:#f6f8fa;color:#1f2328}}
 h1{{margin:0 0 4px;font-size:22px}} p.sub{{margin:0 0 20px;color:#59636e}}
 .wrap{{overflow-x:auto;background:#fff;border:1px solid #d1d9e0;border-radius:8px}}
 table{{border-collapse:collapse;width:100%;font-size:14px}}
 th,td{{padding:10px;border-bottom:1px solid #eef0f2;text-align:left;vertical-align:top}}
 th{{background:#f6f8fa;font-weight:600;white-space:nowrap}}
 .noimg{{width:64px;height:64px;border-radius:6px;background:#eef0f2}}
 img{{width:64px;height:64px;object-fit:cover;border-radius:6px}}
 .titre{{min-width:260px}} .titre a{{color:#0969da;text-decoration:none}}
 .cat{{color:#59636e;font-size:12px;margin-top:2px}} .rang{{color:#59636e}}
 .barre{{text-decoration:line-through;color:#59636e;font-size:12px}}
 .alerte{{display:inline-block;margin:4px 4px 0 0;padding:1px 6px;border-radius:10px;
          background:#fff1e5;color:#9a6700;font-size:11px}}
</style></head><body>
<h1>Produits gagnants</h1>
<p class="sub">{len(produits)} produits analysés le {time.strftime('%d/%m/%Y à %H:%M')} — triés par score
(demande, avis, rentabilité, prix d'achat impulsif), les produits à écarter en bas.
Coût = produit + livraison + frais d'import.</p>
<div class="wrap"><table>
<tr><th>#</th><th></th><th>Produit</th><th>Score</th><th>Demande</th><th>Avis</th>
<th>Coût</th><th>Prix de vente</th><th>Bénéfice net</th></tr>
{''.join(lignes)}
</table></div></body></html>"""
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(page)


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def verifier_produits(texte, cfg, sortie):
    """Contrôle quelques produits CJ choisis : coût livré, port pour 1 et pour 2, stock, photos."""
    if not cfg["cj_api_key"]:
        sys.exit("Il manque la clé CJ_API_KEY (voir LISEZMOI.md).")
    try:
        bruts, bilan = cj.verifier(cfg["cj_api_key"], cfg, cj.lire_demandes(texte))
    except cj.ErreurCJ as e:
        print(f"⚠️ CJdropshipping : {e}")
        sys.exit(3 if isinstance(e, cj.AccesEnPause) else "Vérification impossible.")
    # On veut tout voir, même un objet cher ou une marque : les alertes le disent
    produits = analyser(bruts, {**cfg, "prix_achat_min": 0, "prix_achat_max": 1e9})
    export_json(produits, os.path.join(sortie, "verifications.json"), ["vérification"], bilan={"cj": bilan})
    for p in produits:
        deux = f"{2 * p.prix_achat + p.livraison_2:.2f} € les 2" if p.livraison_2 else "pas de port pour 2"
        print(f"{p.id} | {p.titre[:60]} | coût livré {p.cout:.2f} € ({deux}) | {p.demande} | "
              f"stock {p.stock} | {p.transporteur} {p.delai} j{' | ' + ', '.join(p.alertes) if p.alertes else ''}")
    for r in bilan["refus"]:
        print(f"{r['id']} | refusé : {r['raison']}")


def main():
    ap = argparse.ArgumentParser(description="Bot de recherche de produits gagnants (CJ et AliExpress)")
    ap.add_argument("--demo", action="store_true", help="utilise des données d'exemple (sans clé API)")
    ap.add_argument("--fichier", nargs="+", default=[], metavar="EXPORT",
                    help="fichiers exportés depuis AliExpress Portals (.xls, .xlsx, .csv), sans clé API")
    ap.add_argument("--source", choices=["auto", "cj", "aliexpress"], default="auto",
                    help="auto = toutes les sources dont on a la clé")
    ap.add_argument("--stock-europe", action="store_true",
                    help="produits expédiés depuis l'Europe : pas de frais d'import")
    ap.add_argument("--mots-cles", default="", help='ex : "gadget cuisine"')
    ap.add_argument("--categories", default="", help="IDs de catégories AliExpress, séparés par des virgules")
    ap.add_argument("--pays", default="FR")
    ap.add_argument("--devise", default="EUR")
    ap.add_argument("--pages", type=int, default=2, help="pages de 50 produits")
    ap.add_argument("--config", default=os.path.join(DOSSIER, "config.json"))
    ap.add_argument("--sortie", default=os.path.join(DOSSIER, "resultats"))
    ap.add_argument("--decisions", default=os.path.join(DOSSIER, "boutique", "veille", "decisions.json"),
                    help="produits déjà examinés, à ne plus proposer")
    ap.add_argument("--verifier", default="", metavar="NUMÉRO:PAYS",
                    help="contrôle seulement ces produits CJ, ex : 1983480170059292673:RO (virgule entre deux)")
    args = ap.parse_args()

    cfg = charger_config(args.config)
    if args.stock_europe:
        cfg["frais_import"] = 0.0
    os.makedirs(args.sortie, exist_ok=True)
    jour = time.strftime("%Y-%m-%d")
    if args.verifier.strip():
        return verifier_produits(args.verifier, cfg, args.sortie)
    decides, bilan, pannes = set(), {}, []

    recherches = ["démo"]
    if args.demo:
        print("Mode démo : données d'exemple")
        with open(os.path.join(DOSSIER, "exemple_produits.json"), encoding="utf-8") as f:
            bruts = json.load(f)
    elif args.fichier:
        recherches = ["export Portals"]
        bruts = lire_exports_portals(args.fichier)
        print(f"{len(bruts)} produits lus dans {len(args.fichier)} fichier(s) Portals")
    else:
        decides = lire_decisions(args.decisions, jour)
        avec_cj = args.source in ("auto", "cj") and cfg["cj_api_key"]
        avec_ali = args.source in ("auto", "aliexpress") and cfg["app_key"] and cfg["app_secret"]
        if not avec_cj and not avec_ali:
            sys.exit("Il manque une clé : CJ_API_KEY, ou app_key et app_secret d'AliExpress "
                     "(voir LISEZMOI.md). Lance avec --demo pour tester.")
        bruts, recherches, en_pause = [], [], False
        if avec_cj:
            print("Recherche des produits les plus vendus par les boutiques sur CJdropshipping…")
            if args.mots_cles:
                cfg["cj_recherches"] = [args.mots_cles] + cfg["cj_recherches"]
            recherches += ["CJ : tendances"] + [f"CJ : {m}" for m in cfg["cj_recherches"]]
            try:
                trouves, bilan["cj"] = cj.recolter(
                    cfg["cj_api_key"], cfg, lambda numero, titre: numero not in decides and titre_autorise(titre),
                    os.path.join(args.sortie, "historique.json"), jour,
                    melanger=lambda fiches: varier(fiches, lambda f: rayon(f["titre"]), 5),
                    trop_cher=trop_cher_pour_son_rayon(cfg))
                bruts += trouves
            except cj.ErreurCJ as e:
                pannes.append(f"CJdropshipping : {e}")
                en_pause = isinstance(e, cj.AccesEnPause)
        if avec_ali:
            principale = [args.mots_cles] if (args.mots_cles or cfg.get("recherche_generale", True)) else []
            recherches_ali = principale + [m for m in cfg["recherches_supplementaires"]
                                           if m and m != args.mots_cles]
            recherches += [f"AliExpress : {m or 'toutes catégories'}" for m in recherches_ali]
            vus = set()
            try:
                for mots in recherches_ali:
                    print(f"Recherche des produits les plus vendus sur AliExpress : "
                          f"{mots or 'toutes catégories'}…")
                    for b in produits_tendance(cfg, mots, args.categories, args.pays,
                                               args.devise, pages=args.pages):
                        if b.get("product_id") not in vus:
                            vus.add(b.get("product_id"))
                            b["_recherche"] = mots or "toutes catégories"
                            bruts.append(b)
            except (ErreurSource, OSError, ValueError) as e:
                pannes.append(f"AliExpress : {e}")
        for panne in pannes:
            print(f"⚠️ {panne}")
        if pannes and not bruts:
            # Code 3 : accès CJ en pause et rien d'autre. L'automatisme prévient sans annoncer une panne
            sys.exit(3 if en_pause and len(pannes) == 1 else "Aucune source n'a répondu.")
        if pannes:
            bilan["pannes"] = pannes

    produits = analyser(bruts, cfg)
    if not produits and (args.demo or args.fichier):
        sys.exit("Aucun produit ne passe les filtres : assouplis-les dans config.json.")
    deja_vus = [p for p in produits if p.id in decides]
    produits = [p for p in produits if p.id not in decides]

    export_csv(produits, os.path.join(args.sortie, "resultats.csv"))
    export_html(produits, os.path.join(args.sortie, "rapport.html"), args.devise)
    bons = varier([p for p in produits if not a_ecarter(p)], lambda p: p.rayon, cfg["maxi_par_rayon"])
    # Un objet de chaque rayon d'abord : les premières lignes du radar doivent donner des idées variées
    radar = varier([dict(r, rayon=rayon(r["titre"])) for r in bilan.get("cj", {}).pop("radar", [])],
                   lambda r: r["rayon"], 1)
    if radar:
        with open(os.path.join(args.sortie, "radar.json"), "w", encoding="utf-8") as f:
            json.dump({"date": jour, "produits": radar}, f, ensure_ascii=False, indent=1)
    export_shopify(bons, os.path.join(args.sortie, "shopify_import.csv"),
                   prix_barre=cfg["prix_barre_shopify"])
    export_markdown(bons, os.path.join(args.sortie, "top.md"), args.devise, args.demo, radar=radar)
    export_json(bons, os.path.join(args.sortie, "produits.json"), recherches, args.demo, bilan=bilan)

    print(f"\n{len(bons)} produits retenus sur {len(bruts)} "
          f"({len(produits) - len(bons)} à écarter : contrefaçon, santé… ; "
          f"{len(deja_vus)} déjà examinés). Top 10 :\n")
    print(f"{'Score':>5}  {'Coût':>7}  {'Vente':>7}  {'Sans pub':>8}  {'Avec pub':>8}  Produit")
    for p in bons[:10]:
        print(f"{p.score:>5}  {p.cout:>7.2f}  {p.prix_vente:>7.2f}  {p.benefice_sans_pub:>+8.2f}  "
              f"{p.benefice_net:>+8.2f}  {p.titre[:50]} — {p.demande}")
    print(f"\nFichiers créés dans {args.sortie}/ : rapport.html, resultats.csv, shopify_import.csv, "
          f"top.md, produits.json" + (", radar.json" if radar else ""))


if __name__ == "__main__":
    main()
