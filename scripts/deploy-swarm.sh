#!/usr/bin/env bash
set -euo pipefail
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$RAIZ"
if [[ ! -f .env ]]; then
  echo "Arquivo .env não encontrado. Copie .env.example para .env e configure as credenciais." >&2
  exit 1
fi
set -a
# shellcheck disable=SC1091
source ./.env
set +a
: "${TASKFLOW_IMAGE:?Configure TASKFLOW_IMAGE no .env}"
: "${TASKFLOW_FRONTEND_IMAGE:?Configure TASKFLOW_FRONTEND_IMAGE no .env}"
docker build -t "$TASKFLOW_IMAGE" .
docker build -t "$TASKFLOW_FRONTEND_IMAGE" ./frontend
docker push "$TASKFLOW_IMAGE"
docker push "$TASKFLOW_FRONTEND_IMAGE"
docker stack deploy --with-registry-auth -c deploy/swarm.yml taskflow
