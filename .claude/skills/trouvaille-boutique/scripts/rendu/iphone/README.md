# Essayer une page sur un vrai Safari d'iPhone (virtuel)

Ni Chromium ni WebKitGTK ne sont un iPhone. GitHub prête gratuitement des Mac (dépôt public, machine standard) où tourne le
simulateur d'Apple : le même Safari, la même règle de lecture automatique, le même écran (« iPhone 16e » = 390×844 points).

- `serveur.mjs` sert une page **enregistrée et nettoyée** (ni adresse de la boutique, ni e-mail, ni clé, ni numéro) et prend les captures.
- `scenario.js` est ajouté à la page : il joue un parcours et raconte l'état de chaque lecteur. `galerie` glisse jusqu'à la vidéo ; `zoom`
  agrandit la 1re photo puis choisit la 2e vignette ; `appui` touche la vidéo ; `fin` la regarde jusqu'au bout puis la touche ; `direct` ouvre la vue agrandie directement sur la vidéo.
- `doigt.mjs` refait le parcours par le pilote officiel d'Apple (`safaridriver`). Le 01/01/2027 il se bloquait après un glissement, le doigt
  virtuel restant posé : préférer `appui` et `direct`.
- `lancer.sh` démarre l'iPhone virtuel et enchaîne le tout ; `.github/workflows/essai-iphone.yml` le lance sur un Mac.

Marche à suivre : préparer le dossier (`pages/`, `t/VERSION/`, `cache/`, `films/`), **vérifier qu'il ne contient rien de privé**, le chiffrer
(`openssl enc -aes-256-cbc -pbkdf2`), pousser `paquet.enc` sur une branche d'essai (`essai-iphone`), puis lancer le workflow depuis `main` avec le
mot de passe, la branche du paquet et la branche où ranger les captures (elle est **remplacée entièrement**, et son nom commence par `essai-`).
Prendre les machines **`macos-26-intel` ou `macos-15-intel`** (iOS 26.2, « iPhone 16e ») : elles démarrent tout de suite, alors que `macos-26` et
`macos-15` peuvent attendre plus d'un quart d'heure puis être annulées. Compter environ 12 minutes pour 2 ou 3 pages et 2 parcours ; `macos-15-intel` n'avait pas fini au bout de 25 minutes (limite du workflow). Certains Mac sont si lents que la page
met 20 secondes à s'ouvrir : lire d'abord les temps du rapport, une capture blanche ne prouve rien. Le paquet est chiffré parce qu'il contient le film et
des fichiers du thème ; les captures, elles, sont publiques.

```
gh api -X POST repos/<compte>/<dépôt>/actions/workflows/essai-iphone.yml/dispatches -f ref=main -f "inputs[cle]=$(cat CLE)" \
  -f "inputs[mac]=macos-26-intel" -f "inputs[pages]=neuf-carte/normal" -f "inputs[scenarios]=galerie appui" \
  -f "inputs[paquet]=essai-iphone" -f "inputs[sortie]=essai-iphone-captures"
```
