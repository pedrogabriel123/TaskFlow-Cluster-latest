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

: "${TASKFLOW_BACKEND_IMAGE:?Configure TASKFLOW_BACKEND_IMAGE no .env}"
: "${TASKFLOW_FRONTEND_IMAGE:?Configure TASKFLOW_FRONTEND_IMAGE no .env}"

# O Dockerfile do backend fica em backend/, mas utiliza a raiz como contexto
# porque copia os diretórios backend/ e seus arquivos a partir desse contexto.
docker build -f backend/Dockerfile -t "$TASKFLOW_BACKEND_IMAGE" .
docker build -t "$TASKFLOW_FRONTEND_IMAGE" ./frontend

docker push "$TASKFLOW_BACKEND_IMAGE"
docker push "$TASKFLOW_FRONTEND_IMAGE"

docker stack deploy --with-registry-auth -c deploy/swarm.yml taskflow
