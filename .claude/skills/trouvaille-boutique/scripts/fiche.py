"""Crée ou met à jour un produit Shopify à partir d'une fiche JSON (photos comprises).

Usage :
    export SHOPIFY_FLAG_STORE=<boutique>.myshopify.com
    source scripts/env.sh                       # proxy du conteneur
    python3 scripts/fiche.py <fiche.json>       # simulation : montre ce qui changerait
    python3 scripts/fiche.py <fiche.json> --appliquer

Fiche JSON (les chemins d'images sont relatifs au dossier de la fiche) :
{
  "handle": "fleur-eternelle-en-briques-sous-cloche-a-construire",
  "titre": "...", "description_html": "...",
  "seo": {"titre": "... (≤ 60)", "description": "... (≤ 155)"},
  "type": "Décoration", "tags": ["cadeau"], "vendeur": "Trouvaille",
  "modele": "carte-du-ciel",              # facultatif : page templates/product.carte-du-ciel.json du thème
  "en_attente": ["Fichier à imprimer"],   # facultatif : valeurs prêtes mais pas en vente (voir mettre_en_attente)
  "option": "Modèle",                     # absent = produit sans variante
                                          # deux options : "options": ["Couleur", "Format"], et dans
                                          # chaque variante "valeurs": ["Brun", "30 × 42 cm"]
                                          # nom changé dans la fiche = choix renommé dans la boutique
  "images": [                             # ordre voulu de la galerie
    {"source": "1-roses-rouges.jpg", "alt": "..."},      # fichier local ou https://
    {"source": "shopify:library-B040", "alt": "..."},    # image déjà sur Shopify (début du nom)
    {"source": "5-cadeau-brun.jpg", "alt": "...", "remplace": "5-cadeau.jpg"},
    {"source": "8-film.mp4", "alt": "...", "apercu": "8-film.jpg"}
  ],                                      # « remplace » : nouvelle version d'une image ; l'ancienne
                                          # est retirée du produit (elle reste dans Contenu → Fichiers)
                                          # vidéo (.mp4, .mov) : « apercu » = image affichée avant la lecture.
                                          # Une vidéo gardée hors du dépôt : export FICHE_MEDIAS=<dossier>.
                                          # Vidéo carrée si les photos sont carrées : une vidéo verticale
                                          # agrandit toute la galerie sur téléphone.
  "variantes": [
    {"valeur": "Roses rouges", "prix": 19.99, "cout": 6.59, "poids_kg": 0.3, "image": "1-roses-rouges.jpg"}
  ]                                       # "numerique": true : fichier envoyé par e-mail, donc sans livraison
}

Règles :
- Création : toujours en BROUILLON, taxes non facturées (franchise de TVA), stock non suivi.
  Le produit n'est pas encore visible dans la boutique en ligne : l'utilisateur l'active
  et coche « Boutique en ligne » dans l'app au lancement.
- Mise à jour : ne change jamais le statut ni le prix barré. Ajoute les variantes qui manquent, et ne retire que celles
  des valeurs « en_attente ».
- Le jeton vient de la session du Shopify CLI (voir admin.py) ; il n'est jamais affiché.
"""
import json, mimetypes, os, re, subprocess, sys, time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import admin  # noqa: E402

APPLIQUER = "--appliquer" in sys.argv


def gql(query, variables=None):
    rep = admin.requete(query, variables)
    if rep.get("http_error") == 401:  # jeton expiré : une commande du CLI le renouvelle
        subprocess.run(["shopify", "theme", "list"], capture_output=True, timeout=180)
        rep = admin.requete(query, variables)
    if rep.get("http_error") or rep.get("errors"):
        raise SystemExit(f"Erreur Shopify : {json.dumps(rep, ensure_ascii=False)[:800]}")
    return rep["data"]


def verifier(resultat, nom):
    erreurs = resultat.get("userErrors") or resultat.get("mediaUserErrors") or []
    if erreurs:
        raise SystemExit(f"{nom} refusé : {json.dumps(erreurs, ensure_ascii=False)}")
    return resultat


