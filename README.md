# TaskFlow Cluster

O TaskFlow Cluster é uma aplicação distribuída desenvolvida como projeto acadêmico da disciplina de Sistemas Distribuídos. Ela recebe tarefas de processamento de texto, registra as solicitações, encaminha o trabalho por uma fila de mensagens e disponibiliza os resultados pela interface web.

O projeto foi implantado no cluster LACED do IFPB, utilizando Docker Swarm. PostgreSQL, RabbitMQ e Redis são serviços disponibilizados pelo laboratório e acessados pela aplicação; eles não são criados dentro da stack do TaskFlow.

## 1. Como a aplicação funciona

A aplicação é composta por quatro serviços implantados no Swarm:

- **Frontend:** interface web desenvolvida em React e servida pelo Nginx.
- **API:** desenvolvida em Python com FastAPI. Recebe as requisições e registra as tarefas.
- **Publisher:** consulta a Outbox no PostgreSQL e publica as tarefas no RabbitMQ.
- **Worker:** consome as mensagens, executa o processamento e grava os resultados no PostgreSQL.

O Redis é utilizado como cache de leitura no padrão *Cache-Aside*. O PostgreSQL continua sendo a fonte persistente dos dados.

O fluxo principal é: Frontend → API → PostgreSQL/Outbox → Publisher → RabbitMQ → Worker → PostgreSQL. O frontend consulta a API para acompanhar o estado e o resultado das tarefas; nessas consultas, a API pode utilizar o Redis.

As operações disponíveis são `word_count`, `frequent_words`, `uppercase` e `text_stats`.

## 2. Tecnologias

- Python e FastAPI — backend e API REST;
- React, TypeScript e Vite — frontend;
- Nginx — publicação da interface;
- PostgreSQL — persistência;
- RabbitMQ — mensageria;
- Redis — cache;
- Docker e Docker Swarm — containers e orquestração;
- Docker Hub — publicação das imagens.

## 3. Estrutura principal

```text
TaskFlow-Cluster-limpo/
├── backend/
│   ├── app/                 # API, banco, cache e processamento
│   ├── messaging/           # Integração com RabbitMQ
│   ├── publisher/           # Publicador de tarefas
│   ├── worker/              # Consumidor e executor
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                # Aplicação React e configuração Nginx
├── deploy/
│   └── swarm.yml            # Serviços da stack no Docker Swarm
├── scripts/
│   └── deploy-swarm.sh      # Construção, publicação e implantação
├── tests/                   # Testes automatizados
├── compose.teste_local.yml  # Ambiente local de testes
├── .env.example             # Modelo de variáveis, sem senhas reais
└── README.md
```

## 4. Execução local para testes

O arquivo `compose.teste_local.yml` sobe um ambiente isolado com PostgreSQL, RabbitMQ, Redis, API, Publisher, Workers e frontend. As credenciais definidas nesse arquivo são apenas para desenvolvimento local e não são as credenciais do laboratório.

Pré-requisitos: Docker Engine e o plugin Docker Compose.

Na raiz do projeto, execute:

```bash
docker compose -f compose.teste_local.yml up -d --build
```

Para verificar os serviços e acompanhar os logs:

```bash
docker compose -f compose.teste_local.yml ps
docker compose -f compose.teste_local.yml logs -f
```

A interface local fica em `http://localhost:8080`; a API fica em `http://localhost:8000` e sua documentação em `http://localhost:8000/docs`.

Para encerrar o ambiente local:

```bash
docker compose -f compose.teste_local.yml down
```

Esse Compose é somente para testes locais. Ele não é utilizado para implantar a aplicação no cluster.

## 5. Ambiente do laboratório e implantação atual

O cluster do laboratório utiliza Docker Swarm e possui três Managers. A documentação oficial identifica o Manager principal em `10.10.136.24`, o Manager 2 (`worker3`) em `10.10.136.18` e o Manager 3 (`worker2`) em `10.10.136.22`. A implantação do TaskFlow foi realizada a partir do Manager 2 (`10.10.136.18`).

Os serviços externos utilizados pelo projeto são:

| Serviço | Endereço | Uso no TaskFlow |
| --- | --- | --- |
| PostgreSQL | `10.10.136.16:5432` | Banco `taskflow` e persistência das tarefas |
| RabbitMQ | `10.10.136.21:5672` | Virtual Host `sd-projeto` e fila `taskflow.tasks` |
| Redis | `10.10.136.21:6379` | Cache de leitura, banco lógico `0` |

O banco `taskflow` foi criado no PostgreSQL do laboratório antes da implantação. A stack utiliza também a rede overlay externa `taskflow_cluster_rede`, já existente no ambiente.

### Imagens publicadas

As imagens utilizadas na implantação são:

- Backend: `pedrog203/taskflow-cluster-backend:1.0.0`;
- Frontend: `pedrog203/taskflow-cluster-frontend:1.0.0`.

