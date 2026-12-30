# Format « Fichier à imprimer »

**De côté depuis le 30/12/2026 au soir.** L'utilisateur pense que ce n'est pas le meilleur produit, et aucun chiffre trouvé ne montre
que les fichiers se vendent mieux que les affiches : la vraie affiche est donc seule en vente. Tout est prêt si on change d'avis.

L'idée : une affiche imprimée oblige à payer l'imprimeur avant d'être payé par Shopify (6 à 12 jours à avancer). Un fichier envoyé
par e-mail ne coûte rien à fabriquer ni à envoyer.

| | Prix | Il reste (Urssaf à 21,2 %, le cas le plus cher) |
|---|---|---|
| Carte du ciel | 12,90 € | environ 9,48 € |
| Portrait d'animal | 17,90 € | environ 13,27 € |

## Dans la boutique

- 4e valeur du choix « Format », toujours la dernière : on ne la prend pas par erreur. Variante **sans livraison**
  (`"numerique": true` dans `fiche-shopify.json`) : c'est ce réglage que lisent tous les blocs ci-dessous.
- `assets/selon-format.js` : quand le client change de format, montre les bons textes et les bonnes cases. Un seul format en
  vente : il ne touche à rien, le serveur a déjà choisi.
- Aucun fichier en vente : les blocs n'écrivent rien sur le fichier dans la page.
- `blocks/selon-format.liquid` : un texte pour l'affiche, un pour le fichier. « Invitation » : phrase avec le prix du fichier,
  lu dans la fiche (`[prix]`).
- `blocks/accord-client.liquid` : les cases à cocher. Pour un fichier, il en faut deux : informations relues, et accord demandé
  par la loi (Code de la consommation, L221-28 13°). Ce que le client coche est écrit dans sa commande : c'est la preuve.
- Aussi adaptés : `date-limite`, `garantie-legale` (la notice européenne ne parle que des biens) et l'aperçu en direct, qui
  porte le mot « aperçu » tant que c'est le fichier qui est choisi (une capture d'écran remplacerait le fichier payé).

## À chaque commande

1. Carte du ciel : `commande.py … --taille "Fichier à imprimer" --sortie DOSSIER/1001`.
   Portrait : `commande_portrait.py … --taille "Fichier à imprimer" --sortie DOSSIER/1001`, aperçu d'abord, fichiers après le « oui ».
2. Trois fichiers sortent : PDF A4, PDF A3, JPG. Moins de 17 Mo en tout, ils partent dans un seul e-mail.
3. Envoyer le message 13 (carte du ciel) ou 14 (portrait) de
   `.claude/skills/trouvaille-ventes/references/service-client.md` : il contient la confirmation demandée par la loi.
4. Supprimer les fichiers et la photo du client ensuite. Rien d'un client dans ce dépôt, il est public.

## Le remettre en vente (avec l'accord de l'utilisateur)

1. Dans `boutique/produits/carte-du-ciel/fiche-shopify.json` et `…/portrait-animal/fiche-shopify.json`, vider la liste
   `"en_attente"`, puis lancer `fiche.py` avec `--appliquer` : les variantes, l'image, la balise et les textes reviennent.
2. Accueil et bandeau : `textes_ouverture.py <dossier du thème> --fichier`.
3. Pages produit : rien à faire, les blocs ci-dessus écrivent les textes du fichier dès qu'une variante sans livraison existe.
4. Textes légaux : `git checkout c81bf60 -- boutique/pages boutique/outils/pages-legales/index.html` (regarder d'abord ce qui a changé
   depuis), puis mettre à jour la page privée « Tes pages légales ». Sans ces textes, ne pas vendre de fichier.
5. Demander à l'Urssaf dans quelle case déclarer un fichier (voir `legal.md`).
