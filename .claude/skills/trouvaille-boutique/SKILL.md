---
name: trouvaille-boutique
description: Se connecter à la boutique Shopify Trouvaille (thème Horizon) et la modifier sans risque avec le Shopify CLI. Couvre la connexion par lien et code (jamais de mot de passe), le thème (textes en français, bandeau, réassurance, FAQ, fiche produit, panier, pied de page, page d'attente, contrôle, copie non publiée, aperçu iPhone, publication après accord) et les produits (créer ou mettre à jour une fiche en brouillon avec photos, prix, coût, SEO, et importer les meilleurs produits trouvés par le bot AliExpress). Utiliser dès que l'utilisateur demande de connecter, modifier, personnaliser, optimiser ou vérifier sa boutique Shopify, son thème, ses pages, son panier, ou d'ajouter, importer, remplir ou corriger des produits dans Shopify (« mets les meilleurs produits », « je te laisse mettre titre, description, photos »), même s'il ne dit pas « thème », « CLI » ni « API ».
---

# Trouvaille : modifier la boutique Shopify

L'utilisateur est débutant et sur iPhone. Réponses courtes en français, une étape à la fois, boutons en **gras**.

## Règles

- **Jamais de mot de passe ni de code secret par message.** La connexion se fait par lien et code (device login) : l'utilisateur valide lui-même sur le site de Shopify.
- **Toujours travailler sur une copie non publiée.** Ne publier qu'après un « oui » explicite de l'utilisateur. L'ancien thème reste dans la bibliothèque, ce qui permet de revenir en arrière.
- **Ne jamais écrire l'adresse `.myshopify.com` dans ce dépôt (public).** Elle figure dans les hôtes autorisés de l'environnement (outil get_environment). Sinon, la demander : Shopify → **Paramètres** → **Domaines**.
- **Uniquement des textes vrais**, alignés sur les politiques de la boutique (`boutique/pages/`) et sur `trouvaille-ventes/references/legal.md` :
  - pas de faux avis ;
  - pas de faux stock ;
  - pas de minuteur ;
  - pas de « +X clients ».

## Réseau

Hôtes nécessaires :
- `accounts.shopify.com` ;
- `<boutique>.myshopify.com` ;
- `cdn.shopify.com`.

S'ils sont bloqués, utiliser get_environment puis update_environment.

Le CLI n'utilise pas le proxy du conteneur tout seul. Avant chaque commande :
```bash
export SHOPIFY_FLAG_STORE=<boutique>.myshopify.com
source .claude/skills/trouvaille-boutique/scripts/env.sh
```

## Étapes

1. **Installer le CLI** si `shopify version` échoue : `npm install -g @shopify/cli@latest`.
2. **Connexion.** Lancer en arrière-plan `shopify theme list > login.log 2>&1`, puis lire `login.log` : il contient un lien `accounts.shopify.com/activate-with-code…` et un code. Envoyer les deux à l'utilisateur, avec le bouton **Confirmer**. La commande se termine seule quand il a validé, et la session dure environ 2 heures (le CLI la renouvelle).
3. **Télécharger le thème publié.** Créer le dossier avant, sinon le CLI refuse :
   ```bash
   mkdir -p theme-live && shopify theme pull --theme <ID live> --path theme-live
   ```
   Travailler dans le dossier scratchpad : le code du thème appartient à Shopify et ne va pas dans le dépôt public.
4. **Analyser.**
   - Structure des pages : `python3 scripts/sjson.py theme-live/templates/*.json theme-live/sections/*-group.json`
   - Options d'un bloc ou d'une section : `python3 scripts/schema.py theme-live/blocks/<bloc>.liquid`
   - Lire aussi `theme-live/AGENTS.md`, le guide technique du thème.
5. **Modifier par script, jamais à la main.** Le modèle complet est `scripts/optimiser.py`, appliqué le 16/12/2026. Il recrée la copie depuis le thème d'origine à chaque lancement.
   - Ne changer que les réglages JSON : `templates/*.json`, `sections/*-group.json`, `config/settings_data.json`.
   - Si besoin, changer aussi des textes de `locales/fr.json`.
   - Les identifiants de blocs (`hero_jVaWmY`…) sont propres au thème : les vérifier avec l'étape 4 avant de relancer.
   - Pour une nouvelle section, partir des modèles du thème dans `references/presets/` (icônes avec texte, FAQ).
6. **Contrôler.** Lancer `shopify theme check --path <copie> --output json` sur la copie **et** sur l'original, puis comparer : aucune nouvelle remarque ne doit apparaître. Les avertissements de Shopify déjà présents dans l'original sont normaux.
7. **Envoyer la copie.** `shopify theme push --unpublished --theme "<Nom>" --path <copie> --json` renvoie `previewUrl` et `editorUrl`. Vérifier ensuite en retéléchargeant les fichiers modifiés (`theme pull --only …`) et en les comparant.
   - Attention : un thème créé ainsi n'est plus relié à la boutique de thèmes (`themeStoreId` vide), donc Shopify ne lui proposera aucune mise à jour. Il convient pour un aperçu, pas pour la publication.
   - Le thème à publier part d'une copie faite par Shopify : « Copie mise à jour de Horizon », créée quand une version est disponible, ou **⋯** → **Dupliquer** sur le thème en ligne. La télécharger, lancer `optimiser.py` dessus, puis n'envoyer que les fichiers changés (`--only`, liste donnée par `diff -rq copie copie-optimisee`).
   - Vérifier le lien avec `admin.py` : requête `themes(first: 10) { nodes { name role themeStoreId } }`.
8. **Aperçu sur iPhone :** app **Shopify** → **Boutique en ligne** → **Thèmes** → **⋯** → **Aperçu**.
   - Un produit en **brouillon** n'apparaît pas dans l'aperçu : il faut le passer en **Actif**. Le mot de passe de la boutique le cache toujours au public.
   - Demander des captures d'écran pour valider.
9. **Publier**, seulement après accord : `shopify theme publish --theme <ID> --force`.
   - Puis renommer les thèmes pour que l'utilisateur s'y retrouve : `shopify theme rename --theme <ID> --name "…"`.
   - Vérification sans mot de passe : la page d'attente est publique et servie par le thème publié. `curl -sL https://<boutique>.myshopify.com/` doit contenir le nom du nouveau logo et les codes couleur.

## Produits : créer ou mettre à jour une fiche

La session du CLI peut aussi écrire les produits (droit `write_products`) : plus besoin de
faire taper la fiche à l'utilisateur dans l'app.

1. Écrire la fiche dans `boutique/produits/<slug>/fiche-shopify.json`, en suivant
   `trouvaille-produit/references/redaction.md` (titre, description, SEO, textes
   alternatifs) et `trouvaille-produit/scripts/prix.py` (prix, coût).
   - Modèle complet : `boutique/produits/fleur-eternelle/fiche-shopify.json`.
   - Format détaillé : docstring de `scripts/fiche.py`.
   - Images : fichiers locaux (envoyés à Shopify), URL `https://` (photos AliExpress du bot, téléchargées par Shopify) ou `shopify:<début du nom>` (image déjà présente).
2. Vérifier les marques : `trouvaille-produit/scripts/marques.py`.
3. Simuler, puis appliquer :
   ```bash
   python3 scripts/fiche.py boutique/produits/<slug>/fiche-shopify.json
   python3 scripts/fiche.py boutique/produits/<slug>/fiche-shopify.json --appliquer
   ```
   Relancer la simulation : elle doit afficher « rien à changer ».

Ce que fait le script :
- **Création** : toujours en **brouillon**, sans taxe facturée (franchise de TVA), sans suivi de stock.
- **Mise à jour** : il ne touche ni au statut ni au prix barré. Il ajoute les images manquantes, met les textes alternatifs, remet la galerie dans l'ordre et corrige prix, coût, poids et image de chaque variante.
- **Nouvelle version d'une image** : lui donner un nouveau nom (`5-cadeau-brun.jpg`) et ajouter `"remplace": "5-cadeau.jpg"`. L'ancienne est retirée du produit mais reste dans **Contenu** → **Fichiers** (retour en arrière possible). Le script reconnaît les images par leur nom : un fichier modifié sous le même nom ne serait pas renvoyé.

Un produit créé par l'API n'est pas forcément coché sur le canal **Boutique en ligne**. Au lancement, faire vérifier dans l'app : fiche → **Canaux de vente**.

## Couleurs et logo

Depuis le 21/12/2026 : brun `#3B2418`, crème `#F6EEE3`, sable `#EADDCB` et le bleu bébé `#9CC4E8`, réservé aux boutons d'achat (texte brun dessus). Les réglages sont à l'étape 8 de `scripts/optimiser.py`.

Pour changer le logo ou l'icône d'onglet :
1. Envoyer l'image dans **Contenu** → **Fichiers** : `python3 scripts/fichier.py <image.png>`. Le script affiche la valeur `shopify://shop_images/<nom>` à mettre dans `optimiser.py`. Donner un nouveau nom à chaque version.
2. Régénérer la copie avec `optimiser.py`, puis contrôler et envoyer comme aux étapes 6 et 7.

Les sources du logo sont dans `boutique/marque/` (page HTML et rendu Playwright).

## Importer les meilleurs produits du bot

Le bot (`bot.py`) tourne chaque matin sur GitHub Actions et ne cherche que la niche cadeaux et déco (`config.json`).

- **Sans clés AliExpress**, il est en **mode démo** : les produits sont inventés et ne doivent **jamais** être importés.
- **Avec les secrets `ALI_APP_KEY`, `ALI_APP_SECRET` et `ALI_TRACKING_ID`**, il publie les vrais résultats dans la branche `resultats`. Pour les lire :
  ```bash
  git fetch origin resultats && git show origin/resultats:produits.json > /tmp/produits.json
  ```
  Vérifier `"demo": false` et la date.

Choisir 3 à 6 produits cohérents avec la niche et sans alerte bloquante :
- **marque** : contrefaçon, refus ;
- **cosmétique, alimentaire ou santé** : refus ;
- **électrique** : marquage CE + DEEE, à éviter au début ;
- **jouet** : seulement si le marquage CE est visible.

Pour chaque produit retenu :
1. Réécrire le titre en français simple. Ne jamais copier le titre AliExpress.
2. Recalculer le prix avec `prix.py`.
3. Créer la fiche avec `fiche.py`, avec les photos du vendeur (`images` du JSON).
4. Noter le lien fournisseur dans le journal.
5. Avant l'ouverture : demander au vendeur l'accord pour ses photos, commander un échantillon, et relier le produit dans DSers pour l'expédition.

## Limites de l'accès par le CLI

- **Admin GraphQL possible** avec la session du CLI : voir `scripts/admin.py` (en-tête `Authorization: Bearer`). Droits constatés le 16/12/2026 :
  - produits et collections : lecture et écriture ;
  - commandes et clients : lecture et écriture ;
  - réglages de la page de paiement (checkout) : lecture et écriture ;
  - aucun droit sur la livraison, les menus, les pages ni les politiques.
  Ne rien écrire en dehors des produits sans accord explicite.
- **Lectures refusées :** menus, pages, politiques et langues. Pour y accéder, deux options :
  - `shopify store auth`, mais la redirection vers `127.0.0.1` est peu pratique sur iPhone ;
  - le connecteur Shopify officiel (claude.ai/customize/connectors), qui se charge dans une **nouvelle** session.
- `shopify theme console` et `shopify theme dev` demandent le mot de passe de la boutique en ligne. Ne pas le demander : faire valider par captures d'écran.
- Paiements, Apple Pay, abonnement et identité : c'est l'utilisateur qui s'en occupe, dans l'admin.

## Historique

Voir `references/journal.md`. Y ajouter une ligne à chaque modification de la boutique.
