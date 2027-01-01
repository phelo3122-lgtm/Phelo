# Essayer une page sur un vrai Safari d'iPhone (virtuel)

Ni Chromium ni WebKitGTK ne sont un iPhone. GitHub prête gratuitement des Mac (dépôt public, machine standard) où tourne le
simulateur d'Apple : le même Safari, la même règle de lecture automatique, le même écran (« iPhone 16e » = 390×844 points).

- `serveur.mjs` sert une page **enregistrée et nettoyée** (ni adresse de la boutique, ni e-mail, ni clé, ni numéro) et prend les captures.
- `scenario.js` est ajouté à la page : il glisse jusqu'à la vidéo, ouvre la vue agrandie, et raconte l'état de chaque lecteur.
- `doigt.mjs` refait le parcours avec de vrais appuis, par le pilote officiel d'Apple (`safaridriver`).
- `lancer.sh` démarre l'iPhone virtuel et enchaîne le tout ; `.github/workflows/essai-iphone.yml` le lance sur un Mac.

Marche à suivre : préparer le dossier (`pages/`, `t/VERSION/`, `cache/`, `films/`), **vérifier qu'il ne contient rien de privé**, le chiffrer
(`openssl enc -aes-256-cbc -pbkdf2`), pousser `paquet.enc` sur la branche `essai-iphone`, lancer le workflow sur cette branche avec le mot de
passe, puis lire `resultat/` sur la même branche. Le paquet est chiffré parce qu'il contient le film et des fichiers du thème ; les captures, elles, sont publiques.