def nom_fichier(url):
    return os.path.basename(urllib.parse.urlparse(url or "").path)


def est_video(source):
    return os.path.splitext(source)[1].lower() in (".mp4", ".mov")


def televerser(chemin):
    """Envoie un fichier local à Shopify (staged upload) et renvoie son resourceUrl."""
    taille = os.path.getsize(chemin)
    mime = mimetypes.guess_type(chemin)[0] or "image/jpeg"
    d = gql("""mutation($i: [StagedUploadInput!]!) { stagedUploadsCreate(input: $i) {
              stagedTargets { url resourceUrl parameters { name value } } userErrors { field message } } }""",
            {"i": [{"resource": "VIDEO" if est_video(chemin) else "IMAGE", "filename": os.path.basename(chemin), "mimeType": mime,
                    "httpMethod": "POST", "fileSize": str(taille)}]})
    cible = verifier(d["stagedUploadsCreate"], "stagedUploadsCreate")["stagedTargets"][0]
    commande = ["curl", "-sS", "-f", "-o", "/dev/null", "-w", "%{http_code}"]
    for p in cible["parameters"]:
        commande += ["--form-string", f"{p['name']}={p['value']}"]
    commande += ["-F", f"file=@{chemin};type={mime}", cible["url"]]
    code = subprocess.run(commande, capture_output=True, text=True, timeout=300)
    if code.returncode != 0 or not code.stdout.startswith("2"):
        raise SystemExit(f"Envoi de {chemin} échoué : {code.stdout} {code.stderr[:300]}")
    return cible["resourceUrl"]


def source_shopify(img, dossier):
    """Renvoie l'URL à donner à Shopify (envoie le fichier local si besoin)."""
    src = img["source"]
    if src.startswith("https://"):
        return src
    chemin = os.path.join(dossier, src)
    if not os.path.exists(chemin) and os.environ.get("FICHE_MEDIAS"):
        chemin = os.path.join(os.environ["FICHE_MEDIAS"], src)
    if not os.path.exists(chemin):
        raise SystemExit(f"Fichier introuvable : {chemin}")
    return televerser(chemin) if APPLIQUER else f"(envoi de {src})"


def attendre_medias(pid, nb_min, tours=30):
    for _ in range(tours):
        d = gql("""query($id: ID!) { product(id: $id) { media(first: 50) { nodes { id status mediaErrors { code details } } } } }""", {"id": pid})
        nodes = d["product"]["media"]["nodes"]
        if len(nodes) >= nb_min and all(n["status"] in ("READY", "FAILED") for n in nodes):
            for n in nodes:
                if n["status"] == "FAILED":
                    print("⚠️ Média refusé par Shopify :", n["id"], json.dumps(n["mediaErrors"], ensure_ascii=False))
            return
        time.sleep(3)
    print("⚠️ Shopify prépare encore un média : relancer la commande dans quelques minutes.")


def poser_apercus(medias, fiche, dossier, ids):
    """Image affichée avant la lecture d'une vidéo (sinon Shopify prend la première image du film)."""
    for img in fiche.get("images", []):
        m = trouver_media(medias, img["source"])
        if not (img.get("apercu") and est_video(img["source"]) and m and (m["id"] in ids or "--apercus" in sys.argv)):
            continue
        d = gql("""mutation($f: [FileUpdateInput!]!) { fileUpdate(files: $f) { files { id } userErrors { field message } } }""",
                {"f": [{"id": m["id"], "previewImageSource": source_shopify({"source": img["apercu"]}, dossier)}]})
        verifier(d["fileUpdate"], "fileUpdate (aperçu de la vidéo)")
        print("Aperçu de la vidéo posé :", img["apercu"])


