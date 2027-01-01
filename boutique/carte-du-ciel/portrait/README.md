# Portrait d'animal peint devant le vrai ciel

La photo du client (son chien, son chat) devient une aquarelle, posée devant le vrai ciel de sa date.
Produit en brouillon dans Shopify depuis le 30/12/2026 : « Portrait d'animal personnalisé sous les vraies étoiles ».

![La photo, puis l'affiche](exemple.jpg)

*Photo d'origine : [frame.fusion, CC BY 2.0](https://www.flickr.com/photos/36881690@N07/3461755817), modifiée. Nom et date
inventés, cadre et mur en images de synthèse.*

## Traiter une commande
1. Télécharger la photo depuis la commande Shopify (ligne « Photo ») dans un dossier **hors de ce dépôt**.
2. Essai en 30 secondes, pour choisir le cadre et la couleur :
   ```
   python3 commande_portrait.py --photo CLIENT/1001.jpg --nom "Caramel" --date "18/06/2022" --heure "23h30" \
       --ville "Nantes, France" --phrase "Le soir où tu as choisi le canapé" --couleur "Bleu" --taille "30×42 cm" \
       --sortie CLIENT/1001 --essai
   ```
   Date, heure et ville comme le client les a écrites : elles sont lues par le même code que la carte du ciel (il faut
   Node). En cas de doute, rien n'est fabriqué et le programme dit quoi demander.
3. Regarder l'aperçu de près : oreilles, yeux, herbe gardée sous l'animal, bas de l'image. `--cadre 0.4,0,0.9,0.75` ne
   garde que la tête et le poitrail (souvent le plus beau), `--graine 2` change les taches de peinture.
4. Refaire sans `--essai` : `1001-apercu.jpg` pour le client et `1001-impression.png` pour l'imprimeur. L'aperçu est une
   réduction du fichier d'impression : le client valide exactement ce qui sera imprimé.
5. Envoyer l'aperçu (messages 9 à 12 de `service-client.md`), au plus tard 2 jours ouvrés après la commande.
   **Rien n'est commandé chez l'imprimeur avant son « oui » écrit** : un refus ne coûte alors que les frais de carte.
6. Après la livraison, supprimer nos copies de la photo et des deux fichiers.

**Commande « Fichier à imprimer »** (format de côté depuis le 30/12/2026) : même chose avec `--taille "Fichier à imprimer"`. L'aperçu porte alors le mot « aperçu »
en travers de l'image (sinon le client aurait déjà tout), et trois fichiers sortent : `1001-portrait-A4.pdf`,
`1001-portrait-A3.pdf` et `1001-portrait.jpg`. Les envoyer seulement après le « oui », avec le message 14.

Première installation : `pip install numpy pillow opencv-python-headless numba onnxruntime`. Un seul portrait à la fois :
la découpe demande environ 8 Go de mémoire. Rien n'est envoyé ailleurs : le modèle de découpe (224 Mo, licence MIT) se
télécharge une seule fois, son empreinte est vérifiée, et tout est calculé sur place.

`decoupe.py` détache l'animal (sans les petits morceaux à côté, ni la couleur du fond qui déteint sur le contour),
`peinture.py` contient les filtres, `portrait_ciel.py` compose l'affiche avec les étoiles de `../carte_du_ciel.py`,
`photos.py` refait les photos de vente. La peinture est faite en 2480 points de large (A4 à 300 points par pouce) ; pour
l'A3 et l'A2 elle est agrandie, et les textes sont redessinés nets. A2 essayé en entier (4961 × 7016 points, moins de
2 minutes) à partir d'une photo de 1024 points : vu de près, cela reste une belle aquarelle. Pas encore imprimé.

## La page du produit
`fiche/` contient deux blocs pour le thème (en ligne depuis le 01/01/2027, avec le modèle
`../../produits/portrait-animal/product.portrait-animal.json`) :
- `photo-client` : la case pour envoyer la photo. Elle la remet droite, la réduit à 3000 points et enlève la position GPS
  avant l'envoi ; elle refuse une photo trop petite ou illisible, et prévient si la photo n'est pas arrivée au panier.
- `lien-produit` : une petite carte vers un autre produit, utilisée sur la carte du ciel. Elle reste invisible tant que
  le portrait est en brouillon : Shopify le dit « disponible », mais ne donne ni sa photo ni son prix. Sans photo ou sans
  prix, rien ne s'affiche (jusqu'au 01/01/2027, la page montrait « Liquid error » et « Dès » tout seul).

