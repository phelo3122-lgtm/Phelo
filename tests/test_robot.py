#!/usr/bin/env python3
"""
Tests du robot, sans clé et sans Internet : une fausse boutique CJ et un faux AliExpress répondent sur cet
ordinateur, avec les mêmes noms de champs que les vrais.

    python3 -m unittest discover -s tests -v
"""

import contextlib
import hashlib
import hmac
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
import unittest.mock
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"

import ali  # noqa: E402
import bot  # noqa: E402
import cj   # noqa: E402

CLE = "CJ0000000@api@cle-de-test-secrete"


def liste(numero, titre, boutiques, prix="6.00", **autres):
    return {"id": numero, "nameEn": titre, "sku": "CJ" + numero, "bigImage": f"https://img.test/{numero}.jpg",
            "sellPrice": prix, "nowPrice": prix, "listedNum": boutiques, "warehouseInventoryNum": 500,
            "twoCategoryName": "Home Decor", **autres}


# Produits en stock par pays, comme les renverrait /product/listV2
CATALOGUE = {
    "DE": [liste("P-VASE", "Nordic Ceramic Vase Home Decor", 850, "4.10-6.30"),
           liste("P-ROSE", "Preserved Rose Gift Box", "1,240", "7.50"),
           liste("P-LEGO", "LEGO Flower Bouquet Building Blocks", 3000),
           liste("P-ROBE", "Women Summer Dress With Flowers", 9000),
           liste("P-VU", "Snow Globe Music Box", 700),
           liste("P-VIDE", "Crystal Rose Ornament", 400),
           liste("P-LENT", "Wooden Puzzle Clock", 300, "9.00")],
    "ES": [liste("P-VASE", "Nordic Ceramic Vase Home Decor", 850, "4.10-6.30")],
}


def fournisseur(numero, titre, boutiques, vendeur, prix="12.00"):
    return {"pid": numero, "productNameEn": titre, "productName": '["mug"]', "listedNum": boutiques, "sellPrice": prix,
            "productImage": f"https://img.test/{numero}.jpg", "categoryName": "Drinkware", "supplierId": vendeur,
            "productType": "SUPPLIER_SHIPPED_PRODUCT"}


# Produits envoyés par des fournisseurs européens, comme les renverrait /product/list
FOURNISSEURS = {
    "RO": [fournisseur("F-TASSE", "Handmade Ceramic Mushroom Mug Set", 36, "S-RO"),
           fournisseur("F-RUPTURE", "Handmade Ceramic Heart Bowl Candle Holder", 30, "S-RO")],
    "DE": [fournisseur(f"F-DE{i}", f"Glass Candle Holder Model {i}", 90 - i, "S-DE", "8.00 -- 9.50") for i in range(5)]
          + [fournisseur("F-CHER", "Crystal Chandelier Lamp", 500, "S-DE", "310.00")],
}
# Ce que les boutiques du monde entier vendent (radar)
MONDE = [liste("M-ROSE", "Eternal Rose Gift Box", 3385), liste("M-LEGO", "LEGO Roses Building Blocks", 9000),
         liste("M-LAMPE", "Flame Aroma Diffuser Lamp", "12,047"), liste("P-VASE", "Nordic Ceramic Vase Home Decor", 850)]


def variante(vid, prix, pays, stock, **autres):
    return {"vid": vid, "variantSku": vid, "variantKey": "White", "variantSellPrice": prix,
            "variantWeight": 420, "variantLength": 200, "variantWidth": 120, "variantHeight": 120,
            "variantImage": f"https://img.test/{vid}.jpg",
            "inventories": [{"countryCode": pays, "totalInventory": stock, "cjInventory": stock,
                             "factoryInventory": 0}], **autres}


def fiche(numero, pays):
    if numero.startswith("F-"):
        stock = 3 if numero == "F-RUPTURE" else 40
        v = {"vid": numero.replace("F-", "V-FR-" if pays == "RO" else "V-SANS-"), "variantSku": numero, "variantKey": "Beige",
             "variantSellPrice": 12.0 if pays == "RO" else 8.0, "variantWeight": 400, "inventoryNum": stock, "inventories": None}
        return {"pid": numero, "productType": "SUPPLIER_SHIPPED_PRODUCT", "productImageSet": [f"https://img.test/{numero}-1.jpg"],
                "description": "<p>Mug</p>", "variants": [v]}
    v = {"P-VASE": [variante("V-GRAND", 6.30, pays, 80), variante("V-PETIT", 4.10, pays, 60),
                    variante("V-RUPTURE", 2.00, pays, 1)],
         "P-ROSE": [variante("V-ROSE", "7.50", pays, 140)],
         "P-VIDE": [variante("V-VIDE", 5.00, pays, 0)],
         "P-LENT": [variante("V-LENT", 9.00, pays, 90)]}.get(numero, [])
    return {"pid": numero, "productNameEn": numero, "productImage": json.dumps(
                [f"https://img.test/{numero}-1.jpg", f"https://img.test/{numero}-2.jpg"]),
            "productWeight": "420.00", "description": "<p>Ceramic,&nbsp;<b>20 cm</b></p><script>x()</script>",
            "variants": v}


