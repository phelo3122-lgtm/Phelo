# Carrousel « un ciel par moment »

Page plein écran à faire glisser : à chaque glissement, la couleur change derrière un grand arc, l'affiche carte du ciel suivante arrive en 3D et ses vraies étoiles volent d'une affiche à l'autre. Faite le 28/12/2026 pour répondre à « on peut faire ça gratuitement nous aussi ? » (un Reel qui vante un générateur d'images payant). Rien n'a été acheté : la page est du code, les objets sont rendus avec Blender.

**Page d'essai seulement, rien dans la boutique.** Avant toute mise en place : copie non publiée, puis « oui » de l'utilisateur.

## Ce qu'il y a ici

- `page/` : la page. `index.html` (textes et mise en page), `scene.js` (tout le mouvement), `ciels.json` (1 700 étoiles et les constellations des 3 affiches), les images.
- `fabrique/donnees.py ../page` : calcule les 3 ciels et les 3 affiches avec le générateur `boutique/carte-du-ciel/` (même Python que lui). `vide-*.webp` = l'affiche sans étoiles, que la page dessine elle-même ; `affiche-*.webp` = l'affiche complète.
- `fabrique/objets.py` : les 16 objets (cœurs, tasse, lettre, lune, ballon, nuage, tétine, fleur, cadeau…). `pip install bpy scikit-image scipy pillow`, puis `python objets.py rendus tout` et `python objets.py webp rendus ../page`.
- `essais/` : contrôles avec Playwright.

## Changer quelque chose

- **Un moment** (couleurs, objets, positions) : tableau `M` en haut de `scene.js`. Titres et phrases : `#titres` dans `index.html`. Cartes du bas : tableau `CARTES`.
- **Un ciel** : dictionnaire `AFFICHES` de `donnees.py`, puis relancer le script.
- **Les prix** : `#tailles` dans `index.html`. Ils sont écrits en dur : dans la boutique, les prendre dans le produit.

## Comment ça marche

- Le glissement est un vrai défilement horizontal du navigateur (`#rail`, avec arrêt sur chaque moment) : il marche au doigt, à la souris, au clavier et avec les boutons. La scène lit seulement sa position.
- Les objets proches passent plus vite que l'affiche. Leur place est limitée à la zone de l'affiche, pour ne jamais couvrir les textes.
- Le flou de mouvement additionne plusieurs instants de la même image. Si le téléphone ralentit, il y en a moins, puis la définition baisse.
- Chaque texte change de couleur au moment où l'arc passe dessus.
- Sans 3D, ou si une image manque, la page montre l'affiche à plat avec le même carrousel. Les animations s'arrêtent si le téléphone demande moins de mouvement.

## Essais

```
cd essais && python3 serveur.py 8123 ../page &
node etats.js images tel 390 700 2 debut 1@240 1@1500      # au départ, en plein glissement, posé
node etats.js images bas 390 700 1 1@1500 bas              # page entière
node gestes.js tel ; node gestes.js ordi                   # vrais gestes au doigt, à la souris, au clavier
node cas.js calme ; node cas.js lent ; node cas.js coupure ; node cas.js perdue
node cadre.js normal ; node cadre.js manque                # dans un cadre protégé, image manquante
node film.js film 0 12.4                                   # images du film (à découper en 4 processus)
```

`horloge.js` remplace l'horloge du navigateur : sans carte graphique, l'animation serait trop lente pour être jugée ou filmée. Pas encore essayé sur un vrai téléphone : demander si c'est fluide.

## Pour la mettre dans Shopify

À faire dans une section du thème (Liquid + `scene.js` et images dans `assets/`), sur une copie. Points à prévoir : les adresses des images (`asset_url`, la page les lit par `fetch`), le bouton vers la fiche carte du ciel, les prix du produit, l'en-tête du thème au-dessus. Elle remplacerait le film de l'accueil, pas les deux à la fois.