PRODUIT = """query($q: String!) { products(first: 1, query: $q) { nodes {
  id title handle status descriptionHtml productType vendor tags templateSuffix seo { title description }
  options { id name }
  media(first: 50) { nodes { id alt status ... on MediaImage { image { url } } ... on Video { filename } } }
  variants(first: 50) { nodes { id title price taxable
    inventoryItem { tracked requiresShipping unitCost { amount } measurement { weight { value unit } } }
    media(first: 1) { nodes { id } } } } } } }"""


def noms_options(fiche):
    return fiche.get("options") or [fiche.get("option") or "Title"]


def valeurs_de(spec):
    """Valeurs d'une variante, dans l'ordre des options."""
    return spec.get("valeurs") or [spec.get("valeur", "Default Title")]


def mettre_en_attente(fiche):
    """Met de côté les valeurs « en_attente » (un format, une couleur…) : leurs variantes, les images qui ne servent qu'à elles,
    la balise du même nom et les passages <!--valeur-->…<!--/--> des textes. Vider la liste remet tout en vente."""
    attente, variantes = fiche.pop("en_attente", []), fiche.get("variantes", [])
    def garde(v):
        return not set(valeurs_de(v)) & set(attente)
    seules = {v.get("image") for v in variantes if not garde(v)} - {v.get("image") for v in variantes if garde(v)} - {None}
    def texte(t):
        for nom in attente:
            t = re.sub(rf"<!--{re.escape(nom)}-->.*?<!--/-->", "", t, flags=re.S)
        return re.sub(r"<!--.*?-->", "", t, flags=re.S)
    if variantes:
        fiche["variantes"] = [v for v in variantes if garde(v)]
    fiche["images"] = [i for i in fiche.get("images", []) if i["source"] not in seules]
    if fiche.get("tags"):
        fiche["tags"] = [t for t in fiche["tags"] if t.lower() not in {a.lower() for a in attente}]
    if fiche.get("description_html"):
        fiche["description_html"] = texte(fiche["description_html"])
    if (fiche.get("seo") or {}).get("description"):
        fiche["seo"]["description"] = texte(fiche["seo"]["description"])
    return attente, seules


def retirer(p, attente, images):
    """Retire du produit ce qui est « en_attente ». Les images restent dans Contenu → Fichiers."""
    variantes = [v for v in p["variants"]["nodes"] if set(v["title"].split(" / ")) & set(attente)]
    medias = [m for m in (trouver_media(p["media"]["nodes"], i) for i in images) if m]
    if not variantes and not medias:
        return False
    print("En attente, à retirer :", ", ".join(f"« {v['title']} »" for v in variantes) or "aucune variante", "|", len(medias), "image(s)")
    if len(variantes) == len(p["variants"]["nodes"]):
        raise SystemExit("Refusé : il ne resterait aucune variante en vente.")
    if APPLIQUER and variantes:
        d = gql("""mutation($p: ID!, $v: [ID!]!) { productVariantsBulkDelete(productId: $p, variantsIds: $v) {
                   userErrors { field message } } }""", {"p": p["id"], "v": [v["id"] for v in variantes]})
        verifier(d["productVariantsBulkDelete"], "productVariantsBulkDelete")
    if APPLIQUER and medias:
        d = gql("""mutation($f: [FileUpdateInput!]!) { fileUpdate(files: $f) { files { id } userErrors { field message } } }""",
                {"f": [{"id": m["id"], "referencesToRemove": [p["id"]]} for m in medias]})
        verifier(d["fileUpdate"], "fileUpdate (retrait)")
        for _ in range(20):                  # le retrait peut prendre quelques secondes
            if not any(m["id"] in {x["id"] for x in medias} for m in lire_produit(p["handle"])["media"]["nodes"]):
                break
            time.sleep(2)
    return APPLIQUER


def lire_produit(handle):
    nodes = gql(PRODUIT, {"q": f"handle:{handle}"})["products"]["nodes"]
    return nodes[0] if nodes and nodes[0]["handle"] == handle else None


