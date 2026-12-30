"""Optimise une copie du thème Horizon de Trouvaille (uniquement des réglages JSON + 2 textes du panier).

Couleurs de la marque depuis le 21/12/2026 : brun, crème et bleu bébé (étape 8).

Usage : python3 optimiser.py <dossier-theme-source> <dossier-theme-cible>
Le dossier cible est recréé à partir de la source à chaque lancement (résultat reproductible).
Tous les textes sont vrais et alignés sur les politiques de la boutique :
livraison suivie offerte en France métropolitaine, expédition 1 à 3 jours ouvrés,
livraison 7 à 15 jours ouvrés, rétractation 14 jours (retour à la charge du client
sauf article défectueux / non conforme). Aucun faux avis, faux stock, faux minuteur.
"""
import copy, json, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sjson import lire, ecrire

ICI = os.path.dirname(os.path.abspath(__file__))
SRC, DST = sys.argv[1], sys.argv[2]
shutil.rmtree(DST, ignore_errors=True)
shutil.copytree(SRC, DST)
os.chdir(DST)

# ---------------------------------------------------------------- textes communs
LIVRAISON_COURT = "Livraison suivie offerte"
LIVRAISON_DETAIL = ("Expédition sous 1 à 3 jours ouvrés, puis livraison en 7 à 15 jours ouvrés "
                    "en France métropolitaine. Numéro de suivi envoyé par e-mail.")
PAIEMENT_COURT = "Paiement sécurisé"
PAIEMENT_DETAIL = "Paiement chiffré et géré par Shopify : nous n'avons jamais accès à vos données bancaires."
RETOUR_COURT = "14 jours pour changer d'avis"
RETOUR_DETAIL = ("Vous avez 14 jours après réception pour changer d'avis. Les frais de retour sont à votre "
                 "charge, sauf si l'article est défectueux, abîmé ou ne correspond pas à votre commande.")

FAQ = [
    ("Quand vais-je recevoir ma commande ?",
     "<p>Votre commande est préparée sous 1 à 3 jours ouvrés, puis livrée en 7 à 15 jours ouvrés en moyenne "
     "en France métropolitaine. Dès l'expédition, vous recevez un e-mail avec votre numéro de suivi.</p>"),
    ("La livraison est-elle payante ?",
     "<p>Non : la livraison suivie est offerte sur toutes les commandes, sans minimum d'achat.</p>"),
    ("Puis-je retourner un article ?",
     "<p>" + RETOUR_DETAIL + " Un article personnalisé, fabriqué avec vos informations, n'est pas repris "
     "pour un simple changement d'avis : c'est toujours précisé sur sa page.</p>"),
    ("Le paiement est-il sécurisé ?",
     "<p>" + PAIEMENT_DETAIL + "</p>"),
    ("Mon colis est en retard ou abîmé, que faire ?",
     "<p>Écrivez-nous avec votre numéro de commande (et une photo si l'article est abîmé). "
     "Si votre commande n'est pas arrivée dans le délai annoncé, ou si elle arrive abîmée, "
     "nous vous renvoyons l'article ou nous vous remboursons.</p>"),
]


# ---------------------------------------------------------------- briques
def texte(html, preset="rte", align="left", largeur="100%", couleur=""):
    return {"type": "text", "name": "t:names.text", "settings": {
        "text": html, "width": largeur, "max_width": "normal", "alignment": align,
        "type_preset": preset, "font": "var(--font-body--family)", "font_size": "",
        "line_height": "normal", "letter_spacing": "normal", "case": "none", "wrap": "pretty",
        "text_color": couleur, "background": False, "background_color": "#00000026", "corner_radius": 0,
        "padding-block-start": 0, "padding-block-end": 0, "padding-inline-start": 0, "padding-inline-end": 0},
        "blocks": {}}


def icone(nom, largeur):
    return {"type": "icon", "name": "t:names.icon",
            "settings": {"icon": nom, "width": largeur, "link": "", "open_in_new_tab": False}, "blocks": {}}