class FauxCJ(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def repondre(self, data, statut=200, **autres):
        rep = {"code": 200 if statut == 200 else statut, "result": statut == 200, "message": "Success",
               "data": data, "pointsInfo": {"usedToday": self.server.utilises, "remaining": self.server.points, "total": 50000},
               **autres}
        corps = json.dumps(rep).encode()
        self.send_response(statut)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(corps)

    def suivre(self, chemin):
        s = self.server
        s.appels.append(chemin)
        if chemin != "/authentication/getAccessToken" and self.headers.get("CJ-Access-Token") != "jeton-test":
            self.repondre(None, 401, code=1600001, message="Invalid API key or access token")
            return False
        if s.pannes and s.pannes[0][0] == chemin:
            _, statut, code = s.pannes.pop(0)
            self.repondre(None, statut, code=code, message="Too Many Requests, QPS limit is 1 time/1second")
            return False
        return True

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/bce.xml":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"<Cube><Cube currency='USD' rate='1.2500'/></Cube>")
            return
        if not self.suivre(u.path):
            return
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/product/globalWarehouseList":
            # Format documenté : « success » au lieu de « result »
            self.repondre([{"areaId": 1, "countryCode": "CN", "disabled": False},
                           {"areaId": 2, "countryCode": "US", "disabled": False},
                           {"areaId": 5, "countryCode": "GB", "disabled": False},
                           {"areaId": 3, "countryCode": "ES", "disabled": False},
                           {"areaId": 4, "countryCode": "DE", "disabled": False},
                           {"areaId": 6, "countryCode": "PL", "disabled": True}], result=None, success=True, code=0)
        elif u.path == "/product/listV2":
            self.server.recherches.append(q)
            produits = CATALOGUE.get(q["countryCode"], []) if "countryCode" in q else MONDE
            if q.get("productFlag") == "0":
                produits = [p for p in produits if p["id"] == "P-ROSE"]
            self.repondre({"pageNumber": 1, "totalRecords": self.server.total or len(produits),
                           "content": [{"productList": produits}]})
        elif u.path == "/product/list":
            self.server.listes.append(q)
            produits = FOURNISSEURS.get(q["countryCode"], [])
            self.repondre({"pageNum": 1, "pageSize": 200, "total": self.server.total or len(produits), "list": produits})
        elif u.path == "/product/query":
            self.server.fiches.append(q["pid"])
            self.repondre(fiche(q["pid"], q["countryCode"]))
        elif u.path == "/product/productComments":
            avis = [{"score": "5"}, {"score": "5"}, {"score": "4"}, {"score": "5"}] if q["pid"] == "P-ROSE" else []
            self.repondre({"total": str(len(avis)), "list": avis})
        else:
            self.repondre(None, 404, code=404, message="Interface not found")

    def do_POST(self):
        chemin = urlparse(self.path).path
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if not self.suivre(chemin):
            return
        if chemin == "/authentication/getAccessToken":
            if corps.get("apiKey") != CLE:
                self.repondre(None, 401, code=1600005, message=f"APIkey is wrong: {corps.get('apiKey')}")
            else:
                self.repondre({"accessToken": "jeton-test", "accessTokenExpiryDate": "2027-06-01T00:00:00+08:00"})
        elif chemin == "/logistic/freightCalculate":
            self.server.ports.append(corps)
            if corps["products"][0]["vid"] == "V-LENT" or "SANS" in corps["products"][0]["vid"]:
                self.repondre([])                                  # aucun transporteur vers la France
            elif corps["startCountryCode"] == "ES":
                self.repondre([{"logisticName": "Correos", "logisticPrice": 9.0, "logisticAging": "3-5"}])
            else:
                en_plus = corps["products"][0]["quantity"] - 1     # 1 $ de port par exemplaire de plus
                self.repondre([
                    {"logisticName": "Lent", "logisticPrice": 2.0, "logisticAging": "20-30"},
                    {"logisticName": "DHL", "logisticPrice": 5.0, "logisticAging": "3-6", "taxesFee": 1.0},
                    {"logisticName": "GLS", "logisticPrice": 5.5 + en_plus, "logisticAging": "4-7",
                     "totalPostageFee": 5.5 + en_plus}])


ALI_CLE, ALI_SECRET = "5550001", "secretdetestaliexpress0123456789"


def vendu(numero, titre, ventes, prix="6.40", avis="98.0%"):
    """Un produit comme AliExpress les renvoie vraiment (relevé le 30/12/2026)."""
    return {"product_id": numero, "product_title": titre, "lastest_volume": ventes, "target_sale_price": prix,
            "evaluate_rate": avis, "tax_rate": "0.20", "sku_id": numero * 10, "shop_name": "Vendeur 42",
            "product_main_image_url": f"https://ae-pic-a1.aliexpress-media.com/kf/{numero}.jpg",
            "product_detail_url": f"https://fr.aliexpress.com/item/{numero}.html?pdp_npi=suivi-du-compte",
            "promotion_link": f"https://s.click.aliexpress.com/e/_{numero}"}


VENDUS = {
    "candle holder": [vendu(101, "Christmas Tree Candle Holder Ornament", 9000), vendu(102, "Metal Candle Holder Set", 618),
                      vendu(103, "Glass Candle Holder", 1420, "4.10", "95.5%"), vendu(104, "Disney Castle Candle Holder", 5000),
                      vendu(105, "Women Summer Dress", 7000), vendu(106, "Old Candle Holder", 40)],
    "mug gift": [vendu(103, "Glass Candle Holder", 1420), vendu(201, "Ceramic Mug Gift", 227, "12.39"),
                 vendu(202, "Mushroom Night Light Gift", 3300, "8.00")],
}


SELECTIONS = {
    "AEB_FR_LocalStock_PlatformOperation_20240926": (62, [vendu(1000 + i, f"Glass Vase {i}", i) for i in range(60)]
                                                     + [vendu(1100, "Disney Castle Lamp", 900), vendu(1101, "Women Summer Dress", 800)]),
    "AEB_Poland_LocalStock_PlatformOperation_20241028": (199996, [vendu(1200, "Wooden Miniature House Kit", 70)]),
    "AEB_US_LocalStock_Choice_20240830": (200017, [vendu(1300, "Mug From Texas", 5000)]),
    "AEB_UK_LocalStock_PlatformOperation_20240926": (140043, [vendu(1301, "Mug From London", 5000)]),
}


class FauxAli(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        s = self.server
        q = {k: v[0] for k, v in parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode()).items()}
        s.appels.append(q)
        signe = q.pop("sign")
        chaine = "".join(k + q[k] for k in sorted(q))
        if signe != hmac.new(ALI_SECRET.encode(), chaine.encode(), hashlib.sha256).hexdigest().upper():
            rep = {"error_response": {"type": "ISV", "code": "IncompleteSignature", "request_id": "1",
                                      "msg": f"The request signature does not conform to platform standards {q['app_key']}"}}
        elif s.pannes and s.pannes[0][0] in (q["method"], q.get("keywords")):
            rep = s.pannes.pop(0)[1]
        elif q["method"] in s.refuses:
            rep = {"error_response": {"type": "ISP", "code": "InsufficientPermission", "request_id": "1",
                                      "msg": "App does not have permission to access this api"}}
        else:
            if q["method"] == ali.PROMOTIONS:
                resultat = {"promos": {"promo": [{"promo_name": n, "product_num": k} for n, (k, _) in SELECTIONS.items()]}}
            elif q["method"] == ali.CATEGORIES:
                resultat = {"categories": {"category": [
                    {"category_id": 15, "category_name": "Home & Garden"}, {"category_id": 7, "category_name": "Computer & Office"},
                    {"category_id": 34, "category_name": "Automobiles"}, {"category_id": 1, "category_name": "Toys", "parent_category_id": 9}]}}
            else:
                produits = VENDUS.get(q.get("keywords"), []) if q.get("page_no") == "1" else []
                if q["method"] == ali.PRODUITS_PROMO:
                    page = int(q["page_no"])
                    produits = SELECTIONS[q["promotion_name"]][1][(page - 1) * 50:page * 50]
                resultat = {"total_record_count": len(produits), "products": {"product": produits}} if produits else None
            corps = {"resp_code": 200, "resp_msg": "Call succeeds", "result": resultat} if resultat else {
                "resp_code": 405, "resp_msg": "The result is empty"}
            rep = {q["method"].replace(".", "_") + "_response": {"resp_result": corps, "request_id": "1"}}
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(rep).encode())