def prefixe_de(source):
    """Début du nom de fichier Shopify d'une source (Shopify peut ajouter un suffixe au nom)."""
    if source.startswith("shopify:"):
        return source[len("shopify:"):]
    return os.path.splitext(nom_fichier(source) if source.startswith("https://") else os.path.basename(source))[0]


def trouver_media(medias, source):
    """Image ou vidéo Shopify correspondant à une source (même nom de fichier, ou préfixe « shopify: »)."""
    prefixe = prefixe_de(source)
    for m in medias:
        if (m.get("filename") or nom_fichier((m.get("image") or {}).get("url"))).startswith(prefixe):
            return m
    return None


def mettre_a_jour(p, fiche, dossier):
    pid = p["id"]
    # 1. Textes
    champs = {"title": fiche.get("titre"), "descriptionHtml": fiche.get("description_html"),
              "productType": fiche.get("type"), "vendor": fiche.get("vendeur"), "tags": fiche.get("tags"),
              "templateSuffix": fiche.get("modele")}
    seo = fiche.get("seo")
    def pareil(k, v):  # Shopify range les balises par ordre alphabétique
        return sorted(v) == sorted(p[k]) if k == "tags" else v == p[k]
    diff = {k: v for k, v in champs.items() if v is not None and not pareil(k, v)}
    if seo and (seo.get("titre") != p["seo"]["title"] or seo.get("description") != p["seo"]["description"]):
        diff["seo"] = {"title": seo.get("titre"), "description": seo.get("description")}
    print("Textes à changer :", ", ".join(diff) or "aucun")
    if diff and APPLIQUER:
        d = gql("""mutation($p: ProductUpdateInput!) { productUpdate(product: $p) { product { id } userErrors { field message } } }""",
                {"p": {"id": pid, **diff}})
        verifier(d["productUpdate"], "productUpdate")

    # 2. Images manquantes
    medias = p["media"]["nodes"]
    nouvelles = []
    for img in fiche.get("images", []):
        if not trouver_media(medias, img["source"]):
            if img["source"].startswith("shopify:"):
                raise SystemExit(f"Image Shopify introuvable : {img['source']}")
            nouvelles.append({"originalSource": source_shopify(img, dossier), "alt": img.get("alt", ""),
                              "mediaContentType": "VIDEO" if est_video(img["source"]) else "IMAGE"})
    print("Images et vidéos à ajouter :", len(nouvelles))
    if nouvelles and APPLIQUER:
        d = gql("""mutation($p: ProductUpdateInput!, $m: [CreateMediaInput!]) { productUpdate(product: $p, media: $m) {
                   product { id } userErrors { field message } } }""", {"p": {"id": pid}, "m": nouvelles})
        verifier(d["productUpdate"], "productUpdate (images)")
        attendre_medias(pid, len(medias) + len(nouvelles), 120 if any(n["mediaContentType"] == "VIDEO" for n in nouvelles) else 30)
    if APPLIQUER:
        avant = {m["id"] for m in medias}
        p = lire_produit(p["handle"])
        medias = p["media"]["nodes"]
        poser_apercus(medias, fiche, dossier, {m["id"] for m in medias} - avant)

    # 2 bis. Anciennes versions remplacées : retirées du produit, gardées dans Contenu → Fichiers
    anciennes = []
    for img in fiche.get("images", []):
        if img.get("remplace"):
            neuf, vieux = prefixe_de(img["source"]), prefixe_de(img["remplace"])
            for m in medias:
                nom = m.get("filename") or nom_fichier((m.get("image") or {}).get("url"))
                if nom.startswith(vieux) and not nom.startswith(neuf) and m["id"] not in anciennes:
                    anciennes.append(m["id"])
    print("Anciennes versions à retirer du produit :", len(anciennes))
    if anciennes and APPLIQUER:
        d = gql("""mutation($f: [FileUpdateInput!]!) { fileUpdate(files: $f) { files { id } userErrors { field message } } }""",
                {"f": [{"id": i, "referencesToRemove": [pid]} for i in anciennes]})
        verifier(d["fileUpdate"], "fileUpdate (retrait)")
        for _ in range(20):                  # le retrait peut prendre quelques secondes
            p = lire_produit(p["handle"])
            medias = p["media"]["nodes"]
            if not any(m["id"] in anciennes for m in medias):
                break
            time.sleep(2)

    # 3. Textes alternatifs
    alts = []
    for img in fiche.get("images", []):
        m = trouver_media(medias, img["source"])
        if m and img.get("alt") and m.get("alt") != img["alt"]:
            alts.append({"id": m["id"], "alt": img["alt"]})
    print("Textes alternatifs à changer :", len(alts))
    if alts and APPLIQUER:
        d = gql("""mutation($f: [FileUpdateInput!]!) { fileUpdate(files: $f) { files { id } userErrors { field message } } }""",
                {"f": alts})
        verifier(d["fileUpdate"], "fileUpdate")

    # 4. Ordre de la galerie
    voulu = [trouver_media(medias, img["source"]) for img in fiche.get("images", [])]
    voulu = [m["id"] for m in voulu if m]
    restants = [m["id"] for m in medias if m["id"] not in voulu]
    ordre = voulu + restants
    actuel = [m["id"] for m in medias]
    if ordre != actuel:
        print("Ordre de la galerie : à changer")
        if APPLIQUER:
            moves = [{"id": mid, "newPosition": str(i)} for i, mid in enumerate(ordre)]
            d = gql("""mutation($id: ID!, $m: [MoveInput!]!) { productReorderMedia(id: $id, moves: $m) {
                       job { id } mediaUserErrors { field message } } }""", {"id": pid, "m": moves})
            job = verifier(d["productReorderMedia"], "productReorderMedia")["job"]
            for _ in range(20):
                if not job or gql("""query($id: ID!) { job(id: $id) { done } }""", {"id": job["id"]})["job"]["done"]:
                    break
                time.sleep(2)
    else:
        print("Ordre de la galerie : déjà bon")

    # 5. Variantes (prix, coût, poids, image)
    renommer_options(p, fiche)
    par_titre = {v["title"]: v for v in p["variants"]["nodes"]}
    if fiche.get("variantes") and ajouter_variantes(pid, par_titre, fiche):
        par_titre = {v["title"]: v for v in lire_produit(fiche["handle"])["variants"]["nodes"]}
    maj = []
    for spec in fiche.get("variantes", []):
        nom = " / ".join(valeurs_de(spec))   # Shopify nomme ainsi une variante à deux options
        v = par_titre.get(nom)
        if not v and not APPLIQUER:
            continue                         # simulation : elle sera créée avec tout ce qu'il faut
        if not v:
            raise SystemExit(f"Variante introuvable : {nom}")
        entree, item = {"id": v["id"]}, {}
        if "prix" in spec and float(v["price"]) != float(spec["prix"]):
            entree["price"] = f"{spec['prix']:.2f}"
        if "cout" in spec and float((v["inventoryItem"]["unitCost"] or {}).get("amount", -1)) != float(spec["cout"]):
            item["cost"] = f"{spec['cout']:.2f}"
        poids = (v["inventoryItem"]["measurement"] or {}).get("weight") or {}
        if "poids_kg" in spec and not (poids.get("unit") == "KILOGRAMS" and float(poids.get("value", -1)) == float(spec["poids_kg"])):
            item["measurement"] = {"weight": {"value": spec["poids_kg"], "unit": "KILOGRAMS"}}
        if v["inventoryItem"]["requiresShipping"] == bool(spec.get("numerique")):
            item["requiresShipping"] = not spec.get("numerique")
        if item:
            entree["inventoryItem"] = item
        if spec.get("image"):
            m = trouver_media(medias, spec["image"])
            lie = (v["media"]["nodes"] or [{}])[0].get("id")
            if m and m["id"] != lie:
                entree["mediaId"] = m["id"]
        if len(entree) > 1:
            maj.append(entree)
            print(f"Variante « {v['title']} » : {', '.join(k for k in entree if k != 'id')}"
                  + (f" ({', '.join(item)})" if item else ""))
    if not maj:
        print("Variantes : rien à changer")
    if maj and APPLIQUER:
        d = gql("""mutation($pid: ID!, $v: [ProductVariantsBulkInput!]!) { productVariantsBulkUpdate(productId: $pid, variants: $v) {
                   productVariants { id } userErrors { field message } } }""", {"pid": pid, "v": maj})
        verifier(d["productVariantsBulkUpdate"], "productVariantsBulkUpdate")


