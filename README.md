# TaskFlow Cluster

Sistema de submissão e processamento distribuído de tarefas de texto, desenvolvido com **FastAPI, PostgreSQL, RabbitMQ, Redis, React/Vite e Docker Swarm**.

O projeto utiliza uma arquitetura distribuída na qual a aplicação é executada em containers gerenciados pelo Docker Swarm, enquanto PostgreSQL, RabbitMQ e Redis são serviços externos ao cluster.

## 1. Arquitetura e responsabilidades

- **FastAPI:** API REST para criar, listar e consultar tarefas.
- **PostgreSQL:** fonte oficial dos dados; armazena tarefas, estados, leases e eventos da Outbox.
- **Publisher:** lê eventos da Outbox e os publica no RabbitMQ com confirmação do broker.
- **RabbitMQ:** distribui mensagens persistentes aos consumidores. Mensagens rejeitadas seguem para uma fila de retentativa com TTL.
- **Workers:** adquirem tarefas por token/lease, processam o texto e persistem o resultado antes do ACK.
- **Redis:** cache compartilhado no padrão *cache-aside* para consultas de tarefas e listagens. TTL padrão de 30 segundos. Se o Redis estiver indisponível, a consulta pode recorrer ao PostgreSQL.
- **Frontend:** painel React servido pelo Nginx, que encaminha requisições `/api/` à API.

O PostgreSQL permanece como fonte oficial dos dados. Redis é utilizado somente como cache, e RabbitMQ é responsável pela mensageria.

## 2. Operações de processamento

O sistema oferece as seguintes operações:

- `word_count`: contabiliza palavras.
- `frequent_words`: identifica palavras frequentes.
- `uppercase`: converte o texto para maiúsculas.
- `text_stats`: calcula estatísticas do texto.

## 3. Imagens publicadas no Docker Hub

As imagens oficiais desta entrega estão disponíveis publicamente no Docker Hub.

| Componente | Imagem | Versão |
|---|---|---|
| Backend (API, Publisher e Workers) | `pedrog203/taskflow-cluster-backend` | `1.0.0` |
| Frontend | `pedrog203/taskflow-cluster-frontend` | `1.0.0` |

Repositórios:

- [Backend — Docker Hub](https://hub.docker.com/r/pedrog203/taskflow-cluster-backend)
- [Frontend — Docker Hub](https://hub.docker.com/r/pedrog203/taskflow-cluster-frontend)

As imagens possuem também a tag `latest`. Para implantação reproduzível, recomenda-se utilizar a versão fixa `1.0.0`.

### Baixar as imagens

```bash
docker pull pedrog203/taskflow-cluster-backend:1.0.0
docker pull pedrog203/taskflow-cluster-frontend:1.0.0
```

### Construir e publicar novas versões

A publicação deve ser realizada na máquina de desenvolvimento, após atualizar o código e validar as alterações.

Autenticar:

```bash
docker login
```

Construir:

```bash
docker build \
  -t pedrog203/taskflow-cluster-backend:1.0.0 \
  .

docker build \
  -t pedrog203/taskflow-cluster-frontend:1.0.0 \
  ./frontend
```

Publicar:

```bash
docker push pedrog203/taskflow-cluster-backend:1.0.0
docker push pedrog203/taskflow-cluster-frontend:1.0.0
```

Para uma nova versão, atualizar a tag e as referências correspondentes no arquivo `.env` e no processo de implantação.

## 4. Requisitos

### Execução local

- Docker Engine.
- Docker Compose plugin.

### Implantação no laboratório

- Docker Engine instalado nos nós.
- Docker Swarm inicializado e com os nós conectados.
- Pelo menos um nó manager disponível.
- Acesso ao Docker Hub pelos nós que executarão os serviços.
- PostgreSQL externo ao Swarm.
- RabbitMQ externo ao Swarm.
- Redis externo ao Swarm.
- Conectividade entre os nós do cluster e os serviços externos.
- Rede overlay `taskflow_cluster_rede`.

## 5. Execução local completa

A execução local utiliza containers de desenvolvimento e não depende dos serviços do laboratório.

```bash
docker compose -f compose.local.yml up --build
```

Acessos:

| Serviço | Endereço |
|---|---|
| Frontend | http://localhost:8080 |
| API | http://localhost:8000 |
| Documentação OpenAPI | http://localhost:8000/docs |
| Health da API | http://localhost:8000/health |
| RabbitMQ Management | http://localhost:15672 |
| PostgreSQL | localhost:5432 |
| Redis | localhost:6379 |

Credenciais locais do RabbitMQ Management:

- Usuário: `taskflow`
- Senha: `taskflow_dev_only`

As credenciais definidas no `compose.local.yml` são exclusivamente para desenvolvimento. Nunca devem ser reutilizadas no laboratório.

### Encerrar a execução local

```bash
docker compose -f compose.local.yml down
```

Para remover também os volumes locais e os dados de desenvolvimento:

```bash
docker compose -f compose.local.yml down -v
```

**Atenção:** o segundo comando apaga os dados persistidos nos volumes locais. Não deve ser utilizado no ambiente do laboratório.

## 6. Configuração do laboratório

A implantação utiliza o arquivo `.env` para fornecer as configurações dos serviços externos e as referências das imagens.

Criar o arquivo:

```bash
cp .env.example .env
```

Editar:

```bash
nano .env
```

Preencher as variáveis com os valores fornecidos pelo administrador do laboratório:

| Variável | Descrição |
|---|---|
| `POSTGRES_HOST` | Endereço do servidor PostgreSQL |
| `POSTGRES_PORT` | Porta PostgreSQL; padrão `5432` |
| `POSTGRES_DB` | Nome do banco de dados |
| `POSTGRES_USER` | Usuário do banco |
| `POSTGRES_PASSWORD` | Senha do banco |
| `RABBITMQ_HOST` | Endereço do RabbitMQ |
| `RABBITMQ_PORT` | Porta RabbitMQ; padrão `5672` |
| `RABBITMQ_USER` | Usuário do RabbitMQ |
| `RABBITMQ_PASSWORD` | Senha do RabbitMQ |
| `RABBITMQ_QUEUE` | Fila principal; padrão `taskflow.tasks` |
| `RABBITMQ_VHOST` | Virtual host; padrão `/` |
| `REDIS_ENABLED` | Habilita ou desabilita o Redis |
| `REDIS_HOST` | Endereço do Redis |
| `REDIS_PORT` | Porta Redis; padrão `6379` |
| `REDIS_USER` | Usuário Redis, quando aplicável |
| `REDIS_PASSWORD` | Senha Redis, quando aplicável |
| `REDIS_DB` | Índice do banco Redis; padrão `0` |
| `REDIS_CACHE_TTL` | Tempo de vida do cache; padrão `30` segundos |
| `REDIS_TIMEOUT` | Timeout de conexão; padrão `0.5` segundo |
| `TASKFLOW_IMAGE` | Imagem do backend |
| `TASKFLOW_FRONTEND_IMAGE` | Imagem do frontend |

Referências padrão desta entrega:

```env
TASKFLOW_IMAGE=pedrog203/taskflow-cluster-backend:1.0.0
TASKFLOW_FRONTEND_IMAGE=pedrog203/taskflow-cluster-frontend:1.0.0
```

Os endereços e as credenciais dos serviços externos devem ser fornecidos pelo administrador. Os valores ilustrativos de `.env.example` não representam credenciais reais.

O Redis é tratado como serviço externo, assim como PostgreSQL e RabbitMQ. A stack não cria outro Redis: conecta-se ao endereço informado em `REDIS_HOST`.

**Segurança:**

- Não compartilhar o arquivo `.env`.
- Não versionar o `.env` no Git.
- Não publicar senhas ou credenciais no Docker Hub.
- O `.env` está protegido pelo `.gitignore`.
- O `.dockerignore` exclui o `.env` do contexto de construção das imagens.
- Em ambiente compartilhado ou de produção, recomenda-se utilizar Docker Secrets para credenciais.

## 7. Implantação no Docker Swarm

A stack utiliza quatro serviços:

| Serviço | Imagem | Réplicas |
|---|---|---:|
| API | Backend | 1 |
| Publisher | Backend | 1 |
| Worker | Backend | 2 |
| Frontend | Frontend | 1 |

Total: cinco réplicas distribuídas entre os nós do Swarm.

PostgreSQL, RabbitMQ e Redis são externos ao Swarm e não são criados pela stack.

### 7.1. Criar a rede overlay

Executar em um nó manager:

```bash
docker network create \
  --driver overlay \
  --attachable \
  taskflow_cluster_rede
```

Se a rede já existir, não é necessário criá-la novamente.

### 7.2. Carregar as variáveis de ambiente

Na pasta raiz do projeto:

```bash
set -a
source .env
set +a
```

### 7.3. Validar a configuração

```bash
docker stack config -c deploy/swarm.yml
```

### 7.4. Implantar a stack

Executar em um manager:

```bash
docker stack deploy \
  --with-registry-auth \
  -c deploy/swarm.yml \
  taskflow
```

O Docker Swarm utilizará as referências das imagens definidas em `TASKFLOW_IMAGE` e `TASKFLOW_FRONTEND_IMAGE`.

Como os repositórios desta entrega são públicos, os nós podem baixar as imagens sem autenticação. O parâmetro `--with-registry-auth` também permite transmitir as credenciais do registry quando necessário.

### 7.5. Verificar a implantação

Consultar os serviços:

```bash
docker stack services taskflow
```

Consultar as tarefas:

```bash
docker stack ps taskflow
```

Consultar os logs:

```bash
docker service logs -f taskflow_api
docker service logs -f taskflow_publisher
docker service logs -f taskflow_worker
docker service logs -f taskflow_frontend
```

### 7.6. Endereços de acesso

Substituir `IP_DO_CLUSTER` pelo endereço IP acessível do cluster:

- Frontend: `http://IP_DO_CLUSTER:8080`
- API: `http://IP_DO_CLUSTER:8000`
- Documentação OpenAPI: `http://IP_DO_CLUSTER:8000/docs`
- Health da API: `http://IP_DO_CLUSTER:8000/health`

As portas publicadas pelo Swarm são `8080` para o frontend e `8000` para a API.

## 8. Script de implantação

O projeto também possui o script:

```bash
scripts/deploy-swarm.sh
```

Esse script realiza, em sequência:

1. Carregamento das variáveis do `.env`.
2. Construção da imagem do backend.
3. Construção da imagem do frontend.
4. Publicação das imagens no registry.
5. Implantação da stack no Swarm.

Executar somente na máquina de desenvolvimento, quando houver necessidade de construir e publicar novas imagens e realizar a implantação.

```bash
chmod +x scripts/deploy-swarm.sh
./scripts/deploy-swarm.sh
```

**Importante:** para a instalação das imagens já publicadas no laboratório, utilizar diretamente o procedimento da seção 7. Não é necessário reconstruir as imagens no cluster.

## 9. API

Principais endpoints:

| Método | Endpoint | Descrição |
|---|---|---|
| POST | `/tasks` | Cria uma tarefa e seu evento Outbox na mesma transação PostgreSQL |
| GET | `/tasks` | Lista tarefas |
| GET | `/tasks/{id}` | Consulta uma tarefa |
| GET | `/health` | Verifica PostgreSQL e informa o estado do Redis |

As consultas de tarefas e listagens utilizam cache Redis, respeitando o TTL configurado.

### Exemplo de criação de tarefa

```bash
curl -X POST http://localhost:8000/tasks \
  -H 'Content-Type: application/json' \
  -d '{"input_text":"Sistemas distribuidos com filas e workers","operation":"word_count"}'
```

## 10. Testes e validação

Instalar dependências:

```bash
python -m pip install -r backend/requirements.txt
```

Compilar os módulos:

```bash
python -m compileall -q backend/app backend/messaging backend/publisher backend/worker
```

Executar testes:

```bash
pytest -q
```

Os testes unitários não substituem a validação integrada com as instâncias reais do laboratório.

Na validação integrada, recomenda-se:

1. Criar uma tarefa pela API.
2. Confirmar o registro no PostgreSQL.
3. Confirmar a publicação do evento pelo Publisher.
4. Confirmar o consumo pelo Worker.
5. Verificar a transição `pending -> processing -> completed`.
6. Confirmar o resultado persistido no PostgreSQL.
7. Verificar o ACK da mensagem no RabbitMQ.
8. Verificar o comportamento do cache Redis.

## 11. Estrutura principal

```text
backend/
  app/                 API, configuração, PostgreSQL, Redis e processamento
  messaging/           Interface de filas e adaptador RabbitMQ
  publisher/           Publicação da Outbox
  worker/              Consumidor e execução distribuída

frontend/              Aplicação React e imagem Nginx

deploy/
  swarm.yml            Definição da stack Docker Swarm

scripts/
  deploy-swarm.sh      Build, publicação e implantação

compose.local.yml      Ambiente local completo
Dockerfile             Imagem do backend
.env.example           Modelo de configuração
.dockerignore          Exclusões do contexto Docker
.gitignore             Exclusões do Git
```

## 12. Limites conhecidos

- O cache possui consistência eventual limitada pelo TTL em caso de falha durante a invalidação. O PostgreSQL permanece como fonte oficial.
- O Publisher está configurado com uma réplica por simplicidade operacional. A Outbox implementa reivindicação transacional com `FOR UPDATE SKIP LOCKED` e lease.
- A fila de retentativa utiliza atraso fixo de 5 segundos. Uma política com backoff exponencial, limite de tentativas e fila de mensagens mortas poderá ser adicionada conforme a necessidade do cenário.
- A criação de tabelas é idempotente por meio de `init_db`. Para evolução do esquema, recomenda-se adotar migrações versionadas, como Alembic.
- A implantação no laboratório depende da disponibilidade e da configuração correta dos serviços externos PostgreSQL, RabbitMQ e Redis.
- A publicação das imagens no Docker Hub não comprova, por si só, a disponibilidade dos serviços externos nem a execução bem-sucedida da aplicação no cluster do laboratório.

---

**Docker Hub:** [pedrog203](https://hub.docker.com/u/pedrog203)

**Imagens:** [Backend](https://hub.docker.com/r/pedrog203/taskflow-cluster-backend) | [Frontend](https://hub.docker.com/r/pedrog203/taskflow-cluster-frontend)