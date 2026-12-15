# TaskFlow Cluster — Roteiro de instalação no laboratório

**Versão das imagens:** 1.0.0  
**Registro:** Docker Hub  
**Namespace:** `pedrog203`

## 1. Imagens oficiais

| Componente | Imagem |
|---|---|
| Backend — API, Publisher e Workers | `pedrog203/taskflow-cluster-backend:1.0.0` |
| Frontend | `pedrog203/taskflow-cluster-frontend:1.0.0` |

Repositórios:

- https://hub.docker.com/r/pedrog203/taskflow-cluster-backend
- https://hub.docker.com/r/pedrog203/taskflow-cluster-frontend

As imagens são públicas. Não é necessário executar `docker build` ou `docker push` no laboratório.

## 2. Arquitetura esperada

O Docker Swarm executará:

| Serviço | Réplicas |
|---|---:|
| API | 1 |
| Publisher | 1 |
| Worker | 2 |
| Frontend | 1 |
| **Total** | **5** |

Serviços externos ao Swarm:

- PostgreSQL.
- RabbitMQ.
- Redis.

Todos os nós que executarem os serviços da aplicação devem possuir conectividade de rede com os serviços externos.

## 3. Informações que o administrador deve fornecer

Antes da implantação, obter os seguintes dados.

### 3.1. Cluster

| Informação | Valor |
|---|---|
| IP do manager | A preencher |
| IPs dos workers | A preencher |
| Nome da rede overlay | `taskflow_cluster_rede` |
| Porta frontend | `8080` |
| Porta API | `8000` |

### 3.2. PostgreSQL

| Variável | Valor |
|---|---|
| `POSTGRES_HOST` | Endereço do servidor |
| `POSTGRES_PORT` | `5432` ou porta fornecida |
| `POSTGRES_DB` | Nome do banco |
| `POSTGRES_USER` | Usuário |
| `POSTGRES_PASSWORD` | Senha |

O usuário precisa possuir permissões suficientes para a aplicação criar e atualizar as tabelas necessárias.

### 3.3. RabbitMQ

| Variável | Valor |
|---|---|
| `RABBITMQ_HOST` | Endereço do servidor |
| `RABBITMQ_PORT` | `5672` ou porta fornecida |
| `RABBITMQ_USER` | Usuário |
| `RABBITMQ_PASSWORD` | Senha |
| `RABBITMQ_QUEUE` | `taskflow.tasks` |
| `RABBITMQ_VHOST` | `/` ou vhost fornecido |

O usuário precisa ter permissões de leitura, escrita e configuração necessárias para as filas utilizadas pela aplicação.

### 3.4. Redis

| Variável | Valor |
|---|---|
| `REDIS_ENABLED` | `true` |
| `REDIS_HOST` | Endereço do servidor |
| `REDIS_PORT` | `6379` ou porta fornecida |
| `REDIS_USER` | Usuário, se aplicável |
| `REDIS_PASSWORD` | Senha, se aplicável |
| `REDIS_DB` | `0` |
| `REDIS_CACHE_TTL` | `30` |
| `REDIS_TIMEOUT` | `0.5` |

Se o Redis não utilizar autenticação, deixar `REDIS_USER` e `REDIS_PASSWORD` vazios.

## 4. Preparação do cluster

Os comandos desta seção devem ser executados no nó manager.

### 4.1. Verificar o estado do Swarm

```bash
docker info --format '{{.Swarm.LocalNodeState}}'
```

Resultado esperado:

```text
active
```

Consultar os nós:

```bash
docker node ls
```

Todos os nós que participarão da implantação devem estar disponíveis (`Ready`) e ativos (`Active`).

### 4.2. Criar a rede overlay

Verificar se a rede existe:

```bash
docker network inspect taskflow_cluster_rede
```

Se não existir, criar:

```bash
docker network create \
  --driver overlay \
  --attachable \
  taskflow_cluster_rede
```

Verificar:

```bash
docker network inspect taskflow_cluster_rede
```

A rede deve possuir o driver `overlay`.

## 5. Verificar conectividade com os serviços externos

Executar testes de conectividade a partir dos nós que executarão os containers.

Substituir os endereços pelos valores fornecidos pelo administrador.

```bash
nc -vz -w 5 IP_POSTGRES 5432
nc -vz -w 5 IP_RABBITMQ 5672
nc -vz -w 5 IP_REDIS 6379
```

Se as portas fornecidas forem diferentes, ajustar os comandos.

Esses testes verificam conectividade TCP. Eles não comprovam que usuário, senha, banco, vhost ou permissões estejam corretos.

A autenticação deverá ser validada pela aplicação ou por ferramentas específicas dos respectivos serviços.

## 6. Preparar a configuração da aplicação

