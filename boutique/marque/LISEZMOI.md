# Marque Trouvaille

Couleurs depuis le 21/12/2026 :

| Nom | Code | Usage |
|---|---|---|
| Brun chocolat | `#3B2418` | textes, titres, logo, bandeau du haut |
| Crème | `#F6EEE3` | fond des pages |
| Sable | `#EADDCB` | fonds des photos et des blocs, modèle choisi, pied de page |
| Bleu bébé | `#9CC4E8` | **seule couleur vive** : boutons d'achat, prix, mot clé (texte brun dessus) |

Brun secondaire `#6B4F3A`, traits fins `#E3D5C3`.

Contrastes :
- brun sur crème : environ 12,6:1 ;
- brun sur bleu bébé : environ 7,9:1 ;
- blanc sur bleu bébé : environ 1,7:1, illisible, à ne jamais utiliser ;
- bleu bébé en texte sur le crème : environ 1,6:1, à ne jamais utiliser. Sur le crème, il sert de surligneur.

Logos (police Poppins Bold, licence OFL) :
- `trouvaille-logo-brun.png` (1200×360, fond transparent) : en-tête de la boutique, fonds clairs ;
- `trouvaille-logo-creme.png` : même logo pour les fonds bruns ou foncés ;
- `trouvaille-carre-brun.png` (1000×1000) : icône d'onglet, photo de profil TikTok et Instagram.

Bannière de l'accueil : `banniere-trouvaille-brun.png` (2000×1200, source `banniere.html`). Elle est en sable clair, pour un titre brun lisible par-dessus, sans voile sombre. La couleur vive reste pour le bouton.

Pour les refaire : modifier `logo.html` ou `banniere.html`, puis lancer `node boutique/marque/rendu.js`. Chaque nouvelle version doit avoir un nouveau nom de fichier avant d'être envoyée à Shopify.
