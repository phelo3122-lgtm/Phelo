"""Lecture/écriture des JSON de thème Shopify (avec le commentaire d'en-tête)."""
import json, sys

def lire(chemin):
    t = open(chemin, encoding="utf-8").read()
    entete = ""
    if t.lstrip().startswith("/*"):
        fin = t.index("*/") + 2
        entete, t = t[:fin], t[fin:]
    return entete, json.loads(t)

def ecrire(chemin, entete, donnees):
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(entete + json.dumps(donnees, ensure_ascii=False, indent=2) + "\n")

if __name__ == "__main__":
    for c in sys.argv[1:]:
        _, d = lire(c)
        print(f"=== {c}")
        secs = d.get("sections", {})
        for k in d.get("order", list(secs)):
            s = secs[k]
            print(f"  {k}  type={s.get('type')}  disabled={s.get('disabled', False)}")
            for b in s.get("block_order", list(s.get("blocks", {}))):
                bb = s.get("blocks", {}).get(b, {})
                sub = bb.get("block_order") or list(bb.get("blocks", {}) or {})
                print(f"     - {b}  type={bb.get('type')}  disabled={bb.get('disabled', False)}  sous-blocs={len(sub)}")
