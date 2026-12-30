# Format « Fichier à imprimer »

Pourquoi : une affiche imprimée oblige à payer l'imprimeur avant d'être payé par Shopify (environ une semaine à avancer).
Un fichier envoyé par e-mail ne coûte rien à fabriquer ni à envoyer : il peut être vendu sans argent de départ.

| | Prix | Il reste (Urssaf à 21,2 %, le cas le plus cher) |
|---|---|---|
| Carte du ciel | 12,90 € | environ 9,48 € |
| Portrait d'animal | 17,90 € | environ 13,27 € |

## Dans la boutique

- 4e valeur du choix « Format », toujours la dernière : on ne la prend pas par erreur. Variante **sans livraison**
  (`"numerique": true` dans `fiche-shopify.json`) : c'est ce réglage que lisent tous les blocs ci-dessous.
- `assets/selon-format.js` : quand le client change de format, montre les bons textes et les bonnes cases. Un seul format en
  vente : il ne touche à rien, le serveur a déjà choisi.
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

## Ouvrir avec le fichier seul

Si l'utilisateur n'a pas encore 11 à 22 € de côté pour payer l'imprimeur : retirer les 9 variantes imprimées et le visuel des
tailles des deux fiches, garder « Fichier à imprimer ». La page a été essayée dans ce cas. `fiche.py` recrée les variantes
imprimées ensuite, avec leurs prix.