Na máquina que possui a pasta do projeto, ou em uma pasta de implantação contendo `deploy/swarm.yml` e `.env`, criar o arquivo de configuração:

```bash
cp .env.example .env
```

Editar:

```bash
nano .env
```

Preencher o arquivo com os valores reais fornecidos pelo administrador.

### 6.1. Modelo do arquivo `.env`

```env
# PostgreSQL externo
POSTGRES_HOST=IP_POSTGRES
POSTGRES_PORT=5432
POSTGRES_DB=NOME_DO_BANCO
POSTGRES_USER=USUARIO_POSTGRES
POSTGRES_PASSWORD=SENHA_POSTGRES

# RabbitMQ externo
RABBITMQ_HOST=IP_RABBITMQ
RABBITMQ_PORT=5672
RABBITMQ_USER=USUARIO_RABBITMQ
RABBITMQ_PASSWORD=SENHA_RABBITMQ
RABBITMQ_QUEUE=taskflow.tasks
RABBITMQ_VHOST=/

# Redis externo
REDIS_ENABLED=true
REDIS_HOST=IP_REDIS
REDIS_PORT=6379
REDIS_USER=
REDIS_PASSWORD=
REDIS_DB=0
REDIS_CACHE_TTL=30
REDIS_TIMEOUT=0.5

# Imagens publicadas no Docker Hub
TASKFLOW_IMAGE=pedrog203/taskflow-cluster-backend:1.0.0
TASKFLOW_FRONTEND_IMAGE=pedrog203/taskflow-cluster-frontend:1.0.0
```

Substituir todos os valores ilustrativos pelos dados reais.

**Não utilizar literalmente `IP_POSTGRES`, `SENHA_POSTGRES` ou outros valores de exemplo.**

Não compartilhar o arquivo `.env` por e-mail, mensagens públicas ou repositórios Git.

## 7. Preparar a implantação no manager

Na máquina que contém os arquivos `deploy/swarm.yml` e `.env`, acessar a pasta raiz do projeto:

```bash
cd CAMINHO/TaskFlow-Cluster-limpo
```

Carregar as variáveis:

```bash
set -a
source .env
set +a
```

Verificar se as variáveis obrigatórias estão preenchidas, sem exibir as senhas:

```bash
: "${POSTGRES_HOST:?POSTGRES_HOST não configurado}"
: "${POSTGRES_DB:?POSTGRES_DB não configurado}"
: "${POSTGRES_USER:?POSTGRES_USER não configurado}"
: "${POSTGRES_PASSWORD:?POSTGRES_PASSWORD não configurado}"

: "${RABBITMQ_HOST:?RABBITMQ_HOST não configurado}"
: "${RABBITMQ_USER:?RABBITMQ_USER não configurado}"
: "${RABBITMQ_PASSWORD:?RABBITMQ_PASSWORD não configurado}"

: "${REDIS_HOST:?REDIS_HOST não configurado}"

: "${TASKFLOW_IMAGE:?TASKFLOW_IMAGE não configurado}"
: "${TASKFLOW_FRONTEND_IMAGE:?TASKFLOW_FRONTEND_IMAGE não configurado}"
```

Validar a configuração da stack:

```bash
docker stack config -c deploy/swarm.yml
```

Se houver erro, corrigir antes de continuar.

## 8. Baixar as imagens

Como os repositórios são públicos, não é necessário autenticar no Docker Hub para realizar os downloads.

No manager, executar:

```bash
docker pull pedrog203/taskflow-cluster-backend:1.0.0
docker pull pedrog203/taskflow-cluster-frontend:1.0.0
```

O Swarm também poderá baixar as imagens automaticamente nos nós que precisarem executá-las.

Se houver restrição de acesso ao Docker Hub, verificar a conectividade e as políticas de rede do laboratório.

## 9. Implantar a aplicação

Com as variáveis carregadas, a rede criada e os serviços externos disponíveis, executar no manager:

```bash
docker stack deploy \
  --with-registry-auth \
  -c deploy/swarm.yml \
  taskflow
```

O comando cria ou atualiza os serviços da stack `taskflow`.

## 10. Acompanhar a implantação

Consultar os serviços:

```bash
docker stack services taskflow
```

Resultado esperado:

| Serviço | Réplicas desejadas |
|---|---:|
| `taskflow_api` | 1/1 |
| `taskflow_publisher` | 1/1 |
| `taskflow_worker` | 2/2 |
| `taskflow_frontend` | 1/1 |

Consultar as tarefas:

```bash
docker stack ps taskflow
```

Consultar os logs individualmente:

```bash
docker service logs -f taskflow_api
```

```bash
docker service logs -f taskflow_publisher
```