def variante_shopify(spec, options):
    """Une variante de la fiche, comme Shopify l'attend : jamais taxée, stock non suivi, sans livraison si « numerique »."""
    v = {"optionValues": [{"optionName": o, "name": x} for o, x in zip(options, valeurs_de(spec))], "taxable": False,
         "inventoryItem": {"tracked": False}}
    if "prix" in spec:
        v["price"] = f"{spec['prix']:.2f}"
    if "cout" in spec:
        v["inventoryItem"]["cost"] = f"{spec['cout']:.2f}"
    if spec.get("numerique"):
        v["inventoryItem"]["requiresShipping"] = False
    if "poids_kg" in spec:
        v["inventoryItem"]["measurement"] = {"weight": {"value": spec["poids_kg"], "unit": "KILOGRAMS"}}
    return v


def renommer_options(p, fiche):
    """Un choix qui a changé de nom dans la fiche (Taille → Format) est renommé dans la boutique ; ses valeurs restent."""
    noms, actuels = noms_options(fiche), p["options"]
    if "Title" in noms or actuels[0]["name"] == "Title" or len(noms) != len(actuels):
        return
    for nom, o in zip(noms, actuels):
        if nom != o["name"]:
            print(f"Choix à renommer : « {o['name']} » devient « {nom} »")
            if APPLIQUER:
                d = gql("""mutation($p: ID!, $o: OptionUpdateInput!) { productOptionUpdate(productId: $p, option: $o,
                           variantStrategy: LEAVE_AS_IS) { userErrors { field message } } }""", {"p": p["id"], "o": {"id": o["id"], "name": nom}})
                verifier(d["productOptionUpdate"], "productOptionUpdate")