Os repositórios estão disponíveis no [Docker Hub — Backend](https://hub.docker.com/r/pedrog203/taskflow-cluster-backend) e no [Docker Hub — Frontend](https://hub.docker.com/r/pedrog203/taskflow-cluster-frontend). As imagens são públicas. O Swarm baixa as imagens do registry; `docker stack deploy` não constrói imagens a partir do código-fonte.

### Serviços e portas

O arquivo `deploy/swarm.yml` define a stack `taskflow` com cinco réplicas desejadas:

| Serviço | Réplicas | Porta publicada |
| --- | ---: | --- |
| API | 1 | `8001` (container `8000`) |
| Publisher | 1 | Somente rede interna |
| Worker | 2 | Somente rede interna |
| Frontend | 1 | `8080` (container `80`) |

A API é publicada externamente na porta `8001` porque a porta `8000` já era utilizada por outro serviço do laboratório. Internamente, o frontend acessa a API pelo endereço `http://api:8000`, através da rede overlay.

A rede `taskflow_cluster_rede` é declarada como externa no arquivo `deploy/swarm.yml`. Por isso, ela precisa existir no Swarm antes da implantação; não deve ser recriada se já estiver disponível.

### Endereços da implantação

- Frontend: [http://10.10.136.18:8080](http://10.10.136.18:8080)
- API: `http://10.10.136.18:8001`
- Health da API: `http://10.10.136.18:8001/health`

O Swarm pode distribuir ou reposicionar tarefas entre os nós. Os endereços acima correspondem ao ponto de acesso utilizado na implantação atual.

## 6. Configuração das variáveis de ambiente

O arquivo `.env` contém os valores utilizados pela implantação atual e não deve ser enviado ao GitHub nem compartilhado. O `.env.example` serve como modelo: contém os nomes das variáveis e os parâmetros não sigilosos do ambiente, mas os campos de senha devem ser preenchidos com credenciais autorizadas.

As variáveis de PostgreSQL e RabbitMQ identificam as contas utilizadas pela aplicação nos respectivos serviços. O nome do banco, o Virtual Host e a fila identificam os recursos acessados. No Redis, o índice `REDIS_DB` seleciona o banco lógico; no ambiente atual, usuário e senha Redis estão vazios.

As variáveis que identificam as imagens do Swarm são:

```env
TASKFLOW_BACKEND_IMAGE=pedrog203/taskflow-cluster-backend:1.0.0
TASKFLOW_FRONTEND_IMAGE=pedrog203/taskflow-cluster-frontend:1.0.0
```

Para preparar um novo ambiente, copie o modelo e preencha as credenciais corretas:

```bash
cp .env.example .env
```

Não substitua o `.env` utilizado na implantação atual sem antes preservar os valores necessários. Nunca coloque senhas reais em documentação, exemplos ou repositórios públicos.

## 7. Implantação no Docker Swarm

A implantação da aplicação é feita com o arquivo `deploy/swarm.yml`, a partir de um Manager do cluster. Antes do deploy, devem estar disponíveis a rede overlay `taskflow_cluster_rede`, as imagens no Docker Hub e as conexões autorizadas aos serviços externos.

O Docker Swarm não carrega automaticamente o arquivo `.env` para interpolar as variáveis do Compose. No terminal utilizado para a implantação, carregue-as primeiro:

```bash
set -a
source .env
set +a
```

Para conferir a configuração expandida:

```bash
docker stack config -c deploy/swarm.yml
```

A saída desse comando pode conter credenciais; não a publique nem a compartilhe sem remover os valores sensíveis.

A implantação utilizada no projeto foi:

```bash
docker stack deploy --with-registry-auth -c deploy/swarm.yml taskflow
```

O parâmetro `--with-registry-auth` encaminha as informações de autenticação do registry aos nós quando necessário. Como as imagens são públicas, não é necessário autenticar no Docker Hub apenas para baixá-las.

O script `scripts/deploy-swarm.sh` automatiza a construção das imagens, sua publicação no Docker Hub e a implantação da stack. Ele deve ser executado somente quando houver intenção de publicar uma nova versão, com as permissões necessárias no Docker Hub. Para a implantação que já utiliza imagens publicadas, o comando `docker stack deploy` é suficiente depois de carregar as variáveis.

## 8. Verificação da implantação

Os comandos abaixo são consultas de leitura e podem ser executados em um Manager:

```bash
docker stack ls
docker stack services taskflow
docker stack ps taskflow
docker service ls
```

A configuração prevê API `1/1`, Publisher `1/1`, Worker `2/2` e Frontend `1/1`. A posição das tarefas pode mudar conforme o agendamento do Swarm.

Para consultar os logs:

```bash
docker service logs --tail 100 taskflow_api
docker service logs --tail 100 taskflow_publisher
docker service logs --tail 100 taskflow_worker
docker service logs --tail 100 taskflow_frontend
```

O teste funcional mais importante é enviar uma tarefa pela interface e acompanhar seu processamento até a apresentação do resultado. Esse percurso demonstra a comunicação entre frontend, API, PostgreSQL, Publisher, RabbitMQ e Worker. O Redis atende às consultas de leitura conforme a estratégia de cache implementada.

## 9. Observações

- PostgreSQL, RabbitMQ e Redis são serviços externos do laboratório; não fazem parte das cinco réplicas da stack TaskFlow.
- O Compose local e o arquivo `deploy/swarm.yml` têm finalidades diferentes: o primeiro é para testes; o segundo é para o cluster.
- O banco `taskflow`, o Virtual Host RabbitMQ e as permissões das contas precisam existir nos serviços externos antes do uso.
- Não execute comandos de remoção de stack, volumes ou configuração do Swarm como tentativa de diagnóstico. O cluster é compartilhado e sua administração deve ser feita com autorização do responsável.
- O arquivo `.env` é privado. O `.gitignore` já o exclui do versionamento, mantendo apenas `.env.example` como modelo.

**Repositório:** <https://github.com/pedrogabriel123/TaskFlow-Cluster-latest>