```bash
docker service logs -f taskflow_worker
```

```bash
docker service logs -f taskflow_frontend
```

Para sair do acompanhamento dos logs, pressionar `Ctrl + C`. Isso não interrompe os serviços.

## 11. Acessar a aplicação

Substituir `IP_DO_CLUSTER` pelo IP acessível do manager ou endereço disponibilizado pelo administrador.

| Componente | Endereço |
|---|---|
| Frontend | `http://IP_DO_CLUSTER:8080` |
| API | `http://IP_DO_CLUSTER:8000` |
| Documentação OpenAPI | `http://IP_DO_CLUSTER:8000/docs` |
| Health da API | `http://IP_DO_CLUSTER:8000/health` |

A porta `8080` atende ao frontend e a porta `8000` atende à API.

O administrador deve garantir que as regras de firewall e de rede permitam os acessos necessários.

## 12. Validação funcional da aplicação

Após os serviços atingirem as réplicas esperadas:

1. Abrir o frontend no navegador.
2. Consultar o health da API.
3. Criar uma tarefa pela interface ou API.
4. Confirmar que a tarefa foi registrada no PostgreSQL.
5. Confirmar que o Publisher publicou o evento no RabbitMQ.
6. Confirmar que um Worker consumiu a mensagem.
7. Verificar a conclusão da tarefa.
8. Confirmar que o resultado foi persistido no PostgreSQL.
9. Verificar o comportamento do cache Redis.

Exemplo de criação de tarefa:

```bash
curl -X POST http://IP_DO_CLUSTER:8000/tasks \
  -H 'Content-Type: application/json' \
  -d '{"input_text":"Sistemas distribuidos com filas e workers","operation":"word_count"}'
```

A tarefa deve percorrer o fluxo de processamento:

```text
pending
   |
   v
processing
   |
   v
completed
```

O resultado esperado deve estar persistido no PostgreSQL.

## 13. Diagnóstico de problemas

### API indisponível

```bash
docker service ps --no-trunc taskflow_api
docker service logs --tail 100 taskflow_api
```

Verificar principalmente:

- Endereço e porta do PostgreSQL.
- Banco de dados informado.
- Usuário e senha.
- Permissões do usuário no banco.

### Publisher indisponível

```bash
docker service ps --no-trunc taskflow_publisher
docker service logs --tail 100 taskflow_publisher
```

Verificar:

- Conectividade com PostgreSQL.
- Credenciais do PostgreSQL.
- Conectividade com RabbitMQ.
- Credenciais e vhost do RabbitMQ.

### Workers indisponíveis

```bash
docker service ps --no-trunc taskflow_worker
docker service logs --tail 100 taskflow_worker
```

Verificar:

- Conectividade com PostgreSQL.
- Conectividade com RabbitMQ.
- Usuário, senha e permissões do RabbitMQ.
- Configuração da fila e do vhost.

### Frontend indisponível

```bash
docker service ps --no-trunc taskflow_frontend
docker service logs --tail 100 taskflow_frontend
```

Verificar:

- Estado do serviço `taskflow_api`.
- Existência da rede overlay.
- Comunicação entre frontend e API.
- Resolução DNS do nome `api`.

## 14. Atualização futura das imagens

Quando uma nova versão for publicada, atualizar as tags e as variáveis de ambiente correspondentes.

Exemplo para a versão `1.1.0`:

```env
TASKFLOW_IMAGE=pedrog203/taskflow-cluster-backend:1.1.0
TASKFLOW_FRONTEND_IMAGE=pedrog203/taskflow-cluster-frontend:1.1.0
```

Depois, carregar novamente o `.env` e executar:

```bash
set -a
source .env
set +a

docker stack deploy \
  --with-registry-auth \
  -c deploy/swarm.yml \
  taskflow
```

## 15. Cuidados operacionais

- Não executar `docker stack rm taskflow` sem autorização e planejamento.
- Não remover volumes ou dados dos serviços externos.
- Não alterar credenciais sem coordenar com o administrador.
- Não utilizar endereços `localhost` ou `127.0.0.1` para serviços externos nos containers.
- Não publicar o `.env`.
- Não reconstruir imagens no cluster quando as imagens oficiais já estiverem disponíveis no Docker Hub.
- Não considerar o simples estado `Running` como comprovação de funcionamento completo: a validação funcional deve confirmar o fluxo de uma tarefa.

---

**Projeto:** TaskFlow Cluster  
**Docker Hub:** https://hub.docker.com/u/pedrog203  
**Backend:** https://hub.docker.com/r/pedrog203/taskflow-cluster-backend  
**Frontend:** https://hub.docker.com/r/pedrog203/taskflow-cluster-frontend  
**Versão de referência:** `1.0.0`