def ajouter_variantes(pid, par_titre, fiche):
    """Ajoute les variantes de la fiche qui manquent dans la boutique (un lot, une taille…). N'en retire aucune."""
    options, specs = noms_options(fiche), fiche["variantes"]
    premiere = " / ".join(valeurs_de(specs[0]))
    if options != ["Title"] and list(par_titre) == ["Default Title"]:
        # Produit sans choix : sa variante unique devient la première de la fiche
        print(f"Nouveau choix « {' / '.join(options)} » : la variante actuelle devient « {premiere} »")
        if APPLIQUER:
            d = gql("""mutation($pid: ID!, $o: [OptionCreateInput!]!) { productOptionsCreate(productId: $pid, options: $o,
                       variantStrategy: LEAVE_AS_IS) { userErrors { field message code } } }""",
                    {"pid": pid, "o": [{"name": o, "values": [{"name": x}]} for o, x in zip(options, valeurs_de(specs[0]))]})
            verifier(d["productOptionsCreate"], "productOptionsCreate")
        par_titre = {premiere: None}
    neuves = [v for v in specs if " / ".join(valeurs_de(v)) not in par_titre]
    if not neuves:
        return list(par_titre) == [premiere] and par_titre[premiere] is None
    print("Variantes ajoutées : " + ", ".join(f"« {' / '.join(valeurs_de(v))} » à {v.get('prix', 0):.2f} €" for v in neuves))
    if APPLIQUER:
        d = gql("""mutation($pid: ID!, $v: [ProductVariantsBulkInput!]!) { productVariantsBulkCreate(productId: $pid,
                   variants: $v) { productVariants { id title } userErrors { field message } } }""",
                {"pid": pid, "v": [variante_shopify(v, options) for v in neuves]})
        verifier(d["productVariantsBulkCreate"], "productVariantsBulkCreate")
    return True


