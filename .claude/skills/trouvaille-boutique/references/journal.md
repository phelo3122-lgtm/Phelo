# Journal des modifications de la boutique

| Date | Thème | Ce qui a changé | Statut |
|---|---|---|---|
| 16/12/2026 | « Trouvaille optimisé » (copie non publiée du thème Horizon) | Voir le détail ci-dessous (`scripts/optimiser.py`). | En attente de validation par l'utilisateur |

## 16/12/2026 : première optimisation

- **Tout en français** :
  - pied de page (newsletter) ;
  - panier (« Panier », « Vous aimerez aussi », « Tout voir ») ;
  - page 404 ;
  - bouton du formulaire de contact (« Envoyer ») ;
  - page d'attente ;
  - titre « Informations de sécurité » des mentions produit (GPSR).
- **Bandeau d'annonce**, deux messages :
  - « Livraison suivie offerte en France 🚚 » ;
  - « 14 jours pour changer d'avis · Paiement sécurisé 🔒 ».
- **En-tête** : sélecteurs de pays et de langue masqués (boutique 100 % France, 100 % français).
- **Accueil** :
  - titre de la bannière en `<h1>` (référencement) ;
  - sous-titre « Idées cadeaux et déco originales · Livraison suivie offerte » ;
  - liste de produits renommée « Nos trouvailles », avec le bouton « Tout voir » ;
  - nouvelle section de réassurance à 3 icônes (livraison, paiement, 14 jours) ;
  - nouvelle FAQ de 5 questions.
- **Fiche produit** :
  - sous les boutons d'achat : les 3 garanties avec icônes, puis les logos des moyens de paiement actifs ;
  - sous la description : un accordéon Livraison / Retours et remboursement / Paiement sécurisé / Une question ?
