"""Prépare les données de l'aperçu en direct (dossier assets/), à partir de celles du générateur.

    python3 faire_donnees.py        # dépendances : numpy, pillow, geonamescache, fonttools, brotli

- ciel-etoiles.js   : étoiles jusqu'à la magnitude 7, constellations et Voie lactée réduite
- ciel-villes.js    : villes chargées dès que le client commence à écrire
- ciel-communes.js  : petites communes de France, chargées seulement si la ville n'est pas dans la première liste
- ciel-serif.woff2, ciel-inter.woff2 : les deux polices de l'affiche, réduites aux lettres utiles

Les commandes (../commande.py) lisent les mêmes listes de villes : l'aperçu et l'affiche ont donc les mêmes coordonnées.
"""
import base64
import collections
import json
import sys
from pathlib import Path

import numpy as np

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))
import carte_du_ciel as cc  # noqa: E402

SORTIE = ICI / "assets"
MAG_MAX = 7.0
CREDIT_ETOILES = ("/* Étoiles, constellations et Voie lactée : d3-celestial. Copyright (c) 2015, Olaf Frohn. "
                  "Licence BSD 3 clauses : https://github.com/ofrohn/d3-celestial/blob/master/LICENSE */\n")
CREDIT_VILLES = "/* Villes : GeoNames, https://www.geonames.org, licence CC BY 4.0. Coordonnées en secondes d'arc, base 36. */\n"
OUTRE_MER = {"GP", "MQ", "GF", "RE", "YT", "PM", "BL", "MF", "NC", "PF", "WF"}
# Pays où les clients francophones ont souvent de la famille ou des souvenirs : seuil de population plus bas.
PROCHES = {"BE", "CH", "LU", "MC", "AD", "MA", "DZ", "TN", "SN", "CI", "CM", "CD", "CG", "GA", "BJ", "TG", "ML", "GN", "BF",
           "MG", "MU", "KM", "HT", "LB", "EG", "ES", "IT", "PT", "DE", "GB", "NL", "IE", "GR", "HR"}
