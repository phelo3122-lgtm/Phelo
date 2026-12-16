# Réglages réseau du Shopify CLI dans un conteneur Claude (proxy + pas de statistiques).
# Usage : export SHOPIFY_FLAG_STORE=<boutique>.myshopify.com ; source env.sh
export SHOPIFY_CLI_NO_ANALYTICS=1
export SHOPIFY_HTTP_PROXY="$HTTPS_PROXY"
export SHOPIFY_HTTPS_PROXY="$HTTPS_PROXY"
export SHOPIFY_NO_PROXY="localhost,127.0.0.1"
export NODE_USE_ENV_PROXY=1
[ -n "$SHOPIFY_FLAG_STORE" ] || echo "Attention : SHOPIFY_FLAG_STORE n'est pas défini (adresse .myshopify.com de la boutique)."
