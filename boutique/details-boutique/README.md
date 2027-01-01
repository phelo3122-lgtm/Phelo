# Les petits détails qui aident à commander

Repérés dans un TikTok « 15 détails que l'IA oublie » (01/01/2027 ; 10 entendus, 2 vus sur la couverture). Pose sur une **copie** du thème :

```bash
python3 .claude/skills/trouvaille-boutique/scripts/details.py <dossier de la copie>
```

| Détail | Où | Règle |
|---|---|---|
| La barre suit le client, avec **son** affiche ou la photo de son animal | `blocks/bouton-suivi.liquid`, `assets/bouton-suivi.js` | une étoile par case remplie, reliées comme une constellation : ce ne sont **pas des notes** |
| Le prix est dans le bouton, et change avec le format | même bloc (`--prix-bouton`) | toujours le prix de la version choisie |
| Son affiche s'envole dans le panier | même bloc | animation d'Horizon, avec l'image du client à la place de la photo d'exemple |
| Vraie date de livraison | `assets/date-livraison.js`, mots `[dates]` et `[date]` dans le bloc « Texte selon le format » | jours ouvrés, fériés compris, heure de Paris. Une date affichée **engage** : garder les mêmes jours que dans les CGV |
| La vidéo se lance seule | `assets/video-auto.js` | sans son ; rien si le client réduit les animations ou économise ses données ; sa pause est respectée. **Tant qu'elle ne bouge pas, ▶ reste visible** (avec un anneau si elle arrive) et un appui la lance. Si la page la livre comme une photo, le lecteur de secours (réglage « La même vidéo, en secours ») prend sa place : le remplir pour chaque produit qui a une vidéo |
| Livraison offerte en haut du panier, « Payer » toujours visible | `snippets/livraison-offerte.liquid` | offerte dès le 1er article : jamais de faux « plus que … € » |
| Un seul ajout à la fois : « Envoi de la photo… » pendant l'attente | `bouton-suivi` (barre et vrai bouton) | sans ça, deux appuis sur un réseau lent = deux affiches au panier |
| Un ajout raté se voit : bulle au-dessus de la barre, message près du vrai bouton | même bloc | dire quoi faire (vérifier la connexion, réessayer, écrire), jamais « Erreur panier » seul |
| Panier qui s'ouvre, zoom, photo qui suit la couleur | réglages d'Horizon | déjà dans le thème |
| Avis avec photos, étoiles d'avis | rien pour l'instant | **après les premières commandes**, avec de vrais avis seulement |
| Lot de 2 | rien pour l'instant | remise automatique à créer par l'utilisateur, voir `trouvaille-ventes/references/conversion.md` |

À savoir :
- **« Payer » hors de l'écran** : Horizon 4.5.1 mesure le panier avant de l'avoir rempli. Au premier ajout, sur un petit téléphone, le bouton
  se retrouvait sous l'écran. Les styles de `livraison-offerte.liquid` le corrigent.
- **Premier ajout** : le panier s'ouvrait avec « Votre panier est vide » en transparence, et l'en-tête du site par-dessus celui du panier
  (animation d'Horizon prévue pour un panier déjà ouvert). Même fichier, dernière règle. Pour le revoir : filmer l'ouverture au ralenti.
- **Ajout lent ou refusé** (Horizon 4.5.1) : le thème n'affiche rien pendant l'envoi, accepte un deuxième appui, ne dit rien si la connexion
  coupe, et n'écrit que « Erreur panier » près du vrai bouton, donc hors de l'écran quand on passe par la barre. À réessayer après chaque
  changement de `bouton-suivi.js` : deux appuis avec un serveur qui répond en 4 secondes, réponse 422, connexion coupée, puis un nouvel essai.
- **Vidéo figée sur un iPhone** (vue deux fois par l'utilisateur le 01/01/2027 : « je vois juste ça en photo »). Ce qui a été trouvé :
  - la page reçue contenait la vidéo **comme une simple photo**, sans lecteur : ni ▶, ni pause, et agrandie 1,5 fois dans la vue agrandie, ce
    qu'Horizon ne fait qu'aux photos. Cause chez Shopify inconnue. `video-auto.js` reconnaît cette photo et y remet le lecteur de secours ;
  - film de 9,2 Mo, long à arriver ; ▶ caché sur les écrans tactiles par une règle que nous avions ajoutée nous-mêmes dans le `custom_css` des
    pages produit ; un appui pendant l'attente annulait le chargement (Horizon) ;
  - le moteur de Safari ne prévient parfois qu'une fois, trop tôt, quand la case n'a pas encore de largeur : film téléchargé avant d'être vu, ou
    jamais relancé après un changement de couleur. Le script regarde donc aussi lui-même à la fin de chaque glissement.

  **Comprendre un téléphone à distance** : ajouter `essai-video=1` à l'adresse de la page et demander une capture (`assets/essai-video.js`, chargé
  seulement avec ce mot). À réessayer après chaque changement de `video-auto.js` : réseau lent (5 s), film refusé (403), lecture refusée par le
  téléphone, animations réduites, pause puis retour, deux changements de couleur, vidéo livrée comme une photo, vue agrandie, fin du film ;
  téléphone et ordinateur ; Chrome, le moteur de Safari (`trouvaille-boutique/scripts/rendu/safari.py`) et l'iPhone virtuel (`rendu/iphone/`).
- **Quantité** : le choix est retiré des deux pages (une affiche = un texte), il reste dans le panier. Sans ça, le prix ne tient pas dans le bouton.
- **Sans JavaScript**, la barre ne s'affiche pas, les dates restent « en 5 à 10 jours ouvrés » et la commande marche.
- **Affiche de naissance** : ajouter le bloc « Bouton qui suit le client » au bout de sa page avant de la mettre en vente.
- Après une mise à jour d'Horizon, relancer `details.py` : il remet la ligne dans `snippets/cart-drawer.liquid`, ou s'arrête si le fichier a changé.
