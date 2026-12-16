"""Affiche le schéma (réglages et blocs acceptés) d'une section ou d'un bloc Liquid."""
import json, re, sys
for chemin in sys.argv[1:]:
    t = open(chemin, encoding="utf-8").read()
    m = re.search(r"{%-?\s*schema\s*-?%}(.*?){%-?\s*endschema\s*-?%}", t, re.S)
    print(f"=== {chemin}")
    if not m:
        print("  (pas de schéma)"); continue
    s = json.loads(m.group(1))
    print("  name:", s.get("name"), "| blocks:", [b.get("type") for b in s.get("blocks", [])][:30])
    for r in s.get("settings", []):
        if r.get("type") in ("header", "paragraph"):
            continue
        opts = [o.get("value") for o in r.get("options", [])] if r.get("options") else ""
        print(f"  - {r.get('id')} ({r.get('type')}) défaut={json.dumps(r.get('default'), ensure_ascii=False)[:60]} {opts if opts else ''} {('visible_if=' + r['visible_if']) if r.get('visible_if') else ''}")