# Noms français des villes étrangères → (nom GeoNames, pays)
EXONYMES = """Londres=London,GB|Édimbourg=Edinburgh,GB|Douvres=Dover,GB|Cantorbéry=Canterbury,GB|Rome=Rome,IT|Milan=Milan,IT|Turin=Turin,IT
Venise=Venice,IT|Florence=Florence,IT|Naples=Naples,IT|Gênes=Genoa,IT|Bologne=Bologna,IT|Vérone=Verona,IT|Padoue=Padua,IT|Palerme=Palermo,IT
Syracuse=Siracusa,IT|Pise=Pisa,IT|Sienne=Siena,IT|Catane=Catania,IT|Trévise=Treviso,IT|Trieste=Trieste,IT|Ravenne=Ravenna,IT|Pérouse=Perugia,IT|Lucques=Lucca,IT
Barcelone=Barcelona,ES|Madrid=Madrid,ES|Séville=Sevilla,ES|Grenade=Granada,ES|Cordoue=Córdoba,ES|Cadix=Cadiz,ES|Saragosse=Zaragoza,ES|Valence=Valencia,ES
Malaga=Málaga,ES|Alicante=Alicante,ES|Saint-Sébastien=Donostia / San Sebastián,ES|Pampelune=Pamplona,ES|Tolède=Toledo,ES|Majorque=Palma,ES|Palma de Majorque=Palma,ES|Ibiza=Ibiza,ES|Ténérife=Santa Cruz de Tenerife,ES
Saint-Jacques-de-Compostelle=Santiago de Compostela,ES|Lisbonne=Lisbon,PT|Porto=Porto,PT|Athènes=Athens,GR|Thessalonique=Thessaloníki,GR|Corfou=Corfu,GR
Vienne=Vienna,AT|Salzbourg=Salzburg,AT|Munich=Munich,DE|Cologne=Köln,DE|Francfort=Frankfurt am Main,DE|Hambourg=Hamburg,DE|Nuremberg=Nuremberg,DE|Dresde=Dresden,DE
Brême=Bremen,DE|Hanovre=Hannover,DE|Mayence=Mainz,DE|Trèves=Trier,DE|Aix-la-Chapelle=Aachen,DE|Sarrebruck=Saarbrücken,DE|Fribourg-en-Brisgau=Freiburg,DE|Constance=Konstanz,DE
Bruxelles=Brussels,BE|Anvers=Antwerp,BE|Gand=Gent,BE|Bruges=Brugge,BE|Liège=Liège,BE|Louvain=Leuven,BE|Malines=Mechelen,BE|Ostende=Ostend,BE|Courtrai=Kortrijk,BE|Mons=Mons,BE|Namur=Namur,BE
Genève=Geneva,CH|Zurich=Zürich,CH|Berne=Bern,CH|Bâle=Basel,CH|Lucerne=Luzern,CH|Saint-Gall=Sankt Gallen,CH|Bienne=Biel/Bienne,CH|Fribourg=Fribourg,CH|Soleure=Solothurn,CH
La Haye=The Hague,NL|Copenhague=Copenhagen,DK|Göteborg=Gothenburg,SE|Varsovie=Warsaw,PL|Cracovie=Kraków,PL|Gdansk=Gdańsk,PL|Prague=Prague,CZ|Bucarest=Bucharest,RO
Kiev=Kyiv,UA|Moscou=Moscow,RU|Saint-Pétersbourg=Saint Petersburg,RU|Istanbul=Istanbul,TR|Le Caire=Cairo,EG|Alexandrie=Alexandria,EG|Louxor=Luxor,EG|Assouan=Aswān,EG
Gizeh=Giza,EG|Charm el-Cheikh=Sharm el-Sheikh,EG|Hurghada=Hurghada,EG|Alger=Algiers,DZ|Oran=Oran,DZ|Constantine=Constantine,DZ|Béjaïa=Béjaïa,DZ|Tizi Ouzou=Tizi Ouzou,DZ|Tlemcen=Tlemcen,DZ|Sétif=Sétif,DZ
Tunis=Tunis,TN|Sousse=Sousse,TN|Sfax=Sfax,TN|Djerba=Houmt Souk,TN|Marrakech=Marrakesh,MA|Fès=Fes,MA|Tanger=Tangier,MA|Casablanca=Casablanca,MA|Rabat=Rabat,MA|Meknès=Meknes,MA
Beyrouth=Beirut,LB|Jérusalem=Jerusalem,IL|Tel-Aviv=Tel Aviv,IL|Damas=Damascus,SY|Bagdad=Baghdad,IQ|Téhéran=Tehran,IR|Riyad=Riyadh,SA|Djeddah=Jeddah,SA|La Mecque=Makkah,SA|Médine=Madinah,SA
Dubaï=Dubai,AE|Abou Dabi=Abu Dhabi,AE|Koweït=Kuwait City,KW|Erevan=Yerevan,AM|Addis-Abeba=Addis Ababa,ET|Tananarive=Antananarivo,MG|Le Cap=Cape Town,ZA
New York=New York City,US|Philadelphie=Philadelphia,US|La Nouvelle-Orléans=New Orleans,US|Washington=Washington,US|Mexico=Mexico City,MX|La Havane=Havana,CU|Saint-Domingue=Santo Domingo,DO|Québec=Québec,CA|Montréal=Montréal,CA
Bogota=Bogotá,CO|Pékin=Beijing,CN|Canton=Guangzhou,CN|Séoul=Seoul,KR|Tokyo=Tokyo,JP|Kyoto=Kyoto,JP|Singapour=Singapore,SG|Hanoï=Hanoi,VN|Hô-Chi-Minh-Ville=Ho Chi Minh City,VN|Saïgon=Ho Chi Minh City,VN
Manille=Manila,PH|Bombay=Mumbai,IN|New Delhi=New Delhi,IN|Calcutta=Kolkata,IN|Pondichéry=Puducherry,IN|Katmandou=Kathmandu,NP|Bali=Denpasar,ID|Phuket=Phuket,TH|Santorin=Firá,GR|Mykonos=Mykonos,GR"""


def b36(n):
    n, s, signe = abs(int(n)), "", "-" if n < 0 else ""
    while True:
        s = "0123456789abcdefghijklmnopqrstuvwxyz"[n % 36] + s
        n //= 36
        if not n:
            return signe + s


