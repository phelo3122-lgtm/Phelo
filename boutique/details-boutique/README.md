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
| La vidéo se lance seule | `assets/video-auto.js` | sans son ; rien si le client réduit les animations ou économise ses données ; sa pause est respectée |
| Livraison offerte en haut du panier, « Payer » toujours visible | `snippets/livraison-offerte.liquid` | offerte dès le 1er article : jamais de faux « plus que … € » |
| Panier qui s'ouvre, zoom, photo qui suit la couleur | réglages d'Horizon | déjà dans le thème |
| Avis avec photos, étoiles d'avis | rien pour l'instant | **après les premières commandes**, avec de vrais avis seulement |
| Lot de 2 | rien pour l'instant | remise automatique à créer par l'utilisateur, voir `trouvaille-ventes/references/conversion.md` |

À savoir :
- **« Payer » hors de l'écran** : Horizon 4.5.1 mesure le panier avant de l'avoir rempli. Au premier ajout, sur un petit téléphone, le bouton
  se retrouvait sous l'écran. Les styles de `livraison-offerte.liquid` le corrigent.
- **Premier ajout** : le panier s'ouvrait avec « Votre panier est vide » en transparence, et l'en-tête du site par-dessus celui du panier
  (animation d'Horizon prévue pour un panier déjà ouvert). Même fichier, dernière règle. Pour le revoir : filmer l'ouverture au ralenti.
- **Quantité** : le choix est retiré des deux pages (une affiche = un texte), il reste dans le panier. Sans ça, le prix ne tient pas dans le bouton.
- **Sans JavaScript**, la barre ne s'affiche pas, les dates restent « en 5 à 10 jours ouvrés » et la commande marche.
- **Affiche de naissance** : ajouter le bloc « Bouton qui suit le client » au bout de sa page avant de la mettre en vente.
- Après une mise à jour d'Horizon, relancer `details.py` : il remet la ligne dans `snippets/cart-drawer.liquid`, ou s'arrête si le fichier a changé.
