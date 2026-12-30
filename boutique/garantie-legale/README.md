# Notice européenne sur la garantie légale

Obligatoire depuis le 27 septembre 2026 pour tous les vendeurs, en ligne aussi
([économie.gouv.fr](https://www.economie.gouv.fr/node/3243617)).

- `assets/notice-garantie-legale.svg` : fichier officiel français en couleur (`GS_2025.08273_01_FR 1.svg`),
  téléchargé le 30/12/2026 sur la
  [page de la Commission européenne](https://commission.europa.eu/publications/practical-guidelines-and-high-resolution-vector-files-eu-notice-and-label-product-guarantees_en).
  Identique à l'original, sauf le nom. **Ne jamais le modifier** (couleurs, texte, QR code, proportions).
  Empreinte SHA-256 : `201ae78e8e13a61583fda49c62cb6a153eb21b05b162a23ea26764b4c7d807d2`.
- `blocks/garantie-legale.liquid` : bloc du thème qui l'affiche dans la ligne « Vos droits de garantie légale »
  de la page produit.

Règles du guide officiel pour un site (partie 2.3) : version en couleur, notice complète au premier clic, toujours
lisible à la taille affichée (d'où la largeur de 620 px à faire glisser sur téléphone), et un lien cliquable vers la
même page que le QR code. Le guide demande aussi de la mettre dans l'**e-mail de confirmation de commande**
(Shopify : **Paramètres** → **Notifications**), à faire avant l'ouverture.
