#!/bin/bash
# Sur un Mac (GitHub Actions) : démarre un iPhone virtuel, y ouvre les pages d'essai, photographie et note tout.
# bash lancer.sh DOSSIER SORTIE "iPhone 16e" "neuf-carte/normal neuf-carte/erreur …" "galerie zoom appui direct" [doigt]
set -u; ICI=$(cd "$(dirname "$0")" && pwd); D=$1; SORTIE=$2; MODELE=$3; PAGES=$4; SCENARIOS=${5:-galerie zoom}; DOIGT=${6:-}; PORT=8123; mkdir -p "$SORTIE"
UDID=$(xcrun simctl list devices available -j | python3 -c "
import json,sys
l=[(v.split('.')[-1],d['udid'],d['name']) for v,t in json.load(sys.stdin)['devices'].items() for d in t if 'iOS' in v]
print('\n'.join(map(str,l)),file=sys.stderr)
bon=sorted([x for x in l if x[2]=='$MODELE'],reverse=True); print((bon or sorted(l,reverse=True))[0][1])" 2> "$SORTIE/appareils.txt")
echo "appareil : $UDID"; grep "$UDID" "$SORTIE/appareils.txt"; SECONDS=0
xcrun simctl boot "$UDID"; xcrun simctl bootstatus "$UDID" -b > /dev/null; echo "iPhone prêt en $SECONDS s"
# juste après le démarrage, l'iPhone virtuel range encore ses affaires et tout rame : on attend que le Mac se calme (3 minutes au plus)
for i in $(seq 1 18); do CHARGE=$(sysctl -n vm.loadavg | tr "," "." | awk '{print int($2)}'); [ "$CHARGE" -lt 5 ] && break; sleep 10; done; echo "calme après $SECONDS s (charge $CHARGE)"
node "$ICI/serveur.mjs" "$D" $PORT "$SORTIE" "$UDID" > "$SORTIE/serveur.txt" 2>&1 & SERVEUR=$!; sleep 1
for p in $PAGES; do for sc in $SCENARIOS; do rm -f "$SORTIE/.fini"; xcrun simctl openurl "$UDID" "http://localhost:$PORT/page/$p?scenario=$sc"; n=0; while [ ! -f "$SORTIE/.fini" ] && [ $n -lt 110 ]; do sleep 1; n=$((n+1)); done; echo "$p $sc : $([ -f "$SORTIE/.fini" ] && echo fini || echo 'pas fini') en $n s"
  [ -f "$SORTIE/.fini" ] || xcrun simctl io "$UDID" screenshot --type=jpeg "$SORTIE/bloque-${p//\//-}-$sc.jpg"; done; done
if [ -n "$DOIGT" ]; then sudo safaridriver --enable; safaridriver -p 4444 > "$SORTIE/safaridriver.txt" 2>&1 & PILOTE=$!; sleep 2; node "$ICI/doigt.mjs" "$UDID" $PORT "$SORTIE" $PAGES & D1=$!; ( sleep 240; kill $D1 2>/dev/null ) & wait $D1; kill $PILOTE 2>/dev/null; fi
kill $SERVEUR; rm -f "$SORTIE/.fini"; for f in "$SORTIE"/*.jpg; do sips -Z 1300 "$f" > /dev/null 2>&1; done; ls "$SORTIE"