## Ce qui marche, ce qui ne marche pas encore
- **Chiens et chats : très bon rendu** (poil roux, tigré, noir et feu, noir et blanc), aussi à plusieurs sur la même photo
  (essai avec cinq chiots). Pour un autre animal, demander la photo avant la commande.
- **Chien tout blanc à l'ombre : raté** en ciel violet (poil violacé, yeux trop sombres). Essayer le ciel bleu ou brun,
  sinon demander une autre photo.
- **Visages : pas encore assez beau pour être vendu**, le résultat ressemble à une photo filtrée. `--personne` (dans
  `portrait_ciel.py`) garde le teint : ne jamais l'oublier pour une personne.
- Photo coupée au ras de la tête : résultat raté, le programme prévient. En demander une autre.

## Avant de le mettre en vente
1. **La page avec la case photo est en ligne** depuis le 01/01/2027 (« oui » de l'utilisateur) ; le produit reste en brouillon.
   La correction de l'ajout lent aussi (`../../details-boutique/README.md`) : une photo met parfois plusieurs secondes à
   partir, et deux appuis faisaient deux portraits.
2. **Commande d'essai sur la boutique** : vérifier que la photo arrive bien dans la commande. L'envoi du fichier dépend de
   Shopify et n'a pu être essayé que sur une copie de la page.
3. **Pas d'affiche d'essai** (décision du 30/12/2026). La première vraie commande dit ce que
   valent les couleurs : les violets sombres peuvent sortir plus ternes sur papier mat. Le mieux est que ce premier client soit un
   proche, au prix normal.
4. Mieux : remplacer les exemples par un vrai animal de l'entourage, avec accord. Les photos actuelles sont libres pour
   un usage commercial (CC BY 2.0) et leurs auteurs sont cités dans la description du produit : ne pas enlever cette ligne.
5. Deux affiches personnalisées en vente au maximum : la carte du ciel et celle-ci. L'affiche de naissance attend.

## Est-ce que ça se vend ?
Relevé le 30/12/2026, dans des résultats de recherche et l'étude AliExpress du robot :
- 10 882 ventes en 30 jours pour les portraits d'animaux sur AliExpress (faits en Chine : à ne pas revendre) ;
- en France : [Popcarte](https://www.popcarte.com/poster-personnalise/animaux-de-compagnie) 24,90 €,
  [MisterGift](https://www.mistergift.fr/products/portrait-de-chat-en-style-aquarelle-tableau-personnalise-aquarelle-chat)
  24,95 € en A4, [C'est Français](https://cestfrancais.fr/collections/affiches-animaux-personnalisees) 29,99 € ;
- [Pablos](https://pablos.co/products/portrait-chien-en-costume-personnalise), qui fait des portraits d'animaux en
  costume : 1 063 avis Trustpilot affichés.

| Taille | Prix | Coût livré, TVA comprise | Bénéfice sans publicité |
|---|---|---|---|
| 21 × 30 cm | 29,90 € | 10,74 € | 14,26 € |
| 30 × 42 cm | 39,90 € | 14,34 € | 19,12 € |
| 42 × 59 cm | 49,90 € | 17,34 € | 24,58 € |
| Fichier à imprimer (de côté) | 17,90 € | 0 € | environ 13,27 € |

Aucune de ces boutiques n'a été vue avec le vrai ciel derrière l'animal.

## Vie privée
Une photo de client est une donnée personnelle : jamais dans ce dépôt, jamais publiée, jamais donnée à un générateur
d'images en ligne. Nos copies sont supprimées après la livraison. **Celle jointe à la commande reste chez Shopify** : la
page du produit le dit, ne pas promettre qu'elle est effacée.