def creer(fiche, dossier):
    options = noms_options(fiche)
    variantes = fiche.get("variantes") or [{"valeur": "Default Title"}]
    if any(len(valeurs_de(v)) != len(options) for v in variantes):
        raise SystemExit(f"Chaque variante doit avoir {len(options)} valeur(s) : {', '.join(options)}.")
    files = []
    for img in fiche.get("images", []):
        files.append({"originalSource": source_shopify(img, dossier), "alt": img.get("alt", ""),
                      "contentType": "VIDEO" if est_video(img["source"]) else "IMAGE"})
    def fichier_variante(spec):
        if not spec.get("image"):
            return None
        for img, f in zip(fiche.get("images", []), files):
            if img["source"] == spec["image"]:
                return {"originalSource": f["originalSource"], "alt": f["alt"], "contentType": "IMAGE"}
        return None
    entree = {
        "title": fiche["titre"], "handle": fiche.get("handle"), "descriptionHtml": fiche.get("description_html", ""),
        "productType": fiche.get("type", ""), "vendor": fiche.get("vendeur", "Trouvaille"),
        "tags": fiche.get("tags", []), "status": "DRAFT",
        "productOptions": [{"name": o, "values": [{"name": x} for x in dict.fromkeys(valeurs_de(v)[i] for v in variantes)]}
                           for i, o in enumerate(options)],
        "files": files,
        "variants": [],
    }
    if fiche.get("modele"):
        entree["templateSuffix"] = fiche["modele"]
    if fiche.get("seo"):
        entree["seo"] = {"title": fiche["seo"].get("titre"), "description": fiche["seo"].get("description")}
    for spec in variantes:
        v = variante_shopify(spec, options)
        f = fichier_variante(spec)
        if f:
            v["file"] = f
        entree["variants"].append(v)
    print(f"Création en brouillon : « {fiche['titre']} », {len(files)} image(s), {len(entree['variants'])} variante(s)")
    if not APPLIQUER:
        return
    d = gql("""mutation($i: ProductSetInput!) { productSet(synchronous: true, input: $i) {
               product { id handle } userErrors { field message code } } }""", {"i": entree})
    neuf = verifier(d["productSet"], "productSet")["product"]
    print("Créé :", neuf)
    if any(img.get("apercu") for img in fiche.get("images", [])):
        attendre_medias(neuf["id"], len(files), 120)
        medias = lire_produit(neuf["handle"])["media"]["nodes"]
        poser_apercus(medias, fiche, dossier, {m["id"] for m in medias})


def main():
    chemins = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(chemins) != 1:
        raise SystemExit(__doc__)
    fiche = json.load(open(chemins[0], encoding="utf-8"))
    dossier = os.path.dirname(os.path.abspath(chemins[0]))
    attente, images_en_attente = mettre_en_attente(fiche)
    seo = fiche.get("seo") or {}
    if len(seo.get("titre") or "") > 60 or len(seo.get("description") or "") > 155:
        raise SystemExit("SEO trop long : titre ≤ 60 caractères, description ≤ 155.")
    if len(fiche.get("titre", "")) > 70:
        raise SystemExit("Titre trop long (≤ 70 caractères).")
    p = lire_produit(fiche["handle"]) if fiche.get("handle") else None
    print(("MISE À JOUR" if p else "CRÉATION") + (" (appliquée)" if APPLIQUER else " (simulation, rien n'est modifié)"))
    if p:
        if retirer(p, attente, images_en_attente):
            p = lire_produit(fiche["handle"])
        mettre_a_jour(p, fiche, dossier)
    else:
        creer(fiche, dossier)
    if not APPLIQUER:
        print("→ Relancer avec --appliquer pour écrire dans la boutique.")


if __name__ == "__main__":
    main()
