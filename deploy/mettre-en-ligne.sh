#!/usr/bin/env bash
# Met le site en ligne : vérifie, construit ici, envoie les fichiers, remplace le conteneur, puis contrôle le résultat.
# Réglages dans deploy/.env (modèle : .env.example). Le serveur ne reçoit ni le code du labo, ni accès à GitHub.
#   deploy/mettre-en-ligne.sh            met en ligne
#   deploy/mettre-en-ligne.sh --retour   remet la version précédente
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f deploy/.env ] || { echo "Il manque deploy/.env : copier deploy/.env.example." >&2; exit 1; }
set -a; . deploy/.env; set +a
: "${DOMAINE:?}" "${SERVEUR:?}" "${CLE:?}" "${DOSSIER:?}" "${PORT:=8090}"
[[ $DOMAINE =~ ^[a-z0-9.-]+$ && $DOSSIER =~ ^[A-Za-z0-9/_.-]+$ && $PORT =~ ^[0-9]+$ ]] || { echo "Réglage inattendu dans deploy/.env" >&2; exit 1; }
distant() { ssh -i "$CLE" -o BatchMode=yes -o ConnectTimeout=10 "$SERVEUR" "$@"; }

if [ "${1:-}" = --retour ]; then
  distant "cd $DOSSIER && docker image inspect playbook-site:precedent >/dev/null && docker tag playbook-site:precedent playbook-site:actuel && docker compose up -d --no-build --wait"
else
  python3 scripts/check_content.py
  npm --prefix site ci --no-fund --no-audit
  npm --prefix site test
  SITE_URL="https://$DOMAINE" SITE_BASE=/ npm --prefix site run build
  distant "mkdir -p $DOSSIER/site"
  rsync -az --delete --chmod=D755,F644 -e "ssh -i '$CLE' -o BatchMode=yes" site/dist/ "$SERVEUR:$DOSSIER/site/"
  rsync -az --chmod=F644 -e "ssh -i '$CLE' -o BatchMode=yes" deploy/{Dockerfile,nginx.conf,compose.yaml} "$SERVEUR:$DOSSIER/"
  distant "cd $DOSSIER && printf 'DOMAINE=%s\nPORT=%s\n' '$DOMAINE' '$PORT' > .env \
    && { docker tag playbook-site:actuel playbook-site:precedent 2>/dev/null || true; } && docker compose up -d --build --wait"
fi
distant "curl -fsS -o /dev/null -H 'Host: $DOMAINE' http://127.0.0.1:$PORT/ && docker compose -f $DOSSIER/compose.yaml ps --format '{{.Name}} : {{.Status}}'"
curl -fsS -o /dev/null -w "https://$DOMAINE : %{http_code}\n" "https://$DOMAINE/" || echo "Le conteneur tourne, mais l'adresse publique ne répond pas encore (tunnel ou DNS)."