def groupe(enfants, direction="column", gap=12, centre=False, vertical_mobile=False):
    """enfants : liste de (id, bloc)."""
    return {"type": "group", "name": "t:names.group", "settings": {
        "content_direction": direction, "vertical_on_mobile": vertical_mobile,
        "horizontal_alignment": "flex-start", "vertical_alignment": "center", "align_baseline": False,
        "horizontal_alignment_flex_direction_column": "center" if centre else "flex-start",
        "vertical_alignment_flex_direction_column": "center", "gap": gap,
        "width": "fill", "custom_width": 100, "width_mobile": "fill", "custom_width_mobile": 100,
        "height": "fit", "custom_height": 100, "background_media": "none", "background_color": "",
        "border": "none", "border_width": 1, "border_opacity": 100, "border_color": "", "border_radius": 0,
        "padding-block-start": 0, "padding-block-end": 0, "padding-inline-start": 0, "padding-inline-end": 0},
        "blocks": {i: b for i, b in enfants}, "block_order": [i for i, _ in enfants]}


def accordeon(lignes, prefixe, preset_titres="h5"):
    """lignes : liste de (titre, html, icone)."""
    blocs = {}
    for n, (titre, html, ic) in enumerate(lignes, 1):
        rid = f"{prefixe}_{n}"
        blocs[rid] = {"type": "_accordion-row", "name": "t:names.accordion_row",
                      "settings": {"heading": titre, "open_by_default": False, "icon": ic, "width": 20},
                      "blocks": {f"{rid}_texte": texte(html)}, "block_order": [f"{rid}_texte"]}
    return {"type": "accordion", "name": "t:names.accordion", "settings": {
        "icon": "caret", "dividers": True, "type_preset": preset_titres, "border": "none",
        "border_width": 1, "border_opacity": 100, "border_radius": 0,
        "padding-block-start": 0, "padding-block-end": 0, "padding-inline-start": 0, "padding-inline-end": 0},
        "blocks": blocs, "block_order": list(blocs)}


def remplacer(chemin, valeurs):
    """valeurs : {(chemin, de, clés): nouvelle valeur} ; vérifie que l'ancienne valeur existe."""
    entete, d = lire(chemin)
    for cles, nouvelle in valeurs.items():
        o = d
        for c in cles[:-1]:
            o = o[c]
        assert cles[-1] in o, (chemin, cles)
        o[cles[-1]] = nouvelle
    ecrire(chemin, entete, d)
    return d


S, B = "sections", "blocks"

# ---------------------------------------------------------------- 1. en-tête
entete, d = lire("sections/header-group.json")
ann = d[S]["header_announcements_9jGBFp"]
modele = ann[B]["announcement_BxgCk9"]
modele["settings"]["text"] = "Livraison suivie offerte en France 🚚"
deuxieme = copy.deepcopy(modele)
# Un article personnalisé (carte du ciel) n'a pas de droit de rétractation : ne rien promettre de trop ici.
deuxieme["settings"]["text"] = "Retours sous 14 jours (hors articles personnalisés)"
ann[B]["annonce_retours"] = deuxieme
ann["block_order"] = ["announcement_BxgCk9", "annonce_retours"]
hs = d[S]["header_section"]["settings"]
hs["show_country"] = False      # boutique 100 % France
hs["show_language"] = False     # boutique 100 % français
ecrire("sections/header-group.json", entete, d)

# ---------------------------------------------------------------- 2. pied de page
remplacer("sections/footer-group.json", {
    (S, "footer_m9NzUG", B, "group_H6VpwJ", B, "text_LWt8Pz", "settings", "text"):
        "<h2>Nouveautés et idées cadeaux</h2>",
    (S, "footer_m9NzUG", B, "group_H6VpwJ", B, "text_f9CFLH", "settings", "text"):
        "<p>Inscrivez-vous pour découvrir nos nouvelles trouvailles en avant-première. "
        "Désinscription en un clic.</p>",
    (S, "footer_m9NzUG", B, "email_signup_crihX7", "settings", "label"): "S'inscrire",
    (S, "footer_utilities_jLGE8U", B, "footer_copyright_jweRK8", "settings", "show_powered_by"): False,
    # Liens génériques (accueil de Facebook, etc.) retirés : à remettre avec les vrais comptes Trouvaille.
    **{(S, "footer_utilities_jLGE8U", B, "social_links_Ew63Kq", "settings", k): ""
       for k in ("facebook_url", "instagram_url", "youtube_url", "tiktok_url", "twitter_url")},
})

# ---------------------------------------------------------------- 3. accueil
entete, d = lire("templates/index.json")
hero = d[S]["hero_jVaWmY"]
hero[B]["text_YLPk4p"]["settings"]["text"] = "<h1>Les petites trouvailles qui changent le quotidien</h1>"
sous_titre = texte("<p>Idées cadeaux et déco originales · Livraison suivie offerte</p>",
                   preset="paragraph", largeur="fit-content",
                   couleur="{{ settings.color_palette.background }}")