def etoiles():
    et = np.load(cc.DONNEES / "etoiles.npz")
    ok = et["mag"] <= MAG_MAX
    ordre = np.argsort(et["mag"][ok], kind="stable")
    ra, dec, mag = (et[k][ok][ordre] for k in ("ra", "dec", "mag"))
    a = np.round((ra % 360) / 360 * 65536).astype(np.int64) % 65536
    d = np.clip(np.round((dec + 90) / 180 * 65535), 0, 65535).astype(np.int64)
    m = np.clip(np.round((mag + 2) * 25), 0, 255).astype(np.int64)
    # les cinq octets rangés par colonnes : se compresse mieux
    octets = np.concatenate([a >> 8, a & 255, d >> 8, d & 255, m]).astype(np.uint8)
    lignes = []
    for f in json.loads((cc.DONNEES / "constellations.lines.json").read_text())["features"]:
        for ligne in f["geometry"]["coordinates"]:
            lignes.append([round(v * 100) for p in ligne for v in p])
    from PIL import Image
    doux = Image.fromarray((cc.fond_lacte() * 255).astype(np.uint8)).resize((240, 120), Image.BOX)
    b64 = lambda o: base64.b64encode(bytes(o)).decode()
    texte = (CREDIT_ETOILES + f"export const nombre = {len(m)};\nexport const etoiles = '{b64(octets)}';\n"
             f"export const lignes = {json.dumps(lignes, separators=(',', ':'))};\n"
             f"export const lactee = {{ l: 240, h: 120, d: '{b64(np.asarray(doux).tobytes())}' }};\n")
    (SORTIE / "ciel-etoiles.js").write_text(texte, encoding="utf-8")
    return len(m)


def villes():
    import geonamescache
    toutes = list(geonamescache.GeonamesCache(min_city_population=500).get_cities().values())
    par_nom = collections.defaultdict(list)
    for v in toutes:
        par_nom[(v["name"], v["countrycode"])].append(v)

    def ligne(liste, noms=None):
        groupes = collections.defaultdict(list)
        for v, nom in sorted(liste, key=lambda x: -x[0]["population"]):
            groupes[(v["countrycode"], v["timezone"])].append(
                f'{nom.replace(",", " ").replace(";", " ").replace("|", " ")},{b36(round(v["latitude"] * 3600))},{b36(round(v["longitude"] * 3600))},{b36(v["population"] // 1000)}')
        return "\n".join(f"{p}|{f}|" + ";".join(l) for (p, f), l in groupes.items())

    def garde(v):
        p, n = v["countrycode"], v["population"]
        return n >= (2000 if p == "FR" else 500 if p in OUTRE_MER else 15000 if p in PROCHES else 100000)

    base = [(v, v["name"]) for v in toutes if garde(v)]
    manque = []
    for e in EXONYMES.replace("\n", "|").split("|"):
        fr, cible = e.split("=")
        nom, pays = cible.rsplit(",", 1)
        ok = par_nom.get((nom, pays))
        if not ok:
            manque.append(e)
            continue
        base.append((max(ok, key=lambda v: v["population"]), fr))
    if manque:
        raise SystemExit(f"Noms français sans ville : {manque}")
    vus, uniques = set(), []
    for v, nom in base:
        cle = (cc.sans_accent(nom), v["countrycode"], v["latitude"], v["longitude"])
        if cle not in vus:
            vus.add(cle)
            uniques.append((v, nom))
    petites = [(v, v["name"]) for v in toutes if v["countrycode"] == "FR" and not garde(v)]
    for nom, liste in (("ciel-villes.js", uniques), ("ciel-communes.js", petites)):
        (SORTIE / nom).write_text(CREDIT_VILLES + "export default `" + ligne(liste) + "`;\n", encoding="utf-8")
    return len(uniques), len(petites)


def polices():
    from fontTools import subset
    lettres = "U+0020-007E,U+00A0-017F,U+0218-021B,U+2013,U+2014,U+2018-201E,U+2022,U+2026,U+20AC,U+00B7,U+00B0,U+2032,U+2033,U+2661,U+2665,U+2764,U+2605,U+221E"
    for source, nom in (("InstrumentSerif-Italic.ttf", "ciel-serif.woff2"), ("Inter-Medium.otf", "ciel-inter.woff2")):
        subset.main([str(cc.POLICES / source), f"--unicodes={lettres}", "--flavor=woff2", "--layout-features=kern,liga,mark,mkmk,ccmp",
                     f"--output-file={SORTIE / nom}"])


if __name__ == "__main__":
    import gzip
    SORTIE.mkdir(exist_ok=True)
    print("étoiles :", etoiles(), "| villes :", villes())
    polices()
    for f in sorted(SORTIE.iterdir()):
        o = f.read_bytes()
        print(f"  {f.name:20} {len(o) // 1024:4} Ko, {len(gzip.compress(o, 9)) // 1024:4} Ko une fois compressé")
