# Accroches, légendes, hashtags et publication

## Sommaire
1. Accroches (les 2 premières secondes)
2. Texte à l'écran
3. Légende et hashtags
4. Son et musique
5. Publier : rythme, tests, lecture des statistiques
6. Ce qui est interdit (et pourquoi)

## 1. Accroches
L'accroche est le texte affiché dès la première image, avec le produit déjà
visible. Une accroche par vidéo. Pour un même produit, fais **3 versions** avec 3
accroches différentes (`"accroches"` dans `diaporama.py`, ou 3 montages), puis
garde celle qui retient le mieux.

| Angle | Exemples (à adapter au produit) |
|---|---|
| Cadeau | « Le cadeau qui ne fane jamais » · « Idée cadeau à moins de 20 € » · « Pour quelqu'un qui a déjà tout » |
| POV | « POV : tu cherches un cadeau original » · « POV : elle adore les fleurs mais pas qu'elles fanent » |
| Curiosité | « Tout est en briques » · « Devine combien de pièces » |
| Satisfaisant / ASMR | « 1 h de construction en 10 secondes » · « Le bruit des briques » |
| Avant / après | « Une boîte de briques… et 1 h après » · « Ma chambre avant / après » |
| Problème → solution | « Tes fleurs fanent en 5 jours ? Celles-ci jamais » |
| Prix | « Moins de 20 € pour ça ? » |
| Occasion | « Saint-Valentin : l'idée qui change des chocolats » · « Fête des mères : le cadeau qu'elle va garder » |
| Question (fait commenter) | « Tu l'offrirais à qui ? » · « Rouge, rose ou pivoine ? » |

« Attends la fin » seulement si la fin montre vraiment quelque chose de mieux. Sinon
les gens se sentent piégés et quittent la vidéo plus vite la fois suivante.

## 2. Texte à l'écran
- 2 lignes maximum, environ 20 caractères par ligne. Un texte court reste grand et
  lisible sur un téléphone.
- Un seul mot-clé en bleu bébé (`*mot*`), par exemple le bénéfice ou le prix.
- Une idée par plan. Le texte reste affiché au moins 1,5 s.
- Dernier plan : appel à l'action (« Lien en bio », « Dispo en 3 modèles »).
- Orthographe vérifiée. Une faute fait « arnaque » et fait fuir les acheteurs.
- Style `ombre` pour les diaporamas photo, et `bandeau` (cases blanches) pour les
  vraies vidéos : lisible sur n'importe quel fond.

## 3. Légende et hashtags
Formule :
```
[accroche ou question] [1 info utile : modèles, prix, livraison]
👉 Lien en bio
#motclé1 #motclé2 #motclé3 #motclé4
```
Exemple :
> Le cadeau qui ne fane jamais 🌹 3 modèles à construire soi-même, livrés avec leur
> cloche. 👉 Lien en bio
> #cadeauoriginal #ideecadeau #saintvalentin #fleureternelle #trouvaille

- Mets 3 à 5 hashtags précis : produit, occasion, cadre (cadeau, déco) et le nom
  de la boutique. Évite les listes de 20 hashtags.
- Des mots-clés dans la légende et le texte à l'écran aident la recherche TikTok :
  beaucoup de gens y cherchent « idée cadeau » comme sur Google.
- Bio du compte : `Cadeaux et déco qui font plaisir 🎁 | Livraison suivie en France`
  + le lien de la boutique. Le lien cliquable dans la bio dépend du type de compte
  et des règles de TikTok du moment. S'il n'apparaît pas, regarde les réglages du
  compte Entreprise.

## 4. Son et musique
- Avec un **compte Entreprise** (ce qu'il faut pour une boutique), TikTok ne
  propose que les sons de la **Bibliothèque musicale commerciale**, qui sont libres
  pour la pub. Ajoute le son dans l'app au moment de publier : la vidéo sort donc
  des scripts sans musique, ou avec son propre son (ASMR).
- N'ajoute pas toi-même une chanson connue dans le fichier : la vidéo peut être
  rendue muette, retirée ou bloquée en publicité.
- Les bruitages intégrés (`pop`, `clic`, `ding`, `whoosh`) sont fabriqués par le
  script et libres de droits. Une musique ajoutée avec `audio.py` doit venir d'une
  source qui autorise l'usage commercial. Garde une preuve de la licence.
- Le même fichier peut être publié sur Instagram Reels, YouTube Shorts et
  Facebook. Utilise le fichier d'origine, pas celui téléchargé depuis TikTok, qui
  porte un filigrane que les autres réseaux font moins circuler.

## 5. Publier : rythme, tests, statistiques
- Au lancement : 1 vidéo par jour si possible, au moins 3 par semaine. Publie
  plusieurs fois le même produit sous des angles différents.
- Ne supprime pas une vidéo qui a peu de vues. Publie plutôt une nouvelle version
  avec une autre accroche.
- Heures pour commencer : midi (12 h–14 h) et le soir (18 h–22 h). Ajuste ensuite
  avec les statistiques du compte (heures où les abonnés sont actifs).
- Réponds aux commentaires, et aux questions avec une vidéo (« Répondre avec une
  vidéo ») : ça crée de nouvelles vidéos sans chercher d'idées.
- Pour une vidéo qui fait la promotion de la boutique, active le réglage de
  divulgation du contenu commercial (option « Votre marque » dans les réglages de
  publication ; le nom peut varier).

### Lire les résultats après 48 h
| Ce qu'on voit | Ce que ça veut dire | Quoi faire |
|---|---|---|
| Moins de 300 vues | TikTok l'a très peu montrée | Accroche plus forte, produit visible dès l'image 1, republier à une autre heure |
| Beaucoup de vues mais spectateurs partis vite (durée moyenne < 3 s) | L'accroche ne retient pas | Nouvelle accroche, vidéo plus courte, démarrer sur le plus beau plan |
| Bien regardée mais pas de visite du profil | On ne sait pas où acheter | Texte « Lien en bio » à la fin, question en commentaire épinglé |
| Visites du profil mais pas de clics | La bio ne donne pas envie | Bio plus claire, lien visible |
| Clics mais pas de ventes | Le problème est sur la boutique | Voir le skill `trouvaille-ventes` (page produit, prix, confiance) |

## 6. Ce qui est interdit (et pourquoi)
- **Faux avis, fausses réactions, faux « client satisfait »** et **fausse
  urgence** (« plus que 3 en stock » si c'est faux). En France, ce sont des
  pratiques commerciales trompeuses, et TikTok peut supprimer la vidéo ou bloquer
  le compte.
- **Promesses non vérifiées** (« incassable », « 100 % coton », « livré en 48 h »).
- **Marques, logos, personnages** (Lego, Disney, Pokémon…), même juste nommés.
- **Partenariat payé avec un créateur** : la vidéo doit afficher « Publicité » ou
  « Collaboration commerciale » (loi sur l'influence commerciale de 2023). Une
  image de personne retouchée ou générée par l'IA doit être signalée comme telle.
- **Personnes filmées sans accord**, et mineurs sans l'accord des parents.