hero[B]["hero_sous_titre"] = sous_titre
hero["block_order"] = ["text_YLPk4p", "hero_sous_titre", "button_H9gpTf"]

pl = d[S]["product_list_fa6P9H"][B]["static-header"][B]
pl["product_list_text_YFtzcL"]["settings"]["text"] = "<h2>Nos trouvailles</h2>"
pl["product_list_button_MWeP9V"]["settings"]["label"] = "Tout voir"

# Bandeau de réassurance (modèle « Icônes avec texte » du thème)
preset = json.load(open(os.path.join(ICI, "..", "references", "presets", "preset-icons_with_text.json")))
reassurance = {"type": "section", "name": "Réassurance", "settings": dict(preset["settings"]),
               "blocks": {}, "block_order": []}
reassurance["settings"].update({"padding-block-start": 40, "padding-block-end": 40})
for gid, ic, titre, detail in [
        ("reassurance_livraison", "truck", LIVRAISON_COURT, LIVRAISON_DETAIL),
        ("reassurance_paiement", "lock", PAIEMENT_COURT, PAIEMENT_DETAIL),
        ("reassurance_retours", "return", RETOUR_COURT,
         "Rétractation possible sous 14 jours après réception, hors articles personnalisés "
         "(voir nos conditions).")]:
    g = copy.deepcopy(preset["blocks"]["group_1"])
    g["blocks"]["icon"]["settings"]["icon"] = ic
    g["blocks"]["group"]["blocks"]["heading"]["settings"]["text"] = f"<h3>{titre}</h3>"
    g["blocks"]["group"]["blocks"]["heading"]["settings"]["type_preset"] = "h4"
    g["blocks"]["group"]["blocks"]["text"]["settings"]["text"] = f"<p>{detail}</p>"
    # identifiants uniques dans la section
    g["blocks"] = {f"{gid}_icone": g["blocks"]["icon"], f"{gid}_textes": g["blocks"]["group"]}
    g["block_order"] = [f"{gid}_icone", f"{gid}_textes"]
    t = g["blocks"][f"{gid}_textes"]
    t["blocks"] = {f"{gid}_titre": t["blocks"]["heading"], f"{gid}_detail": t["blocks"]["text"]}
    t["block_order"] = [f"{gid}_titre", f"{gid}_detail"]
    reassurance["blocks"][gid] = g
    reassurance["block_order"].append(gid)
d[S]["reassurance_accueil"] = reassurance

# FAQ (modèle « FAQ » du thème)
faq_preset = json.load(open(os.path.join(ICI, "..", "references", "presets", "preset-faq_section.json")))
faq = {"type": "section", "name": "Questions fréquentes", "settings": dict(faq_preset["settings"]),
       "blocks": {}, "block_order": ["faq_titre", "faq_questions"]}
faq["blocks"]["faq_titre"] = texte("<h2>Questions fréquentes</h2>", preset="h3")
faq["blocks"]["faq_questions"] = accordeon([(q, r, "none") for q, r in FAQ], "faq_q")
d[S]["faq_accueil"] = faq

d["order"] = ["hero_jVaWmY", "product_list_fa6P9H", "reassurance_accueil", "faq_accueil"]
ecrire("templates/index.json", entete, d)

# ---------------------------------------------------------------- 4. fiche produit
entete, d = lire("templates/product.json")
main = d[S]["main"]
main[B]["disclosures_g9mWze"]["settings"]["heading"] = "Informations de sécurité"
det = main[B]["product-details"]


def ligne(lid, ic, html):
    return (lid, groupe([(f"{lid}_icone", icone(ic, 20)),
                         (f"{lid}_texte", texte(html, preset="paragraph", largeur="fit-content"))],
                        direction="row", gap=10))


det[B]["reassurance_produit"] = groupe([
    ligne("ligne_livraison", "truck",
          "<p><strong>Livraison suivie offerte</strong> · expédiée sous 1 à 3 jours ouvrés, "
          "livrée en 7 à 15 jours ouvrés</p>"),
    ligne("ligne_paiement", "lock", "<p><strong>Paiement sécurisé</strong> et chiffré</p>"),
    ligne("ligne_retours", "return", "<p><strong>14 jours</strong> pour changer d'avis</p>"),
], gap=8)
det[B]["icones_paiement"] = {"type": "payment-icons", "name": "t:names.payment_icons", "settings": {
    "horizontal_alignment": "flex-start", "gap": 10, "padding-block-start": 0, "padding-block-end": 0,
    "padding-inline-start": 0, "padding-inline-end": 0}, "blocks": {}}
