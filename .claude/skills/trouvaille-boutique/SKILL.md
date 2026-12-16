---
name: trouvaille-boutique
description: Se connecter à la boutique Shopify Trouvaille (thème Horizon) et la modifier sans risque avec le Shopify CLI. Couvre la connexion par lien et code (jamais de mot de passe), le téléchargement du thème, les optimisations (textes en français, bandeau, réassurance, FAQ, fiche produit, panier, pied de page, page d'attente), le contrôle, l'envoi en copie non publiée, l'aperçu sur iPhone et la publication après accord. Utiliser dès que l'utilisateur demande de connecter, modifier, personnaliser, optimiser, traduire ou vérifier sa boutique Shopify, son thème, sa page d'accueil, sa fiche produit, son panier, son bandeau d'annonce, son pied de page ou sa page d'attente, même s'il ne dit pas « thème » ni « CLI ».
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
8. **Aperçu sur iPhone :** app **Shopify** → **Boutique en ligne** → **Thèmes** → **⋯** → **Aperçu**.
   - Un produit en **brouillon** n'apparaît pas dans l'aperçu : il faut le passer en **Actif**. Le mot de passe de la boutique le cache toujours au public.
   - Demander des captures d'écran pour valider.
9. **Publier**, seulement après accord : `shopify theme publish --theme <ID> --force`.

## Limites de l'accès par le CLI

- **Lecture Admin GraphQL possible** avec la session du CLI : voir `scripts/admin.py` (en-tête `Authorization: Bearer`). On peut lire la boutique, les produits et les collections.
- **Lectures refusées :** menus, pages, politiques et langues. Pour y accéder, deux options :
  - `shopify store auth`, mais la redirection vers `127.0.0.1` est peu pratique sur iPhone ;
  - le connecteur Shopify officiel (claude.ai/customize/connectors), qui se charge dans une **nouvelle** session.
- `shopify theme console` et `shopify theme dev` demandent le mot de passe de la boutique en ligne. Ne pas le demander : faire valider par captures d'écran.
- Paiements, Apple Pay, abonnement et identité : c'est l'utilisateur qui s'en occupe, dans l'admin.

## Historique

Voir `references/journal.md`. Y ajouter une ligne à chaque modification de la boutique.