class AvecFauxCJ(unittest.TestCase):
    def setUp(self):
        self.serveur = ThreadingHTTPServer(("127.0.0.1", 0), FauxCJ)
        self.serveur.points, self.serveur.pannes, self.serveur.total = 40000, [], 0
        self.serveur.utilises = 50
        for nom in ("appels", "recherches", "listes", "fiches", "ports"):
            setattr(self.serveur, nom, [])
        threading.Thread(target=self.serveur.serve_forever, args=(0.02,), daemon=True).start()
        self.base = f"http://127.0.0.1:{self.serveur.server_port}"
        self.ali = ThreadingHTTPServer(("127.0.0.1", 0), FauxAli)
        self.ali.appels, self.ali.pannes = [], []
        self.ali.refuses = {ali.MEILLEURES_VENTES, ali.VARIANTES, ali.PORT}      # l'accès de base du 30/12/2026
        threading.Thread(target=self.ali.serve_forever, args=(0.02,), daemon=True).start()
        self.dossier = tempfile.TemporaryDirectory()
        os.environ["TAUX_BCE_URL"] = self.base + "/bce.xml"
        self.cfg = bot.charger_config(os.path.join(RACINE, "config.json"))
        self.cfg["cj_recherches"] = ["vase"]

    def tearDown(self):
        for s in (self.serveur, self.ali):
            s.shutdown()
            s.server_close()
        self.dossier.cleanup()

    def chemin(self, nom):
        return os.path.join(self.dossier.name, nom)

    def recolter(self, cle=CLE, decides=(), jour="2027-01-08"):
        client = cj.ClientCJ(cle, base=self.base, pause=0, attente_quota=0)
        with contextlib.redirect_stdout(io.StringIO()) as sortie:
            bruts, bilan = cj.recolter(
                cle, self.cfg, lambda n, t: n not in decides and bot.titre_autorise(t),
                self.chemin("historique.json"), jour, client=client)
        return {b["product_id"]: b for b in bruts}, bilan, sortie.getvalue()

    def test_recherche_complete(self):
        bruts, bilan, _ = self.recolter(decides={"P-VU"})
        self.assertEqual(set(bruts), {"P-VASE", "P-ROSE", "F-TASSE"})
        # Seulement l'Europe ouverte : ni Chine, ni États-Unis, ni Royaume-Uni, ni entrepôt fermé
        self.assertEqual({q["countryCode"] for q in self.serveur.recherches if "countryCode" in q}, {"DE", "ES"})
        self.assertTrue(all(q["isWarehouse"] == "true" for q in self.serveur.recherches if "countryCode" in q))
        self.assertTrue(all(q["orderBy"] == "1" and q["sort"] == "desc" for q in self.serveur.recherches))
        # Marque, hors niche et déjà vu : écartés avant de dépenser des points
        self.assertFalse({"P-LEGO", "P-ROBE", "P-VU"} & set(self.serveur.fiches))
        vase = bruts["P-VASE"]
        # Variante la moins chère encore en stock (pas celle à 2 $, épuisée), départ d'Allemagne (6 $ < 9 $)
        self.assertEqual(vase["_pays_stock"], "DE")
        self.assertEqual([v["vid"] for v in vase["_variantes"]], ["V-GRAND", "V-PETIT"])
        self.assertEqual(vase["_stock"], 140)
        # 1 $ = 0,80 € (taux de test), + 2 % de change, + 20 % de TVA
        self.assertAlmostEqual(vase["target_sale_price"], round(4.10 * .8 * 1.02 * 1.2, 2))
        self.assertAlmostEqual(vase["shipping_fee"], round(5.5 * .8 * 1.02 * 1.2, 2))
        self.assertEqual(vase["_transporteur"], "GLS")            # DHL : 5 $ + 1 $ de taxes = plus cher
        self.assertAlmostEqual(vase["_livraison_2"], round(6.0 * .8 * 1.02 * 1.2, 2))   # 2 vases : DHL à 6 $ < GLS à 6,5 $
        self.assertEqual(vase["product_small_image_urls"], ["https://img.test/P-VASE-1.jpg",
                                                            "https://img.test/P-VASE-2.jpg"])
        self.assertEqual(vase["_description"], "Ceramic, 20 cm")
        rose = bruts["P-ROSE"]
        self.assertEqual((rose["_boutiques"], rose["_tendance"], rose["evaluate_rate"]), (1240, True, 95.0))
        self.assertIsNone(rose["_progression"])                    # premier jour : pas de recul
        self.assertEqual(bilan["livrables"], 3)
        self.assertAlmostEqual(bilan["usd_eur"], .8)

    def test_fournisseurs_europeens(self):
        bruts, bilan, _ = self.recolter()
        # Les 27 pays de l'UE sont demandés, une seule page suffit : pas de recherche par mot
        self.assertEqual({q["countryCode"] for q in self.serveur.listes}, set(cj.UE))
        self.assertEqual(len(self.serveur.listes), len(cj.UE))
        tasse = bruts["F-TASSE"]
        self.assertEqual((tasse["_pays_stock"], tasse["_stock"], tasse["_boutiques"]), ("RO", 40, 36))
        self.assertNotIn("F-RUPTURE", bruts)                       # 3 pièces : pas assez de stock
        # Un fournisseur qui ne livre pas en France : 2 essais, puis on ne dépense plus de points
        self.assertEqual([f for f in self.serveur.fiches if f.startswith("F-DE")], ["F-DE0", "F-DE1"])
        self.assertNotIn("F-CHER", self.serveur.fiches)            # au-dessus du prix d'achat maximum
        self.assertEqual(bilan["resultats_par_pays"]["RO"], {"fournisseurs": 2})

    def test_recherches_par_mot_si_la_page_ne_suffit_pas(self):
        self.serveur.total = 21140
        self.recolter()
        self.assertEqual({q.get("productNameEn", "") for q in self.serveur.listes}, {"", "vase"})
        self.assertIn("vase", {q.get("keyWord") for q in self.serveur.recherches if "countryCode" in q})

    def test_radar_mondial(self):
        bruts, bilan, _ = self.recolter()
        self.assertEqual([r["id"] for r in bilan["radar"]], ["M-LAMPE", "M-ROSE", "P-VASE"])   # sans la marque
        self.assertFalse({"M-LAMPE", "M-ROSE"} & (set(bruts) | set(self.serveur.fiches)))      # jamais importés
        with open(self.chemin("historique.json")) as f:
            self.assertEqual(json.load(f)["M-LAMPE"], {"2027-01-08": 12047})
        self.serveur.recherches.clear()
        self.cfg["cj_radar"] = False
        self.assertEqual(self.recolter()[1]["radar"], [])
        self.assertTrue(all("countryCode" in q for q in self.serveur.recherches))

    def test_les_rayons_alternent(self):
        for titre, attendu in (("LED Mushroom Night Light", "Lumière"), ("Flower Building Blocks Set", "À monter et à jouer"),
                               ("Preserved Rose In Glass Dome With Light", "Fleurs"), ("Rose Jewelry Box", "Bijoux"),
                               ("Ceramic Coffee Mug", "Cuisine et café"), ("Scented Candle Holder", "Cocooning"),
                               ("Wooden Photo Frame", "Souvenirs"), ("Nordic Resin Statue", "Déco"),
                               ("Boîte à musique en bois", "À monter et à jouer"), ("Lampe champignon", "Lumière")):
            self.assertEqual(bot.rayon(titre), attendu, titre)
        titres = ["Lamp 1", "Lamp 2", "Lamp 3", "Lamp 4", "Vase 1", "Mug 1", "Lamp 5", "Statue 1"]
        self.assertEqual(bot.varier(titres, bot.rayon),
                         ["Lamp 1", "Lamp 2", "Vase 1", "Mug 1", "Statue 1", "Lamp 3", "Lamp 4", "Lamp 5"])
        self.assertEqual(bot.varier([], bot.rayon), [])

    def test_analyse_et_prix(self):
        bruts, _, _ = self.recolter()
        produits = {p.id: p for p in bot.analyser(list(bruts.values()), self.cfg)}
        rose = produits["P-ROSE"]
        self.assertEqual(rose.frais_import, 0)                     # colis européen : pas de douane
        self.assertIn("1 240 boutiques", rose.demande)
        self.assertGreater(rose.score, produits["P-VASE"].score - 30)
        attendu = rose.prix_vente * (1 - .03 - .124) - .30 - rose.cout
        self.assertAlmostEqual(rose.benefice_sans_pub, attendu, places=2)
        self.assertAlmostEqual(rose.benefice_net, attendu - 6, places=2)

    def test_bijoux_trop_chers_sans_depenser_de_points(self):
        """Le port du fournisseur est connu après le premier objet : inutile de vérifier ses 60 bijoux."""
        bijoux = [fournisseur(f"F-BIJOU{i}", f"Heart Necklace Gift {i}", 9 - i, "S-RO", "24.00") for i in range(3)]
        with unittest.mock.patch.dict(FOURNISSEURS, {"RO": FOURNISSEURS["RO"] + bijoux}):
            client = cj.ClientCJ(CLE, base=self.base, pause=0, attente_quota=0)
            with contextlib.redirect_stdout(io.StringIO()) as sortie:
                bruts, bilan = cj.recolter(CLE, self.cfg, lambda n, t: bot.titre_autorise(t), self.chemin("h.json"),
                                           "2027-01-08", client=client, trop_cher=bot.trop_cher_pour_son_rayon(self.cfg))
        self.assertIn("F-TASSE", {b["product_id"] for b in bruts})
        self.assertEqual([f for f in self.serveur.fiches if "BIJOU" in f], [])
        self.assertEqual(bilan["trop_chers"], 3)
        self.assertIn("3 trop chers à cause du port", sortie.getvalue())

    def test_bijou_trop_cher_pour_son_rayon(self):
        def bijou(prix):
            return bot.analyser([{"product_id": "B", "product_title": "Stainless Steel Heart Necklace",
                                  "target_sale_price": prix, "shipping_fee": 15, "_source": "CJdropshipping"}], self.cfg)[0]
        self.assertTrue(bot.a_ecarter(bijou(11)))                  # 26 € livré : il faudrait le vendre 45 €
        self.cfg["prix_maxi_par_rayon"] = {}
        self.assertFalse(bot.a_ecarter(bijou(11)))

    def test_progression_sur_une_semaine(self):
        avant = {"P-ROSE": {"2027-01-01": 1170, "2026-11-01": 5}, "VIEUX": {"2026-11-01": 9}}
        with open(self.chemin("historique.json"), "w") as f:
            json.dump(avant, f)
        bruts, _, _ = self.recolter()
        self.assertEqual(bruts["P-ROSE"]["_progression"], 70)
        with open(self.chemin("historique.json")) as f:
            histo = json.load(f)
        self.assertEqual(histo["P-ROSE"], {"2027-01-01": 1170, "2027-01-08": 1240})
        self.assertNotIn("VIEUX", histo)

    def test_trop_d_appels_puis_ok(self):
        self.serveur.pannes = [("/product/listV2", 429, 1600200), ("/product/query", 503, 500)]
        bruts, bilan, _ = self.recolter()
        self.assertIn("P-ROSE", bruts)
        self.assertFalse(bilan["quota_atteint"])

    def test_points_epuises_garde_ce_qui_est_trouve(self):
        self.serveur.pannes = [("/product/query", 429, 1600200)] * 3
        bruts, bilan, sortie = self.recolter()
        self.assertTrue(bilan["quota_atteint"])
        self.assertIn("demande une pause", sortie)
        self.assertEqual(bruts, {})
        self.assertGreater(bilan["produits_differents"], 3)        # l'historique du jour est gardé
        self.assertTrue(os.path.exists(self.chemin("historique.json")))

    def test_points_presque_finis_on_s_arrete_avant(self):
        self.serveur.points = 100
        _, bilan, _ = self.recolter()
        self.assertTrue(bilan["quota_atteint"])
        self.assertLess(len(self.serveur.appels), 4)
        # CJ annonce parfois trop de points restants : on regarde aussi ce qui est déjà utilisé
        self.serveur.points, self.serveur.utilises = 50000, 49800
        self.serveur.appels.clear()
        self.assertTrue(self.recolter()[1]["quota_atteint"])
        self.assertLess(len(self.serveur.appels), 4)

    def test_mauvaise_cle_jamais_affichee(self):
        with self.assertRaises(cj.ErreurCJ) as e:
            self.recolter(cle="CJ1@api@fausse-cle")
        self.assertNotIn("fausse-cle", str(e.exception))
        self.assertIn("APIkey is wrong", str(e.exception))

    def lancer(self, *options, cle=CLE, **env):
        # Le programme entier, comme sur GitHub, mais contre la fausse boutique
        code = ("import sys, cj; init = cj.ClientCJ.__init__; "
                "cj.ClientCJ.__init__ = lambda s, c, **k: init(s, c, pause=0, attente_quota=0); "
                "import ali; init_ali = ali.ClientAli.__init__; "
                "ali.ClientAli.__init__ = lambda s, *a: init_ali(s, *a, pause=0); "
                "import bot; bot.main()")
        environ = {**os.environ, "CJ_API_BASE": self.base, "CJ_API_KEY": cle, "ALI_APP_KEY": "",
                   "ALI_API_BASE": f"http://127.0.0.1:{self.ali.server_port}",
                   "ALI_APP_SECRET": "", "PYTHONPATH": RACINE, "PYTHONDONTWRITEBYTECODE": "1", **env}
        return subprocess.run([sys.executable, "-c", code, *options, "--sortie", self.chemin("sortie")],
                              capture_output=True, text=True, env=environ, timeout=60)

    def test_programme_entier(self):
        with open(self.chemin("decisions.json"), "w") as f:
            json.dump({"P-VASE": {"decision": "refusé", "raison": "photo floue"},
                       "P-ROSE": {"decision": "refusé", "raison": "rupture", "jusqu_au": "2020-01-01"}}, f)
        r = self.lancer("--decisions", self.chemin("decisions.json"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn(CLE, r.stdout + r.stderr)
        with open(self.chemin("sortie/produits.json"), encoding="utf-8") as f:
            resultat = json.load(f)
        ids = [p["id"] for p in resultat["produits"]]
        self.assertIn("P-ROSE", ids)                               # refus provisoire dépassé : revient
        self.assertNotIn("P-VASE", ids)                            # déjà refusé : ne revient pas
        self.assertFalse(resultat["demo"])
        self.assertNotIn(CLE, json.dumps(resultat))
        with open(self.chemin("sortie/top.md"), encoding="utf-8") as f:
            top = f.read()
        self.assertIn("En stock : Allemagne (140 pièces), livré en 4-7 jours", top)
        self.assertNotIn("Mode démo", top)
        self.assertIn(", port de ", top)                           # 2 exemplaires dans le même colis
        self.assertIn("Lumière : [Flame Aroma Diffuser Lamp]", top)
        self.assertIn("12 047 boutiques", top)
        self.assertNotIn("radar", resultat["bilan"]["cj"])         # rangé dans son propre fichier
        self.assertEqual(sorted(os.listdir(self.chemin("sortie"))),
                         ["historique.json", "produits.json", "radar.json", "rapport.html", "resultats.csv",
                          "shopify_import.csv", "top.md"])

    def test_verifier_quelques_produits(self):
        lien = "https://cjdropshipping.com/product/handmade-mug-p-F-TASSE.html"
        self.assertEqual(cj.lire_demandes(f" 1983480170059292673:ro, {lien}:RO "),
                         [("1983480170059292673", "RO"), ("F-TASSE", "RO")])
        for faux in ("1983480170059292673", "1983:CN", "a b:c"):
            with self.assertRaises(cj.ErreurCJ):
                cj.lire_demandes(faux)
        r = self.lancer("--verifier", f"{lien}:RO, P-VIDE:DE, P-LENT:DE")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn(CLE, r.stdout + r.stderr)
        with open(self.chemin("sortie/verifications.json"), encoding="utf-8") as f:
            resultat = json.load(f)
        self.assertEqual([(p["id"], p["stock"], p["livraison_2"]) for p in resultat["produits"]],
                         [("F-TASSE", 40, round(6.0 * .8 * 1.02 * 1.2, 2))])
        self.assertEqual({r["id"]: r["raison"] for r in resultat["bilan"]["cj"]["refus"]},
                         {"P-VIDE": "pas assez de stock (Allemagne)", "P-LENT": "aucun transporteur jusqu'en France"})
        # Rien d'autre n'est touché : ni recherche, ni historique, ni top 10
        self.assertEqual(os.listdir(self.chemin("sortie")), ["verifications.json"])
        self.assertEqual(self.serveur.recherches + self.serveur.listes, [])
        self.serveur.pannes = [("/product/query", 403, 1600014)]
        self.assertEqual(self.lancer("--verifier", "F-TASSE:RO").returncode, 3)
        self.assertNotEqual(self.lancer("--verifier", "F-TASSE").returncode, 0)

    def test_aucun_produit_pret(self):
        """Rien à vendre en Europe ce jour-là : le rapport le dit et montre quand même le radar."""
        with open(self.chemin("decisions.json"), "w") as f:
            json.dump({n: {"decision": "refusé"} for n in ("P-VASE", "P-ROSE", "P-VU", "F-TASSE")}, f)
        r = self.lancer("--decisions", self.chemin("decisions.json"))
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(self.chemin("sortie/produits.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["produits"], [])
        with open(self.chemin("sortie/top.md"), encoding="utf-8") as f:
            top = f.read()
        self.assertIn("Aucun produit prêt aujourd'hui", top)
        self.assertIn("Eternal Rose Gift Box", top)

    def test_programme_mauvaise_cle(self):
        r = self.lancer(cle="CJ1@api@fausse-cle")
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("fausse-cle", r.stdout + r.stderr)

    def test_acces_en_pause_n_est_pas_une_panne(self):
        for chemin in ("/authentication/getAccessToken", "/product/listV2"):
            self.serveur.pannes = [(chemin, 403, 1600014)]
            r = self.lancer()
            self.assertEqual(r.returncode, 3, r.stderr)
            self.assertIn("accès en pause", r.stdout)
            self.assertNotIn(CLE, r.stdout + r.stderr)

    def test_programme_sans_cle(self):
        r = self.lancer(cle="")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Il manque une clé", r.stderr)

    # ---------------------------------------------------------------- AliExpress

    def radar_ali(self, secret=ALI_SECRET, jour="2027-01-08", mots=("candle holder", "mug gift"), **options):
        self.cfg["recherches_supplementaires"] = list(mots)
        client = ali.ClientAli(ALI_CLE, secret, base=f"http://127.0.0.1:{self.ali.server_port}", pause=0)
        with contextlib.redirect_stdout(io.StringIO()):
            return ali.recolter(client, self.cfg, lambda n, t: bot.titre_autorise(t) and bot.de_saison(t, jour),
                                self.chemin("historique-aliexpress.json"), jour, **options)

    def test_ali_radar(self):
        radar, bilan = self.radar_ali()
        # Écartés : Noël en janvier, Disney, une robe, et un objet vendu 40 fois
        self.assertEqual([(f["id"], f["ventes_30j"]) for f in radar], [("202", 3300), ("103", 1420), ("102", 618), ("201", 227)])
        self.assertEqual(radar[1], {
            "id": "103", "titre": "Glass Candle Holder", "ventes_30j": 1420, "prix": 4.1, "avis_pct": 95.5,
            "image": "https://ae-pic-a1.aliexpress-media.com/kf/103.jpg", "recherche": "candle holder",
            "lien": "https://fr.aliexpress.com/item/103.html", "progression": None, "vendeurs": 1})
        self.assertFalse(bilan["advanced_api"])
        # Les « meilleures ventes » sont essayées une fois, puis la recherche normale suffit
        self.assertEqual([q["method"] for q in self.ali.appels].count(ali.MEILLEURES_VENTES), 1)
        self.assertEqual({q["sort"] for q in self.ali.appels}, {"LAST_VOLUME_DESC"})
        # Le jour où AliExpress donne l'autorisation, le robot s'en sert tout seul
        self.ali.refuses = set()
        self.assertTrue(self.radar_ali()[1]["advanced_api"])

    def test_ali_doublons_et_fournitures(self):
        titres = ("Minimalist Human Profile Eyeglass Holder Desk Decor 3D Printed", "Minimalist Human Profile Eyeglass Holder Desk Decor New",
                  "Waxed Cotton Candle Wick 100pcs Candle Making", "Monster Energy Can Plush Doll", "Eternal Rose Lamp")
        produits = [vendu(300 + i, t, 9000 - i) for i, t in enumerate(titres)]
        with unittest.mock.patch.dict(VENDUS, {"mug gift": produits}):
            radar, _ = self.radar_ali(mots=["mug gift"])
        self.assertEqual([(f["id"], f["vendeurs"]) for f in radar], [("300", 2), ("304", 1)])

    def test_personnages_vus_le_30_decembre(self):
        for non in ("6pcs/set Chiikawa Cartoon Cute Hachiware Desk Decoration", "Zuru Mini Brands Mystery Ball Gift"):
            self.assertFalse(bot.titre_autorise(non), non)

    def test_ali_noel_revient_a_l_automne(self):
        self.assertIn("101", [f["id"] for f in self.radar_ali(jour="2027-11-20")[0]])
        self.assertFalse(bot.de_saison("Halloween Pumpkin Lamp", "2027-12-01"))
        self.assertTrue(bot.de_saison("Halloween Pumpkin Lamp", "2027-09-15"))
        self.assertTrue(bot.de_saison("Rose Lamp", "2027-01-05"))

    def test_ali_progression(self):
        self.radar_ali(jour="2027-01-01")
        with unittest.mock.patch.dict(VENDUS, {"mug gift": [vendu(202, "Mushroom Night Light Gift", 4000, "8.00")]}):
            radar, _ = self.radar_ali(jour="2027-01-08")
        self.assertEqual({f["id"]: f["progression"] for f in radar}, {"202": 700, "103": 0, "102": 0})

    def test_ali_mauvais_secret_jamais_affiche(self):
        with self.assertRaises(ali.ErreurAli) as e:
            self.radar_ali(secret="mauvaissecret0123456789")
        self.assertIn("IncompleteSignature", str(e.exception))
        self.assertNotIn(ALI_CLE, str(e.exception))
        self.assertNotIn("mauvaissecret", str(e.exception))

    def test_ali_une_recherche_en_panne(self):
        """« System Error » arrive vraiment de temps en temps : les autres recherches continuent."""
        panne = {"x_response": {"resp_result": {"resp_code": 404, "resp_msg": "System Error"}}}
        limite = {"error_response": {"type": "ISP", "code": "ApiCallLimit", "msg": "Api access frequency exceeds the limit"}}
        self.ali.pannes = [("candle holder", {**limite}), ("candle holder", panne), ("mug gift", limite)]
        radar, bilan = self.radar_ali()
        self.assertEqual(list(bilan["erreurs"]), ["candle holder"])
        self.assertEqual([f["id"] for f in radar], ["202", "103", "201"])

    def test_programme_avec_aliexpress_seul(self):
        r = self.lancer(cle="", ALI_APP_KEY=ALI_CLE, ALI_APP_SECRET=ALI_SECRET, ALI_TRACKING_ID="default")
        self.assertEqual(r.returncode, 0, r.stderr)
        fichiers = {}
        for nom in os.listdir(self.chemin("sortie")):
            with open(self.chemin("sortie/" + nom), encoding="utf-8") as f:
                fichiers[nom] = f.read()
        tout = r.stdout + r.stderr + "".join(fichiers.values())
        for secret in (ALI_CLE, ALI_SECRET, "s.click", "pdp_npi", "Vendeur 42"):       # rien de privé en public
            self.assertNotIn(secret, tout)
        self.assertEqual(json.loads(fichiers["produits.json"])["produits"], [])        # départ inconnu : jamais proposé
        radar = json.loads(fichiers["radar.json"])
        self.assertEqual(radar["produits"], [])
        self.assertEqual([(f["id"], f["rayon"]) for f in radar["aliexpress"]][:3],
                         [("202", "Lumière"), ("103", "Cocooning"), ("201", "Cuisine et café")])
        self.assertIn("**3 300 ventes**, 8.00 €, 98 % d'avis positifs", fichiers["top.md"])

    def test_une_source_en_panne_n_arrete_pas_l_autre(self):
        r = self.lancer(ALI_APP_KEY=ALI_CLE, ALI_APP_SECRET="mauvaissecret0123456789")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("⚠️ AliExpress : IncompleteSignature", r.stdout)
        with open(self.chemin("sortie/produits.json"), encoding="utf-8") as f:
            self.assertIn("P-ROSE", [p["id"] for p in json.load(f)["produits"]])
        self.serveur.pannes = [("/authentication/getAccessToken", 403, 1600014)]
        r = self.lancer(ALI_APP_KEY=ALI_CLE, ALI_APP_SECRET=ALI_SECRET)
        self.assertEqual(r.returncode, 0, r.stderr)                                    # CJ en pause, AliExpress répond
        self.assertIn("accès en pause", r.stdout)

    def test_ali_etude_de_la_demande(self):
        client = ali.ClientAli(ALI_CLE, ALI_SECRET, base=f"http://127.0.0.1:{self.ali.server_port}", pause=0)
        etude = ali.etudier(client, ["mug gift", "rien du tout"])
        self.assertEqual((etude["mug gift"]["ventes_30j"], etude["mug gift"]["plus_de_100"]), (3300 + 1420 + 227, 3))
        self.assertEqual(etude["mug gift"]["premiers"][0]["ventes_30j"], 3300)
        self.assertNotIn("s.click", json.dumps(etude))
        self.assertEqual(etude["rien du tout"]["produits"], 0)

    def test_ali_controle_des_cles(self):
        client = ali.ClientAli(ALI_CLE, ALI_SECRET, base=f"http://127.0.0.1:{self.ali.server_port}", pause=0)
        rapport = ali.controler(client)
        self.assertEqual(rapport["autorisations"]["recherche"], "ok")
        self.assertIn("InsufficientPermission", rapport["autorisations"]["port et pays de départ"])
        self.assertIn("lastest_volume", rapport["champs"])
        self.assertEqual(sum(rapport["delais"].values()), len(VENDUS["candle holder"]))
        self.assertNotIn("promotion_link", json.dumps(rapport["delais"]))


    def test_ali_stock_europe(self):
        """Seulement l'Union européenne ; petite sélection lue en entier, grande sélection lue par rayon."""
        client = ali.ClientAli(ALI_CLE, ALI_SECRET, base=f"http://127.0.0.1:{self.ali.server_port}", pause=0)
        stock = ali.stock_europe(client, bot.titre_autorise)
        self.assertEqual(set(stock), {"France", "Pologne"})
        france = stock["France"]
        self.assertEqual((france["lus"], len(france["produits"])), (62, 61))                    # la marque est écartée
        self.assertEqual([(f["titre"], f["niche"]) for f in france["produits"][:2]], [("Women Summer Dress", False), ("Glass Vase 59", True)])
        demandes = [q for q in self.ali.appels if q["method"] == ali.PRODUITS_PROMO]
        self.assertEqual([q.get("category_id") for q in demandes if "Poland" in q["promotion_name"]], ["15"])
        self.assertNotIn("s.click", json.dumps(stock))


class SansServeur(unittest.TestCase):
    def test_demo(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, os.path.join(RACINE, "bot.py"), "--demo", "--sortie", d],
                               capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(os.path.join(d, "top.md"), encoding="utf-8") as f:
                self.assertIn("Mode démo", f.read())
            with open(os.path.join(d, "produits.json"), encoding="utf-8") as f:
                self.assertTrue(json.load(f)["demo"])

    def test_meme_prix_que_le_calculateur(self):
        """Le robot et prix.py (skill fiche produit) doivent conseiller le même prix."""
        script = os.path.join(RACINE, ".claude/skills/trouvaille-produit/scripts/prix.py")
        cfg = bot.charger_config(os.path.join(RACINE, "config.json"))
        for achat, port in ((6.59, 1.99), (12.5, 0), (3.2, 4.8)):
            r = subprocess.run([sys.executable, script, "--achat", str(achat), "--livraison", str(port)],
                               capture_output=True, text=True, timeout=30)
            conseil = re.search(r"Prix conseillé : ([\d,]+)", r.stdout).group(1).replace(",", ".")
            p = bot.Produit("1", "t", "", achat, port, 0, 0, "", "")
            bot.calculer_prix(p, cfg)
            self.assertAlmostEqual(p.prix_vente, float(conseil), places=2)

    def test_lecture_des_nombres(self):
        for lu, attendu in (("3.20-4.80", 3.2), ("1,234", 1234), (None, 0), ("", 0), ("11.85 -- 14.20", 11.85)):
            self.assertAlmostEqual(cj.nombre(lu), attendu)

    def test_niche(self):
        for oui in ("Preserved Rose Gift Box With Necklace", "3D Wooden Puzzle Clock", "Galaxy Projector Lamp"):
            self.assertTrue(cj.dans_la_niche(oui), oui)
        for oui in ("Wooden Watch Box Gift For Men", "Cute Cat Paws Glass Mug", "3 Piece Mini LED Rose Night Light Set",
                    "Personalized Pet Portrait Photo Frame", "Set Of 2 Handmade Embossed Flower Face Mugs 400ml"):
            self.assertTrue(cj.dans_la_niche(oui), oui)
        # Intrus vus dans la vraie recherche du 28/12/2026
        for non in ("Elegant Floral Print Two-Piece Set - Round Neck", "Zippered Shoulder Bag Handbag With Scarf Gift",
                    "LED Flashlight Torch Emergency Lamp", "Facial Steamer Beauty Humidifier", "30W Ceiling Fan Lamp LED",
                    "Three Piece Cotton Duvet Cover Set Plaid Pillowcases", "Rose Gold Women Watches Starry Sky",
                    "Pet Cooling Pad Bed For Dogs Cats Pet Blanket", "Garden Shear Rose Shear Flower Shear"):
            self.assertFalse(cj.dans_la_niche(non), non)
        # Intrus du 30/12/2026
        for non in ("Pop-Up Foldable Football Goal Nylon Mini Net Perfect Christmas Gift",
                    "Waterproof Storage Box Foldable Organiser With Lid Floral Print",
                    "Ten Piece Rectangular Nesting Gift Box Set With Lids Red Tartan Plaid Base Teddy Bear",
                    "Extra Long Bathroom Flexible Stainless Steel Pipe Household Flower Wine Shower Hose",
                    "Body Cleaning Care Orange Moisturizing Whitening Fragrance Gift Set Gentle"):
            self.assertFalse(cj.dans_la_niche(non), non)
        # Intrus du 30/12/2026, l'après-midi : le titre parle de cadeau ou de rose, le produit non
        for non in ("Set Acne All-in-One Kit Home Care Kit Gift Ready", "Skin Set Home Care Kit Gift Ready for Travel",
                    "Female Care Rose Yoni Oil", "Rose fragrance Toilet Cleaner Mousse 120ml",
                    "DIY Toy Couple Hand Model Clone Powder", "Decoration and Repair Wall Paste"):
            self.assertFalse(cj.dans_la_niche(non), non)
        for rayon in ("Body Care", "Essential Oil", "Bathroom Storage"):
            self.assertFalse(cj.dans_la_niche("Rose Gift Set", rayon), rayon)
        for rayon in ("Drinkware", "Decorative Flowers & Wreaths", "Storage Bags & Cases & Boxes", ""):
            self.assertTrue(cj.dans_la_niche("Rose Gift Set", rayon), rayon)
        for oui in ("Powder Blue Ceramic Vase", "Essential Oil Diffuser Flame Lamp", "Skeleton Clock"):
            self.assertTrue(cj.dans_la_niche(oui), oui)
        for oui in ("Personalized Baby Shower Gift Wooden Photo Frame", "Wooden Nesting Dolls Christmas Ornaments"):
            self.assertTrue(cj.dans_la_niche(oui), oui)
        for non in ("Women Dress Floral", "Phone Case Flower", "Dog Leash", "Garden Hose"):
            self.assertFalse(cj.dans_la_niche(non), non)

    def test_tasse_a_the_n_est_pas_un_aliment(self):
        for oui in ("Handmade Ceramic Mug Set With Yellow Daisy Design For Coffee And Tea",
                    "9-Piece Matcha Set | Matcha Tea Set | Matcha Whisk", "Christmas Tea Light Candle Holders",
                    "Wooden Board For Food Presentation", "Boîte cadeau qualité alimentaire",
                    "Ten Piece Nesting Gift Box Set With Lids Cream Rainbow Hearts"):
            self.assertTrue(bot.titre_autorise(oui), oui)
        for non in ("Slimming Herbal Tea Gift", "Green Tea Bags", "Organic Matcha Powder", "Vitamin Capsules",
                    "Complément alimentaire", "Baby Food Maker", "Posture Corrector", "Vase Cleaning Medical Device",
                    "Rose Hand Cream Gift Set", "Crème visage hydratante", "Rose Perfume"):
            self.assertFalse(bot.titre_autorise(non), non)

    def test_historique_recul_insuffisant(self):
        hier = str(date(2027, 1, 8) - timedelta(days=1))
        self.assertIsNone(cj.progression({"A": {hier: 10, "2027-01-08": 20}}, "A", "2027-01-08"))


if __name__ == "__main__":
    unittest.main()