det[B]["infos_produit"] = accordeon([
    ("Livraison", "<p>" + LIVRAISON_DETAIL + " La livraison est offerte, sans minimum d'achat.</p>", "truck"),
    ("Retours et remboursement", "<p>" + RETOUR_DETAIL + " Remboursement au plus tard 14 jours après "
     "votre demande, avec le même moyen de paiement.</p>", "return"),
    ("Paiement sécurisé", "<p>" + PAIEMENT_DETAIL + "</p>", "lock"),
    ("Une question ?", "<p>Écrivez-nous depuis la page Contact, dans le menu en haut du site : "
     "nous vous répondons avec plaisir.</p>", "chat_bubble"),
], "info_produit", preset_titres="h6")
# Notice européenne obligatoire : fichiers à copier d'abord depuis boutique/garantie-legale/ (assets et blocks).
if os.path.exists("blocks/garantie-legale.liquid"):
    infos = det[B]["infos_produit"]
    ligne_garantie = copy.deepcopy(infos["blocks"]["info_produit_1"])
    ligne_garantie["settings"].update({"heading": "Vos droits de garantie légale", "icon": "check_box"})
    ligne_garantie["blocks"] = {"info_garantie_notice": {"type": "garantie-legale", "settings": {}, "blocks": {}}}
    ligne_garantie["block_order"] = ["info_garantie_notice"]
    infos["blocks"]["info_garantie"] = ligne_garantie
    infos["block_order"].insert(2, "info_garantie")
ordre = det["block_order"]
# Relançable sur un thème déjà optimisé : on retire d'abord ce que ce script ajoute.
ordre[:] = [x for x in ordre if x not in ("reassurance_produit", "icones_paiement", "infos_produit")]
i = ordre.index("buy_buttons_eYQEYi") + 1
ordre[i:i] = ["reassurance_produit", "icones_paiement"]
ordre.insert(ordre.index("text_aEtTtq") + 1, "infos_produit")

reco = d[S]["product_recommendations_qggXJq"]
reco[B]["text_cbcgyb"]["settings"]["text"] = "<h3>Vous aimerez aussi</h3>"
ecrire("templates/product.json", entete, d)

# ---------------------------------------------------------------- 5. panier, 404, contact, page d'attente
remplacer("templates/cart.json", {
    (S, "cart-section", B, "cart-page-title", "settings", "title"): "Panier",
    (S, "product_list_NNFgcy", B, "static-header", B, "product_list_text_fifeh4", "settings", "text"):
        "<h3>Vous aimerez aussi</h3>",
    (S, "product_list_NNFgcy", B, "static-header", B, "product_list_button_eibbma", "settings", "label"):
        "Tout voir",
})
remplacer("templates/404.json", {
    (S, "main", B, "text_GqmVFf", "settings", "text"): "<h1>Page introuvable</h1>",
    (S, "main", B, "text_Ua9XAW", "settings", "text"):
        "<p>Le lien est peut-être incorrect, ou la page a été supprimée.</p>",
    (S, "main", B, "button_PAQMwR", "settings", "label"): "Continuer mes achats",
    (S, "product_list_iA96Tq", B, "static-header", B, "text_WJEa9Q", "settings", "text"):
        "<p>Découvrez nos trouvailles</p>",
})
remplacer("templates/page.contact.json", {
    (S, "form", B, "contact_form_UwiCkQ", B, "submit-button", "settings", "label"): "Envoyer",
})
remplacer("templates/password.json", {
    (S, "main", B, "text", "settings", "text"): "<h1>Ouverture très bientôt 🎁</h1>",
    (S, "main", B, "text-2", "settings", "text"):
        "<p>Des idées cadeaux et déco originales, livrées chez vous avec suivi. "
        "Laissez votre e-mail pour être prévenu(e) de l'ouverture.</p>",
    (S, "main", B, "email-signup", "settings", "label"): "Me prévenir",
})

# ---------------------------------------------------------------- 6. texte du panier (livraison offerte)
entete, fr = lire("locales/fr.json")
NOUVEAUX = {
    "taxes_included_shipping_at_checkout_with_policy_html":
        "Taxes incluses. <a href=\"{{ link }}\">Livraison suivie offerte</a>. Réductions calculées à l’étape du paiement.",
    "taxes_included_shipping_at_checkout_without_policy":
        "Taxes incluses. Livraison suivie offerte. Réductions calculées à l’étape du paiement.",
}
trouves = []


