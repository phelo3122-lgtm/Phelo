# Portrait peint devant le vrai ciel

La photo du client (son chien, son chat) devient une aquarelle, posée devant le vrai ciel de sa date.
C'est une option possible de la carte du ciel, pas encore proposée sur la fiche (30/12/2026).

![La photo, puis l'affiche](exemple.jpg)

*Photo d'origine : [frame.fusion, CC BY 2.0](https://www.flickr.com/photos/36881690@N07/3461755817), modifiée. Prénom et date
inventés, cadre et mur en images de synthèse. Exemple de travail : sur la boutique, prendre une photo à nous.*

## Faire un portrait
```
pip install numpy pillow opencv-python-headless numba onnxruntime
python3 portrait_ciel.py --photo chien.jpg --noms "Ruby" --phrase "12 ans de câlins" \
    --lat 50.6292 --lon 3.0573 --fuseau Europe/Paris --lieu Lille --date 2014-08-09 --heure 23:00 --sortie ruby.png
```
- `--ville Lille` remplace `--lat`, `--lon`, `--fuseau` et `--lieu` (avec le paquet `geonamescache`).
- `--ambiance` : `nuit` (violet et orange, le plus frappant), `brun` ou `bleu` (les couleurs de la boutique,
  très beaux aussi). `--graine 2` change les taches de peinture.
- `--largeur` : 1240 points pour un essai (30 secondes), 2480 pour imprimer (moins de 2 minutes,
  300 points par pouce en A4, 212 en A3 : regardé de près, les coups de pinceau sont nets). A2 pas encore essayé.
- `--cadre 0.1,0,0.9,0.7` : ne garder qu'une partie de la photo, par exemple la tête et le poitrail (souvent plus beau).
- Un seul portrait à la fois : la découpe demande beaucoup de mémoire.
- Rien n'est envoyé ailleurs : la découpe et la peinture sont calculées sur place. Le modèle de découpe (224 Mo,
  licence MIT) se télécharge une seule fois ; son empreinte est vérifiée.

`decoupe.py` détache le sujet, `peinture.py` contient les filtres (touches de pinceau qui suivent les formes, traits
d'encre, pigment), `portrait_ciel.py` compose l'affiche avec les étoiles de `../carte_du_ciel.py`.

## Ce qui marche, ce qui ne marche pas encore
- **Animaux : très bon rendu** (chiens et chats essayés, poil roux, tigré et noir et blanc).
- **Visages : pas encore assez beau pour être vendu**, le résultat ressemble à une photo filtrée. `--personne` garde le
  teint : écart de couleur de 1 à 2 points sur deux visages inventés, clair et foncé. Sans cette option, le programme
  éclaircit la peau : ne jamais l'oublier pour une personne.
- Photo coupée au ras de la tête : résultat raté, le programme prévient. En demander une autre.
- Toujours regarder l'affiche avant l'impression : oreille coupée, herbe gardée sous l'animal, œil teinté.

## Avant de le vendre
1. Un exemple avec une vraie photo à nous (un animal de l'entourage, avec accord), pas une photo trouvée.
2. Un champ photo sur la fiche (voir « Avec une photo du client » dans `../README.md`) et le texte sur la vie privée :
   la photo sert seulement à l'affiche, puis elle est effacée ; le client confirme qu'il a le droit de l'utiliser.
3. Une affiche d'essai imprimée : les violets sombres peuvent sortir plus ternes sur papier mat.

## Est-ce que ça se vend ?
Relevé le 30/12/2026, dans des résultats de recherche et l'étude AliExpress du robot :
- 10 882 ventes en 30 jours pour les portraits d'animaux sur AliExpress (faits en Chine : à ne pas revendre) ;
- en France : [Popcarte](https://www.popcarte.com/poster-personnalise/animaux-de-compagnie) 24,90 €,
  [MisterGift](https://www.mistergift.fr/products/portrait-de-chat-en-style-aquarelle-tableau-personnalise-aquarelle-chat)
  24,95 € en A4, [C'est Français](https://cestfrancais.fr/collections/affiches-animaux-personnalisees) 29,99 € ;
- [Pablos](https://pablos.co/products/portrait-chien-en-costume-personnalise), qui fait des portraits d'animaux en
  costume : 1 063 avis Trustpilot affichés.

Prix conseillé : **5 € de plus que la carte du ciel** (29,90, 39,90 et 49,90 €), soit environ 4 € de bénéfice en plus par
vente, sans coût d'impression supplémentaire. Aucune de ces boutiques n'a été vue avec le vrai ciel derrière l'animal.

## Vie privée
Une photo de client est une donnée personnelle : jamais dans ce dépôt, jamais dans un service en ligne, effacée après
l'impression.
