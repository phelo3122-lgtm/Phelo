# Créer un produit dans l'app Shopify (iPhone) — guide testé

Guide écrit à partir d'une vraie création de produit dans l'app Shopify iPhone
(interface en français, thème Horizon). Donne les étapes **une à la fois**, en
attendant la capture de l'utilisateur avant la suivante. Noms de boutons en **gras**.

## Sommaire
1. Créer la fiche
2. Prix
3. Stock
4. Expédition
5. Variantes (le piège des « champs méta »)
6. Photos des variantes
7. Type, collections, référencement
8. Aperçu et vérifications finales

## 1. Créer la fiche
- App Shopify → icône étiquette **Produits** → **+**.
- **Statut du produit** : mettre **Brouillon** tant que la boutique n'est pas ouverte
  (par défaut c'est **Actif** : à changer tout de suite).
- **Supports multimédias** : ajouter les photos depuis Photos de l'iPhone. La première
  photo est la photo principale. Pour réordonner : **Tout afficher**, puis appui long
  et glisser.
- Titre puis description (texte prêt à coller fourni par Claude).
- La **catégorie** proposée automatiquement (ex. « Fleurs et plantes artificielles dans
  Décorations ») est en général bonne : la garder.

## 2. Prix (toucher la ligne « 0,00 € »)
- **Prix** : le prix de vente (ex. `19,99`).
- **Prix de référence** (= prix barré) : **laisser vide**, sauf vrai ancien prix
  pratiqué (le plus bas des 30 derniers jours). Un faux prix barré est illégal.
- **Coût par article** : prix d'achat AliExpress. Invisible pour les clients, sert au
  calcul de marge.
- **Facturer la taxe de vente** : **décoché** (micro-entreprise en franchise de TVA).
- **Afficher le prix unitaire** : décoché.
- **Enregistrer**.

## 3. Stock
- Section **Stock** → **Modifier** → **Suivre la quantité** : **désactivé**.
  Sinon le stock est à 0 et le produit s'affiche « Épuisé ».
- Si l'interrupteur n'apparaît pas : activer **Continuer à vendre en cas de rupture
  de stock**.
- Fermer avec la **X** (l'emplacement affiché, ex. « 6 », est l'adresse de la
  boutique : ne pas le commenter, c'est une donnée personnelle).

## 4. Expédition (en bas de la fiche)
- **Produit physique** : activé.
- **Poids** : estimation du colis (ex. `0,3` kg). Dimensions : vides.
- **Pays/Région d'origine** : Chine (facultatif). **Code SH** : vide.
- **Enregistrer**.

## 5. Variantes — le piège des « champs méta »
- **Ajouter des options (couleur, taille…)** ouvre « Ajouter une option » avec une liste
  **Champs méta** (Couleur, Matériel…). **Ne pas choisir dans cette liste** : l'option
  serait « Connectée au champ méta » et Shopify ouvrirait des fenêtres « Ajouter
  Couleur » (code couleur, couleur de base, motif…) compliquées.
- Toucher **Créer une option personnalisée** tout en bas.
- Vérifier qu'il est écrit « Aucun champ méta » sous le nom.
- **Nom** : ex. `Modèle`. **Valeurs** : une par une (taper, puis une nouvelle case
  apparaît). Ne pas coller toutes les valeurs d'un coup. Vérifier qu'aucune valeur ne
  commence par un espace.
- **Enregistrer**.
- Si l'utilisateur est déjà coincé dans une option connectée : **Annuler**
  (fenêtre « modifications non enregistrées » → **Annuler**), puis recommencer par
  **Créer une option personnalisée**.

## 6. Photos et prix des variantes
- Écran **Variantes** : chaque variante a un carré gris (image) et un prix.
- Toucher une variante → **Prix** / **Coût par article** (ex. lot de 3 : `44,99` et
  coût total) → carré image → choisir parmi les photos déjà ajoutées (ou **⊕** pour
  une nouvelle).
- Dans la liste, la vignette d'une image large est coupée en carré : normal, la
  page produit affiche l'image entière.

## 7. Type, collections, référencement
- **Type** : ex. `Décoration`. **Fournisseur** : laisser « Trouvaille ».
- **Collections** : la boutique a « Page d'accueil » ; ajouter « Idées cadeaux » si
  elle existe.
- **Référencement (SEO)** (selon version : en bas de la fiche ou sur ordinateur) :
  titre ≤ 60 caractères `… | Trouvaille`, méta-description ≤ 155 caractères.

## 8. Aperçu et vérifications finales
- **⋯** en haut à droite → **Aperçu** (ou « Voir dans la boutique »).
- Vérifier : photos, prix de chaque variante, aucune marque déposée, statut
  **Brouillon** tant que la boutique n'a pas de SIRET, de pages légales complètes et
  de paiements activés.
- Rappeler à l'utilisateur de cacher adresse, téléphone, e-mail et numéros
  d'identité sur ses captures avant de les envoyer.