- **Panier** : dans `locales/fr.json`, « Réductions et frais d'expédition calculés à l'étape du paiement » devient « Livraison suivie offerte. Réductions calculées à l'étape du paiement ».
- **Pied de page** :
  - liens réseaux sociaux génériques retirés (ils menaient à l'accueil de Facebook, TikTok…) : à remettre avec les vrais comptes Trouvaille ;
  - « Powered by Shopify » masqué.
- **Contrôle** : `theme check` donne 49 avertissements, tous déjà présents dans l'original, et aucune nouvelle remarque. Les fichiers renvoyés par Shopify sont identiques à la copie locale.

À vérifier par l'utilisateur : le tarif d'expédition France doit être à 0 € (Paramètres → Expédition et livraison), puisque le thème annonce la livraison offerte.

Idées pour la suite, avec un accès menus et pages (connecteur Shopify ou `store auth`) :
- menu principal : Accueil, Fleurs éternelles, FAQ, Contact ;
- collection « Idées cadeaux » ;
- liens légaux dans le menu du pied de page ;
- remettre les réseaux sociaux quand les comptes existeront.

## 16/12/2026 : fiche fleur éternelle (produit en brouillon)

Mise à jour avec `scripts/fiche.py` et `boutique/produits/fleur-eternelle/fiche-shopify.json`. La relance de la simulation affiche « rien à changer ».
- **Photos** :
  - 3 visuels ajoutés (cadeau, choisis ton modèle, comment ça marche) ;
  - galerie remise dans l'ordre : roses rouges, pivoine, fleurs roses, trio, puis les visuels ;
  - textes alternatifs sur les 7 images.
- **Description** : lot réel (39,99 € au lieu de 59,97 €), contenu de la boîte, livraison suivie offerte (1 à 3 j + 7 à 15 j ouvrés), avertissement petits éléments.
- **Référencement et classement** : titre et description SEO, type « Décoration », 5 balises.
- **Variante trio** : coût 19,77 € (3 × 6,59) au lieu de 6,59 €, poids 0,9 kg.

Constaté le même jour : la livraison France a 3 tarifs (Standard 7,99 €, gratuite dès 65 €, Express 10,99 €). C'est contraire à « livraison suivie offerte ». L'utilisateur doit passer à un seul tarif à 0 € (pas de droit API sur la livraison).

## 20/12/2026 : animations du thème (copie non publiée)

Demandé après un TikTok sur 10 animations de site. Dans « Trouvaille optimisé », seul `config/settings_data.json` change. Il est envoyé avec `--only`, après vérification que la copie n'avait pas été modifiée dans l'éditeur. Réglages remis à leur valeur par défaut chez Shopify :
- transition de page : fondu entre les pages ;
- transition de la carte produit à la fiche : la photo s'agrandit jusqu'à la page produit ;
- animation d'ajout au panier gardée : coche, puis la photo vole vers le panier ;
- effet au survol des cartes : léger zoom, sur ordinateur seulement.

Déjà dans Horizon : la pastille du modèle choisi glisse d'un bouton à l'autre.

Pas repris :
- bouton magnétique et inclinaison selon la souris : invisibles sur téléphone, d'où vient le trafic TikTok ;
- cœur liquide : pas de liste de favoris ;
- maintenir pour confirmer : ralentit l'achat.

Le thème en ligne n'a pas bougé depuis le 15/12. `scripts/optimiser.py` redonne exactement la même copie. La fiche produit et ses animations ne seront visibles en aperçu qu'une fois le produit actif (un brouillon n'apparaît pas sur la boutique).

## 21/12/2026 : couleurs brun, crème et bleu bébé (copie non publiée)

Demandé après un TikTok sur les palettes de couleurs : l'utilisateur aime le brun, le crème et le bleu bébé. Dans « Trouvaille optimisé » seulement (`scripts/optimiser.py`, étape 8) :
- palette : fond crème `#F6EEE3`, texte brun `#3B2418`, brun secondaire `#6B4F3A`, traits `#E3D5C3`, accent bleu bébé `#9CC4E8` ;
- boutons d'achat bleu bébé avec texte brun (le blanc serait illisible sur ce bleu) ;
- modèle choisi : fond sable `#EADDCB` et contour brun de 2 px ;
- bandeau d'annonces brun, texte crème ; pied de page sable ;
- nouveau logo brun et icône d'onglet carrée brune (`boutique/marque/`), envoyés dans **Contenu** → **Fichiers** avec `scripts/fichier.py`.
- accueil : la bannière était une image bleu nuit et orange. Elle est remplacée par une version sable clair (`banniere-trouvaille-brun.png`), avec le titre en brun, sans voile sombre, et le bouton **Découvrir** en bleu bébé. Ajouté après une capture de l'utilisateur ; seul `templates/index.json` est renvoyé.

Envoi avec `--only` (`config/settings_data.json`, `sections/header-group.json`, `sections/footer-group.json`), après vérification que la copie n'avait pas été modifiée dans l'éditeur. Contrôle : 50 avertissements Shopify, les mêmes que sur l'original, aucun nouveau. Toute la copie retéléchargée et comparée (509 fichiers).

Fiche fleur éternelle (toujours en brouillon) : visuels 5, 6 et 7 refaits aux nouvelles couleurs (`*-brun.jpg`, recette dans `visuels.json`). Les anciens sont retirés du produit mais restent dans **Contenu** → **Fichiers**. Statut, prix et variantes inchangés.

Le thème en ligne n'a pas bougé : il reste en bleu nuit et orange tant que la copie n'est pas publiée.

## 21/12/2026 : publication du thème « Trouvaille » (brun, crème, bleu bébé)

L'utilisateur a validé l'aperçu (captures de l'accueil) et répondu « oui » pour publier.
- Shopify avait créé « Copie mise à jour de Horizon » (version 4.5.1), qui reste reliée à la boutique de thèmes (`themeStoreId` 2481). « Trouvaille optimisé », envoyée par le CLI, ne l'était pas : elle n'aurait jamais reçu de mise à jour.
- `optimiser.py` relancé sur la copie 4.5.1 : les 10 fichiers changés sont identiques à ceux de la copie validée. Seul `locales/fr.json` diffère, par 2 textes que Shopify a mis à jour en 4.5.1. Contrôle Shopify : 50 avertissements avant comme après, aucun nouveau.
- Envoi avec `--only` (10 fichiers), puis comparaison des 510 fichiers en ligne : tout est identique.
- Copie renommée « Trouvaille » et publiée. « Horizon » (l'ancien thème) reste dans la bibliothèque pour revenir en arrière. L'ancienne copie 4.5.0 est renommée « Ancienne copie (ne pas publier) ».
- Vérifié sur la page d'attente publique : nouveau logo, nouvelle icône d'onglet, couleurs brun, crème et bleu bébé, plus aucune trace de l'orange.

La boutique reste protégée par mot de passe : rien n'est visible des clients avant l'ouverture.

## 26/12/2026 : trio à 44,99 € et fournisseurs européens

L'utilisateur a demandé le meilleur bénéfice possible, sans douane ni frais en plus.
- **Fleur éternelle (toujours en brouillon)** : le trio passe de 39,99 € à **44,99 €**, soit environ 18 € par vente avant la pub au lieu d'environ 14 €. Une fleur seule reste à 19,99 €, car des modèles proches se vendent 16 à 21 € sur Amazon.fr. Description, visuel « choisis ton modèle » et vidéo refaits au nouveau prix. L'ancien visuel est retiré du produit, il reste dans **Contenu** → **Fichiers**. Relu dans Shopify après l'envoi : prix, texte et 7 images corrects.
- **Fournisseurs** : comparatif dans `trouvaille-produit/references/fournisseurs-europe.md` et dans la page `boutique/outils/fournisseurs-sans-douane/`.
- **Nouveau produit en brouillon : « Carte du ciel personnalisée »** (`carte-du-ciel-personnalisee`), créé avec `fiche.py` et `boutique/produits/carte-du-ciel/fiche-shopify.json`. 3 couleurs × 3 tailles, 24,90 €, 34,90 € et 44,90 €, 7 images. Le coût saisi comprend le port TPOP et la TVA. Relu après l'envoi : 9 variantes, images prêtes, taxes désactivées.
- **Page du produit** : `boutique/produits/carte-du-ciel/product.carte-du-ciel.json` est une copie de `templates/product.json` avec 6 cases (prénoms, date, heure, ville et pays, phrase, « j'ai relu »), des textes adaptés (5 à 10 jours, article personnalisé non repris), sans bouton collant ni achat express, qui pourraient sauter les cases obligatoires. Essayé d'abord sur « Ancienne copie (ne pas publier) », puis ajouté au thème en ligne « Trouvaille » le même jour, après le « oui » de l'utilisateur : 1 fichier ajouté, aucun des 510 autres n'a changé (empreintes comparées). La fiche utilise ce modèle (`"modele": "carte-du-ciel"` dans son JSON). Tester l'ajout au panier avec une commande d'essai avant l'ouverture.
- **Corrections mises en ligne le même jour, après l'accord de l'utilisateur** (`optimiser.py` relancé sur le thème en ligne, 3 fichiers envoyés avec `--only`, empreintes comparées) :
  - `quick_add` coupé. Sur ordinateur (750 px et plus), le bouton « Choisir » au survol des cartes ouvre une fenêtre qui cache tout sauf le prix, les options et l'achat (`snippets/quick-add-modal-styles.liquid`) : les cases obligatoires y sont invisibles, donc le client est bloqué. Essai avec la règle CSS du thème : cases visibles et bloquantes sur la page produit (téléphone et ordinateur), invisibles dans la fenêtre. Sur téléphone, ce bouton n'existe pas.
  - Barre du haut, accueil et questions fréquentes : « 14 jours » précisé « hors articles personnalisés ».
  - `optimiser.py` peut maintenant être relancé sur le thème déjà optimisé : seuls 3 fichiers changent (`config/settings_data.json`, `sections/header-group.json`, `templates/index.json`).
- **Textes légaux** (`boutique/pages/`) : exception des articles personnalisés ajoutée aux conditions de vente, délai de la carte du ciel ajouté à la politique d'expédition. À recoller dans Shopify avec les autres textes.
- **Voir la vraie page d'un brouillon** : champ `onlineStorePreviewUrl` de l'API (adresse `….shopifypreview.com`, autorisée le 26/12), en ajoutant `&country=FR`. Redemander ce champ après chaque modification du produit : l'ancienne adresse garde l'ancien titre. Sans ce paramètre, le navigateur du conteneur est vu aux États-Unis : comme la boutique ne vend qu'en France, tout est barré et le bouton affiche « Non disponible(s) ». Cacher la barre noire `#PBarNextFrameWrapper` et refuser les cookies avant une capture. Faire peu de chargements : Shopify finit par demander une vérification (429), ne pas insister.
- **Essais sur la vraie page (iPhone simulé, France)** : la photo suit la couleur, le prix suit la taille, les 4 cases obligatoires bloquent l'envoi, la case « j'ai relu » se lit en entier. L'ajout au panier d'un brouillon est refusé par Shopify (422 « pas trouvé de variantes ») : normal.
- **Corrigé après ces captures** : titre raccourci (« Carte du ciel personnalisée »), tailles sans espaces (« 21×30 cm ») pour tenir sur une ligne, `custom_css` de la section pour cacher les compteurs de caractères et laisser la phrase de la case à cocher aller à la ligne.
- **À faire par l'utilisateur** : le prix s'affiche « €24,90 ». Pour « 24,90 € », changer le format dans Paramètres → Général → devise de la boutique (l'API ne le permet pas).
- **Piège** : ne jamais couper la sortie de `fiche.py --appliquer` avec `| head` : le script s'arrête en plein envoi. Le relancer en entier, puis relire la fiche.
- **À chaque commande** : lire les cases dans la commande, créer le fichier avec `boutique/carte-du-ciel/commande.py` (depuis le 30/12, même lecture que l'aperçu), le relire, puis passer la commande chez TPOP. Les noms des clients ne vont jamais dans ce dépôt.
- **Reste à faire par l'utilisateur** : un seul tarif de livraison à 0 € pour la France. Relu ce jour : Standard 7,99 € (gratuite dès 65 €) et Express 10,99 €, alors que la fiche annonce la livraison offerte.

## 27/12/2026 : film 3D sur la fiche carte du ciel (toujours en brouillon)

L'utilisateur a trouvé le film « incroyable » et a demandé de le mettre sur Shopify.
- **Vidéo ajoutée en 2ᵉ position** avec `fiche.py`, qui sait maintenant envoyer une vidéo (`.mp4`, `.mov`) et choisir l'image affichée avant la lecture (`apercu`). Shopify l'a préparée en moins de 30 secondes. Relu après l'envoi : 8 médias dans le bon ordre, prix et variantes inchangés, produit toujours en brouillon.
- **Version carrée 1080 × 1080, sans titres.** Sur téléphone, la galerie prend la hauteur du média le plus haut : une vidéo verticale aurait repoussé le titre et le prix. Vérifié sur la vraie page (iPhone simulé et ordinateur) : la galerie garde sa hauteur, la vidéo se lit après un appui, sans le son, et s'arrête sur l'affiche.
- La description précise que la vidéo est en images de synthèse ; « Affiche vendue sans cadre » s'affiche à la fin du film.
- Le fichier vidéo n'est pas dans ce dépôt public. Il est dans **Contenu** → **Fichiers** de la boutique (`carte-du-ciel-film.mp4`).
- **Adresse d'aperçu** : son nom d'hôte change avec le temps. Avant de demander une nouvelle autorisation réseau, essayer la nouvelle clé (`preview_key`) avec l'hôte déjà autorisé pour cette boutique : cela a marché ce jour.
- **Page d'accueil** : la section « hero » accepte une vidéo différente sur téléphone (`custom_mobile_media`, `video_1_mobile`). Fait le même jour sur une copie, voir ci-dessous.

## 27/12/2026 : accueil avec le film des étoiles (copie non publiée)

L'utilisateur a demandé à voir le rendu final. Rien n'est publié : le thème en ligne a été comparé fichier par fichier, aucun des 511 n'a changé.
- **Copie « Trouvaille accueil étoiles (essai) »**, faite avec `shopify theme duplicate`. Deux fichiers seulement diffèrent du thème en ligne :
  - `templates/index.json`, produit par `scripts/accueil_film.py` : film vertical plein écran sur téléphone, texte et film carré côte à côte sur ordinateur. Titre « Le vrai ciel de votre plus beau soir », ligne « Affiche personnalisée dès 24,90 €, sans cadre », bouton **Créer mon affiche** vers la fiche.
  - `templates/product.carte-du-ciel.json` : l'icône « pause » ne reste plus affichée sur la vidéo après un appui (un téléphone garde l'état « survolé »).
- **Délais corrigés dans la copie** : l'accueil n'annonçait que 1 à 3 jours puis 7 à 15 jours. Il donne maintenant aussi ceux de la carte du ciel (5 à 10 jours ouvrés), comme sa fiche.
- **Fichiers ajoutés dans Contenu → Fichiers** : `accueil-ciel-brun.jpg`, `accueil-etoiles-carre.mp4`, `accueil-etoiles-telephone.mp4`. Les vidéos ne sont pas dans ce dépôt. `accueil-etoiles-mobile.mp4`, un premier essai, ne sert à rien : l'API refuse de le supprimer (droit `write_files` absent), l'utilisateur peut l'effacer ou le laisser.
- **Vérifié en simulation** (téléphones de 360 à 430 points de large, tablette, ordinateur 1366 et 1920) : rien ne déborde, bouton visible sans faire défiler, texte lisible pendant toute la boucle (contraste d'au moins 4,7 pour le titre et 10 pour la ligne de prix). Pas encore vu sur le vrai téléphone de l'utilisateur.
- **À publier en même temps que l'activation de la carte du ciel**, après un « oui » : le bouton et « Nos trouvailles » ont besoin d'un produit actif. N'envoyer que ces deux fichiers sur le thème en ligne.

## 27/12/2026 : carte du ciel expliquée, et essais avec une photo

L'utilisateur ne savait pas bien en quoi consiste la carte du ciel et a demandé si on pouvait y mettre une photo.
- **Image « Sur votre affiche » ajoutée en 3ᵉ position** sur la fiche (toujours en brouillon) : un trait relie chaque partie de l'affiche à son nom. Si le vendeur se pose la question, les clients aussi. Relu après l'envoi : 9 médias dans le bon ordre, prix et variantes inchangés.
- **Option photo dans le générateur** (`boutique/carte-du-ciel/`, section « Avec une photo du client ») : rond au milieu, cœur, ou photo en haut. Sans `--photo`, l'affiche est identique à avant (fichiers comparés). Essayé avec des photos tournées, transparentes, en noir et blanc, trop petites et d'iPhone, dans les 3 couleurs et jusqu'au fichier A2 pour l'imprimeur.
- **Rien n'est changé dans le thème** : pas de case pour envoyer une photo tant que l'utilisateur n'a pas choisi sa mise en page. Même coût d'impression avec ou sans photo ; 5 € de plus sur le prix = environ 4,20 € de bénéfice en plus.
- **À savoir** : les pages d'aide de Shopify ne s'ouvrent pas depuis ce conteneur ; l'envoi de fichier a été lu dans des résultats de recherche. Taille maximale et types de fichiers acceptés : non trouvés, à tester.

## 28/12/2026 : page d'essai à faire glisser (rien dans la boutique)

L'utilisateur a envoyé l'enregistrement d'un Reel (site de boissons où tout change quand on glisse) et demandé si on pouvait le faire gratuitement.
- **Le Reel est une publicité** pour un générateur d'images payant relié à Claude. L'effet lui-même est du code de page web : pas besoin de cet outil.
- **Notre version, avec notre produit** : `boutique/outils/carrousel-etoiles/`, 3 ambiances (brun, crème, bleu bébé), vraies étoiles des 3 affiches, 16 objets 3D faits avec Blender, 3 tailles avec leur prix. Page privée créée pour l'utilisateur, plus une vidéo de 12 secondes.
- **Vérifié en simulation** : téléphones de 360 à 430 points, tablette, ordinateurs de 980 à 1920 ; doigt, souris, clavier, boutons ; chargement lent, image manquante, 3D coupée, animations réduites. Aucune erreur, rien ne déborde. Pas essayé sur un vrai téléphone.
- **Boutique inchangée.** Si l'utilisateur dit oui, la poser sur la copie non publiée à la place du film.

## 30/12/2026 : la fiche carte du ciel relue comme un client difficile (copie non publiée)

Avant l'ouverture, la fiche a été relue comme si on cherchait une raison de ne pas acheter. Trois défauts, un bug.
- **Le client payait sans voir son affiche.** Des concurrents montrent un aperçu gratuit. Le nôtre se dessine en direct sur la fiche, avec les mêmes calculs que le fichier d'impression (`boutique/carte-du-ciel/apercu/`). Aucun abonnement, aucune application.
- **« Sans cadre » n'était écrit qu'en bas**, alors que la première photo montre un cadre. C'est maintenant sous le prix, avec une phrase qui dit ce qu'est le produit.
- **Aucune date pour la Saint-Valentin.** Ligne ajoutée : commande au plus tard le 28 janvier (10 jours ouvrés, arrivée le 11 février). Elle disparaît toute seule le 29.
- **Bug** : un cœur dans les prénoms (« Léa ❤ Tom ») se serait imprimé en carré vide. Il s'imprime maintenant ; un emoji impossible à imprimer est signalé au client, et le générateur refuse de faire le fichier.
- **Titre mal coupé sur téléphone** (« Carte du / ciel personnalisée ») : le thème force `text-wrap: balance` sur ses titres, et le réglage du bloc n'y change rien quand le style n'est pas « personnalisé ». Corrigé par le CSS de la section.
- **Vérifié** : fichiers relus après l'envoi ; page simulée avec les fichiers servis par Shopify, iPhone et ordinateur ; affiches sans cœur identiques à avant (fichiers comparés). Pas encore vu sur un vrai iPhone : une page d'essai privée est prête pour l'utilisateur.
- **À publier après un « oui »** : `assets/apercu-ciel.js`, `assets/ciel-*`, `blocks/apercu-ciel.liquid`, `blocks/date-limite.liquid` et `templates/product.carte-du-ciel.json` (qui contient aussi la correction de l'icône « pause » du 27/12).
- **Reste pour l'utilisateur** : livraison à 0 € et format du prix. **Pas d'avis inventés** : de vraies photos de l'affiche d'essai dès qu'elle arrive.

## 30/12/2026 : SIRET reçu, textes légaux refaits

- **5 textes réécrits** dans `boutique/pages/` (livraison, retours, conditions de vente, coordonnées, mentions légales) : RCS et téléphone ajoutés, nouvelle phrase sur la TVA, encadré officiel des garanties mot pour mot, cas de la carte du ciel placé avant les 14 jours. Ils remplacent les versions du 14/12 collées dans Shopify avec des crochets.
- **Page privée pour l'utilisateur** : `boutique/outils/pages-legales/index.html`. On écrit ses informations une fois, elles restent sur l'appareil, puis on copie chaque texte. Elle refuse de copier un texte où il manque une information : l'utilisateur ne veut plus voir de crochets. Les textes sont servis à côté sous `textes/*.txt` (copies de `boutique/pages/*.md`).
- **Lu avec le CLI** : ni les politiques, ni les pages, ni les menus ne sont accessibles avec cette connexion. Le pied de page affiche tout seul les politiques remplies.
- **Reste à faire par l'utilisateur** : choisir le médiateur, puis coller les textes en une fois.
- **Page de la carte du ciel, dans la copie seulement** : ligne « Fabricant et sécurité » (demandée par le règlement européen GPSR) et e-mail dans « Une question ? ». Le nom, l'adresse et l'e-mail viennent des réglages de Shopify (`shop.address`, `shop.email`) : rien à écrire ici, et ils changent tout seuls. L'ancienne phrase disait « page Contact (lien en bas de page) » alors que le lien est dans le menu du haut : corrigée aussi dans `product.json` et `optimiser.py`.
- **Notice européenne sur la garantie, dans la copie seulement** : fichier officiel téléchargé sur commission.europa.eu (accès autorisé par l'utilisateur le 30/12), rangé avec son bloc dans `boutique/garantie-legale/`. Ligne « Vos droits de garantie légale » ajoutée sur la carte du ciel et sur les autres produits. À 350 px de large, le texte ferait 8 px : la notice s'affiche donc à 620 px et se fait glisser. Contrôle Shopify : 0 erreur, aucun avis sur nos fichiers ; relu après l'envoi, notice identique à l'original.
- **Accueil** : « 30 jours après l'achat » remplacé par « dans le délai annoncé », comme dans les nouveaux textes.
- **Copie et thème en ligne comparés** (empreintes) : 10 fichiers ajoutés, 3 modifiés (`index.json` avec le film, `product.carte-du-ciel.json`, `product.json`), réglages généraux identiques. Publier la copie suffit donc pour tout mettre en ligne en une fois, en gardant l'ancien thème pour revenir en arrière. Attendre le « oui ».

## 30/12/2026 : affiche de naissance en brouillon

- **Nouveau brouillon** : « Affiche de naissance personnalisée avec la vraie Lune », 9 variantes, 8 photos (`boutique/produits/affiche-naissance/`).
- **Page avec les cases à remplir** (prénom, date, heure, ville, poids, taille du bébé, phrase) : `product.affiche-naissance.json`, dans la **copie** seulement. La copie a donc 11 fichiers de plus que le thème en ligne. La case du bébé s'appelle « Taille du bébé », car « Taille » est déjà la taille de l'affiche.
- `max_length` d'une case : 25 au minimum, sinon Shopify refuse la page.

## 30/12/2026 : portrait d'animal en brouillon (accord de l'utilisateur)

- **Nouveau brouillon** : « Portrait d'animal personnalisé sous les vraies étoiles », 9 variantes (3 ciels, 3 tailles), 29,90, 39,90 et 49,90 €, 10 photos (`boutique/produits/portrait-animal/`). Mode d'emploi des commandes : `boutique/carte-du-ciel/portrait/README.md`.
- **Une page à part plutôt qu'une option de la carte du ciel** : couleurs de ciel différentes, galerie avec des animaux, lien propre pour TikTok et Google, activation possible plus tard sans toucher à la page déjà vérifiée. La carte du ciel montre une petite carte vers ce produit (`blocks/lien-produit.liquid`), invisible tant qu'il est en brouillon.
- **Case photo** (`blocks/photo-client.liquid`, `assets/photo-client.js`) : le bloc du thème ne sait faire que du texte. La photo est remise droite, réduite à 3000 points, sans position GPS, puis envoyée dans `properties[Photo]`. Shopify peut ajouter l'article au panier même si le fichier n'est pas passé : le script le vérifie et prévient. Essayé sur la vraie page enregistrée (iPhone et ordinateur) avec une fausse réponse du panier ; **le vrai envoi reste à vérifier avec la commande d'essai**.
- **Validation par e-mail avant l'impression** : portrait sous 2 jours ouvrés, une retouche offerte, sinon annulé et remboursé. Rien n'étant payé à l'imprimeur avant le « oui », un refus ne coûte que les frais de carte. Textes légaux et page « Tes pages légales » complétés, messages 9 à 12 dans `service-client.md`.
- **Dans la copie seulement** : `assets/photo-client.js`, `blocks/photo-client.liquid`, `blocks/lien-produit.liquid`, `templates/product.portrait-animal.json` et `templates/product.carte-du-ciel.json`. La copie a donc 15 fichiers de plus que le thème en ligne. Contrôle Shopify : 0 erreur, aucune remarque sur nos fichiers.

## 30/12/2026 (16 h) : la copie est prête pour ouvrir avec deux affiches personnalisées

L'utilisateur a laissé choisir « le plus favorable avec le meilleur gain ». Dans la copie seulement (le thème en ligne n'a pas bougé
depuis le 26/12) :
- **Accueil et bandeau** (`scripts/textes_ouverture.py`) : plus de « 14 jours pour changer d'avis », car aucun des deux articles en
  vente n'y a droit. À la place, ce qui est vrai : le client voit le résultat avant l'impression. Délais écrits pour ces deux
  affiches. Deux grandes cartes produit au lieu de deux petites et du vide.
- **Les deux pages** : conseil de taille sous les boutons (bloc `conseil_taille`), et une petite carte vers l'autre produit.
- **À défaire avant d'activer un article non personnalisé** (mug, fleur, lampe) : remettre la rétractation et les délais de
  `optimiser.py` et `accueil_film.py`, et ajouter le bouton « renoncer au contrat ici ».
- La copie a 15 fichiers de plus que le thème en ligne et 4 différents : `sections/header-group.json`, `templates/index.json`,
  `templates/product.carte-du-ciel.json`, `templates/product.json`. Relus après l'envoi, identiques.

## 30/12/2026 (soir) : film « la photo devient une aquarelle » sur la fiche du portrait d'animal (toujours en brouillon)

- **Vidéo carrée ajoutée en 2ᵉ position** avec `fiche.py` (`portrait-animal-film.mp4`, 13,6 s, 5,4 Mo, sans voix ni titres) : la
  photo du chien se dilue dans l'eau, l'aquarelle reste, le ciel et le nom apparaissent, puis l'affiche au mur. Image avant la
  lecture : moitié photo, moitié aquarelle. Relu après l'envoi : 11 médias prêts, bon ordre, prix et variantes inchangés, brouillon.
- La description dit que la vidéo est en images de synthèse ; « Affiche vendue sans cadre » s'affiche à la fin du film.
- Le fichier vidéo n'est pas dans ce dépôt public. Réglages : `boutique/produits/portrait-animal/videos/ruby-fiche.json`, recette :
  `trouvaille-video/references/film-aquarelle.md`. Deux films verticaux pour TikTok (chien et chaton) envoyés à l'utilisateur, à
  publier à partir de l'ouverture : textes et jours dans `boutique/produits/portrait-animal/videos/legendes.md`.
- Thème en ligne et copie : rien de changé.

## 30/12/2026 (19 h) : format « Fichier à imprimer », pour ne rien avancer

Pas de colis d'essai (décision du 30/12). Les deux affiches se vendent donc aussi en fichier, sans coût ni
imprimeur (mode d'emploi : `boutique/fichier-a-imprimer/README.md`).
- **Les deux brouillons** : le choix « Taille » s'appelle maintenant « Format » ; 3 variantes de plus chacun, 12,90 € (carte du ciel)
  et 17,90 € (portrait), coût 0, sans livraison ; un visuel et les textes de la description. Relus : toujours en brouillon, 9 anciennes
  variantes au même prix, tous les médias prêts.
- **Copie du thème seulement** : 3 fichiers de plus (`assets/selon-format.js`, `blocks/selon-format.liquid`,
  `blocks/accord-client.liquid`), les deux modèles de page, l'accueil et le bandeau. Textes, cases à cocher et garantie changent avec
  le format. Essayé sur la vraie page enregistrée, téléphone et ordinateur, dans les deux sens. Contrôle Shopify : 0 erreur.
- La copie a maintenant 18 fichiers de plus que le thème en ligne et 4 différents. Le thème en ligne n'a pas bougé depuis le 26/12.
- **Textes légaux** : partie « Fichier à imprimer » dans la livraison, les retours et les CGV, avec le deuxième encadré officiel. Page
  privée « Tes pages légales » mise à jour. Messages clients 13 et 14.
- **Pas encore vérifié** : une vraie commande d'un fichier (e-mail de confirmation, commande sans adresse de livraison).

## 30/12/2026 (19 h 20) : le fichier à imprimer est mis de côté, la vraie affiche seule en vente

L'utilisateur, après l'explication : « Je pense pas que ça soit le meilleur truc à faire ». Il a raison pour un cadeau, et aucun
chiffre trouvé ne montre que les fichiers se vendent mieux que les affiches.
- **`fiche.py`** : nouvelle liste `"en_attente"`. Les valeurs qui y sont (ici « Fichier à imprimer ») sortent du produit avec leurs
  images, leur balise et les passages `<!--valeur-->…<!--/-->` des textes. Vider la liste remet tout.
- **Les deux brouillons** : 9 variantes chacun, mêmes prix et mêmes coûts, 9 et 11 médias prêts, toujours en brouillon.
- **Copie du thème seulement** : accueil, bandeau et pages produit ne parlent plus du fichier. Les quatre blocs n'écrivent les textes
  du fichier que si une variante sans livraison existe. Relus après l'envoi : 10 fichiers identiques. Le thème en ligne n'a pas bougé
  depuis le 26/12. Contrôle Shopify : 0 erreur. Le changement de format marche toujours quand le fichier est en vente.
- **Textes légaux** : partie « Fichier à imprimer » et deuxième encadré officiel retirés (ils restent dans le commit c81bf60). Page
  privée « Tes pages légales » mise à jour.
- Pour l'argent : `trouvaille-ventes/references/frais.md`, section « Le test ».

## 01/01/2027 : les détails du TikTok, dans la copie seulement

L'utilisateur : « On va mettre ça en place pour notre boutique ». 14 fichiers envoyés dans la copie, relus identiques. Le thème en ligne n'a
pas bougé depuis le 26/12.
- **Ajouté** (`scripts/details.py`, `boutique/details-boutique/`) : barre qui suit le client avec son affiche, prix dans le bouton, vraies
  dates de livraison, vidéo qui se lance seule, panier qui s'ouvre, « livraison offerte » en haut du panier. Déjà là : photo qui vole, zoom,
  photo qui suit la couleur. Pas fait : avis et étoiles (aucun client encore), lot de 2 (remise à créer par l'utilisateur).
- **Défauts trouvés en essayant, corrigés** : « Payer » hors de l'écran au premier ajout (défaut d'Horizon) ; « Votre panier est vide »
  en transparence pendant que le panier s'ouvre (vu au ralenti, autre défaut d'Horizon) ; « Droits de douane et taxes
  inclus » sous le total ; champ « Réduction » vide, qui envoie le client chercher un code ; longue phrase de la case cochée qui remplissait
  le panier (résumé dans `garde_affiche`, la case garde la phrase entière).
- **Trois photos de brouillons refaites** (les tailles avec les prix) : le trait bleu passait derrière les chiffres et le prix semblait barré.
  Maintenant une pastille pleine. Vu seulement en regardant la page à la taille d'un téléphone.
- **Essais** : vraie page enregistrée, vraies fiches, vrai code du panier dessiné ici ; iPhone SE, iPhone 14, tablette, ordinateur ; les deux
  produits. Un seul envoi par appui, 0 débordement, contrôle Shopify 0 erreur. **Pas encore vérifié** : une vraie commande sur la boutique.

## 01/01/2027, 14 h 12 : la nouvelle version est en ligne

« Oui vas-y » de l'utilisateur, après une image « aujourd'hui / nouvelle version » (la première question, trop vague, n'avait pas été comprise).
- **Avant** : 534 fichiers de la copie contrôlés un par un, identiques au dossier essayé. Par rapport au thème d'avant : 23 fichiers ajoutés,
  7 changés (réglages, textes, bandeau, panier, accueil, deux pages produit), 0 supprimé.
- **Après** : la page d'attente publique répond toujours « Ouverture très bientôt », servie par la nouvelle version. L'ancienne est gardée
  sous le nom « Trouvaille version du 26 decembre ». Les six produits sont restés en brouillon, aucun réglage de la boutique touché.
- **Vraie page de Shopify contrôlée** (aperçu d'un brouillon) pour la carte du ciel et le portrait, téléphone et ordinateur : barre, étoiles,
  prix, dates, affiche dessinée, photo choisie, format. L'accueil n'a pas pu être ouvert (429, contrôle anti-robot).
- **Trouvé pendant ce contrôle** : avec un réseau lent, deux appuis mettent deux portraits au panier ; un ajout raté ne se voit pas.
  Corrigé dans `boutique/details-boutique/` (`bouton-suivi`), posé sur une **nouvelle copie non publiée**, « Trouvaille essai (ne pas
  publier) » (2 fichiers), puis **mis en ligne à 14 h 52** après « Oui vas-y ». Essais : deux appuis avec un serveur lent (1 seul
  ajout au lieu de 2), refus 422, 429, connexion coupée puis nouvel essai, photo perdue, parcours complets ; téléphone, petit téléphone,
  ordinateur. Contrôle Shopify : 0 erreur.
- **Reste à vérifier** : une vraie commande d'essai (photo, e-mail de confirmation), une fois un produit actif derrière le mot de passe.

## 01/01/2027, 15 h : la vidéo restait en photo sur l'iPhone

L'utilisateur, avec une capture de l'aperçu : « y'a pas ma vidéo, je vois juste ça en photo ». Causes et essais à refaire :
`boutique/details-boutique/README.md`, « Vidéo figée sur un iPhone ».
- **Fait dans la fiche** (brouillon, rien à publier) : film allégé, 4,4 Mo servis au lieu de 9,2. `fiche.py` sait maintenant retirer une
  ancienne vidéo (`"remplace"`), il ne reconnaissait que les images. 9 médias, film en 2e place, même image d'attente.
- **Fait dans le thème**, essayé sur la copie puis **mis en ligne à 15 h 24** avec l'accord de l'utilisateur : ▶ toujours visible tant que le
  film ne bouge pas, anneau pendant l'attente, un appui ne l'annule plus, petit ▶ dans le coin à la fin. 5 fichiers ; la copie et le thème en
  ligne sont de nouveau identiques. Contrôle Shopify : 0 erreur.
- **Pas suffisant** : nouvelle capture à 15 h 31, toujours une photo, cette fois dans la vue agrandie. Pourtant la vidéo joue dans le moteur de
  Safari, et sur un iPhone virtuel (iOS 26.2) dans les deux versions du thème. L'indice était dans la capture : la 2e case y est agrandie
  1,5 fois, ce qu'Horizon ne fait qu'aux **photos** (vérifié sur l'iPhone virtuel : même ouverte directement, une vidéo y reste à sa taille). La page reçue par le téléphone contenait donc la vidéo comme une simple photo, sans
  lecteur ; en servant une page pareille, on retrouve ses deux captures au pixel près. Pourquoi Shopify l'a livrée ainsi : **pas trouvé**
  (mes propres visites, même avec l'identité d'un iPhone, reçoivent toujours la vraie vidéo).
- **Deuxième réparation, en ligne à 17 h 14** après « Oui » (6 fichiers, d'abord sur la copie) : un lecteur de secours remplace cette photo ; la vidéo
  redémarre après un changement de couleur ; sur téléphone elle ne figure plus dans la vue agrandie ; la case « Vous avez un chien ou un
  chat ? » n'affiche plus « Liquid error » ni « Dès » sans prix (elle se cache tant que l'autre produit est en brouillon).
  Contrôlé aussitôt sur les deux vraies pages : plus aucun « Liquid error », lecteur de secours présent avec le bon film, et dans le moteur de
  Safari la vidéo bouge 0,5 s après le glissement. Sur l'iPhone virtuel, la photo redevient une vidéo qui se lance seule et va au bout.
  À la fin de la vidéo, un appui la relance (vérifié sur l'iPhone virtuel, page normale et photo remise en vidéo).
  **Confirmé par l'utilisateur sur son iPhone** : « Oui ça marche » (vers 17 h 20). On ne sait pas si c'est le lecteur d'origine ou celui de
  secours qui a servi : garder les deux. `essai-video.js` est à retirer à la prochaine mise en ligne.
- **Pour comprendre un téléphone à distance** : ajouter `essai-video=1` à l'adresse de l'aperçu, un petit cadre bleu dit ce que la page a reçu et
  ce que répond le téléphone. Une seule capture suffit. À retirer du thème (`essai-video.js`) une fois la cause connue.
- **Leçons** : chercher d'abord dans nos propres réglages (le ▶ caché, c'était nous) ; essayer dans Safari, pas seulement dans Chrome ; une
  vidéo de fiche pèse 3 Mbit/s au plus ; mesurer la capture de l'utilisateur avant de chercher ailleurs ; ne jamais annoncer « ça marche sur
  ton iPhone » avant qu'il le confirme ; chercher « Liquid error » dans toute la page, pas seulement là où on travaille. Les trois films de l'accueil sont encore lourds (environ 8,5 Mo) : à alléger un jour.
- **Idée à préparer sur la copie** : à la première visite, le bandeau des cookies cache la moitié basse de l'écran du téléphone, donc la barre de
  commande. Le rendre plus compact, en gardant « Refuser » aussi visible que « Accepter ».
- **Vu en passant** : un visiteur compté aux États-Unis voit « Épuisé », sans doute parce que la boutique ne vend qu'en France. À vérifier pour
  la Belgique et la Suisse si des gens en arrivent par TikTok. Adresse de la boutique à relire et compléter avant l'ouverture (**Paramètres** →
  **Général**) : elle s'affiche dans « Fabricant et vendeur ».
