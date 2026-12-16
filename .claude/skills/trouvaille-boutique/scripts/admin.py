"""Requête Admin GraphQL (lecture) avec la session du Shopify CLI. N'affiche jamais le jeton."""
import json, os, ssl, sys, urllib.request
BOUTIQUE = os.environ.get("SHOPIFY_FLAG_STORE") or sys.exit("Définir SHOPIFY_FLAG_STORE=<boutique>.myshopify.com")
VERSION = os.environ.get("API_VERSION", "2026-10")
def jeton():
    d = json.load(open(os.path.expanduser("~/.config/shopify-cli-kit-nodejs/config.json")))
    s = json.loads(d["sessionStore"])
    for compte in s["accounts.shopify.com"].values():
        for cle, app in compte["applications"].items():
            if cle.startswith(BOUTIQUE + "-"):
                return app["accessToken"], app.get("scopes")
    raise SystemExit("Pas de session pour la boutique : relancer une commande shopify theme.")
def requete(query, variables=None):
    tok, _ = jeton()
    req = urllib.request.Request(
        f"https://{BOUTIQUE}/admin/api/{VERSION}/graphql.json",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + tok})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"http_error": e.code, "body": e.read().decode()[:500]}
if __name__ == "__main__":
    if sys.argv[1:] == ["--scopes"]:
        print(jeton()[1]); sys.exit()
    q = open(sys.argv[1]).read() if os.path.exists(sys.argv[1]) else sys.argv[1]
    print(json.dumps(requete(q), ensure_ascii=False, indent=1))