def maj(o, chemin=""):
    for k, v in o.items():
        if isinstance(v, dict):
            maj(v, chemin + k + ".")
        elif k in NOUVEAUX:
            o[k] = NOUVEAUX[k]
            trouves.append(chemin + k)


maj(fr)
assert len(trouves) >= 2, trouves
ecrire("locales/fr.json", entete, fr)
print("Textes du panier modifiés :", trouves)

# ---------------------------------------------------------------- 7. animations d'Horizon
# Réglages par défaut de Shopify, coupés dans le thème d'origine : la page change en fondu,
# la photo de la carte produit s'agrandit jusqu'à la fiche, le bouton d'ajout au panier
# s'anime (coche + photo qui vole vers le panier), et la carte zoome un peu au survol de la
# souris (ordinateur seulement). Tout est coupé pour qui a réglé son téléphone sur
# « réduire les animations ».
entete, d = lire("config/settings_data.json")
d["current"].update({"page_transition_enabled": True, "transition_to_main_product": True,
                     "add_to_cart_animation": True, "card_hover_effect": "subtle-zoom",
                     # Bouton « Choisir » au survol des cartes (ordinateur) : sa fenêtre cache les cases à
                     # remplir de la carte du ciel, et le client ne peut plus rien ajouter au panier.
                     "quick_add": False})
ecrire("config/settings_data.json", entete, d)

# ---------------------------------------------------------------- 8. couleurs et logo (21/12/2026)
# Charte : brun chocolat, crème, sable, et le bleu bébé comme SEULE couleur vive, réservée aux
# boutons d'achat (texte brun dessus : le blanc sur ce bleu est illisible). Contrastes : brun sur
# crème ≈ 12,6:1 ; brun sur bleu bébé ≈ 7,9:1. Le bleu n'est jamais du texte sur fond clair.
# Logo et icône d'onglet envoyés avec scripts/fichier.py (Contenu → Fichiers de Shopify).
BRUN, BRUN_CLAIR, CREME, SABLE, BLEU, BORDURE = "#3B2418", "#6B4F3A", "#F6EEE3", "#EADDCB", "#9CC4E8", "#E3D5C3"
entete, d = lire("config/settings_data.json")
c = d["current"]
c["color_palette"] = {"background": CREME, "foreground": BRUN, "color1": BRUN_CLAIR,
                      "color2": BORDURE, "color3": BLEU}
c.update({
    "palette_primary_button_background": BLEU, "palette_primary_button_text": BRUN,
    "palette_primary_button_border": BLEU,
    # modèle choisi : fond sable + contour brun (pas un gros pavé brun qui ferait concurrence au bouton)
    "palette_selected_variant_background": SABLE, "palette_selected_variant_text": BRUN,
    "palette_selected_variant_border": BRUN, "variant_button_border_width": 2,
    "badge_sold_out_background_color": SABLE,
    "logo": "shopify://shop_images/trouvaille-logo-brun.png",
    "favicon": "shopify://shop_images/trouvaille-carre-brun.png",
})
ecrire("config/settings_data.json", entete, d)

entete, d = lire("sections/header-group.json")
ann = d[S]["header_announcements_9jGBFp"]
ann["settings"]["background_color"] = BRUN                # bandeau du haut brun, texte crème
for b in ann[B].values():
    b["settings"]["text_color"] = CREME
ecrire("sections/header-group.json", entete, d)

remplacer("sections/footer-group.json", {                 # pied de page sur fond sable
    (S, "footer_m9NzUG", "settings", "background_color"): SABLE,
    (S, "footer_utilities_jLGE8U", "settings", "background_color"): SABLE,
})

# Accueil : la bannière est une image (couleurs figées) ; nouvelle version claire en sable
# (boutique/marque/banniere.html), titre brun sans voile sombre, bouton « Découvrir » en bleu bébé.
H, TXT = "hero_jVaWmY", "{{ settings.color_palette.foreground }}"
remplacer("templates/index.json", {
    (S, H, "settings", "image_1"): "shopify://shop_images/banniere-trouvaille-brun.png",
    (S, H, "settings", "toggle_overlay"): False,
    (S, H, B, "text_YLPk4p", "settings", "text_color"): TXT,
    (S, H, B, "hero_sous_titre", "settings", "text_color"): TXT,
    (S, H, B, "button_H9gpTf", "settings", "style_class"): "button",
})
print("Optimisation appliquée dans", DST)
