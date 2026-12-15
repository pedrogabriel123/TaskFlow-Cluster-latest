# TaskFlow Cluster

Sistema distribuído de gerenciamento e processamento de tarefas, desenvolvido como projeto acadêmico da disciplina de Sistemas Distribuídos.

O projeto utiliza uma arquitetura baseada em microsserviços e processamento assíncrono, com Docker Swarm para orquestração, RabbitMQ para comunicação entre serviços, PostgreSQL para persistência dos dados e Redis para cache compartilhado.

## Índice

1. [Visão geral](#1-visão-geral)
2. [Arquitetura](#2-arquitetura)
3. [Tecnologias utilizadas](#3-tecnologias-utilizadas)
4. [Repositórios e imagens](#4-repositórios-e-imagens)
5. [Estrutura do projeto](#5-estrutura-do-projeto)
6. [Execução local](#6-execução-local)
7. [Configuração do ambiente](#7-configuração-do-ambiente)
8. [Implantação no Docker Swarm](#8-implantação-no-docker-swarm)
9. [Verificação e monitoramento](#9-verificação-e-monitoramento)
10. [Configuração das dependências externas](#10-configuração-das-dependências-externas)
11. [Segurança](#11-segurança)
12. [Documentação operacional](#12-documentação-operacional)

---

## 1. Visão geral

O TaskFlow Cluster foi desenvolvido para demonstrar o funcionamento de um sistema distribuído, no qual diferentes componentes executam responsabilidades específicas e se comunicam por meio de serviços de rede.

A aplicação utiliza processamento assíncrono para permitir que tarefas sejam recebidas pela API, encaminhadas ao sistema de mensageria e processadas por trabalhadores independentes (*workers*).

### Componentes principais

- **API:** recebe as requisições e disponibiliza os recursos da aplicação.
- **Publisher:** publica as tarefas na fila de mensagens.
- **Workers:** consomem e processam as tarefas de maneira independente.
- **Frontend:** disponibiliza a interface de interação com o sistema.
- **PostgreSQL:** armazena os dados persistentes da aplicação.
- **RabbitMQ:** realiza a comunicação assíncrona entre os componentes.
- **Redis:** fornece cache compartilhado para os serviços.

## 2. Arquitetura

A arquitetura utiliza Docker Swarm para orquestrar os serviços da aplicação, enquanto PostgreSQL, RabbitMQ e Redis são disponibilizados externamente ao cluster.

### Distribuição dos serviços

| Serviço | Réplicas | Responsabilidade |
|---|---:|---|
| API | 1 | Recebimento de requisições |
| Publisher | 1 | Publicação de tarefas |
| Worker | 2 | Processamento assíncrono |
| Frontend | 1 | Interface da aplicação |
| PostgreSQL | Externo | Persistência |
| RabbitMQ | Externo | Mensageria |
| Redis | Externo | Cache compartilhado |

A configuração inicial prevê cinco réplicas distribuídas pelo Docker Swarm.

### Comunicação entre os componentes

- O Frontend se comunica com a API.
- A API utiliza o PostgreSQL para persistência e o Redis para cache.
- O Publisher publica mensagens no RabbitMQ.
- Os Workers consomem as mensagens e executam o processamento.
- Os componentes que necessitam de persistência ou cache acessam os serviços externos correspondentes.

### Rede

Os serviços da aplicação utilizam a rede overlay:

`taskflow_cluster_rede`

Essa rede permite a comunicação entre os serviços distribuídos pelos nós do Docker Swarm.

## 3. Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| Python | Desenvolvimento do backend |
| FastAPI | Disponibilização da API |
| React | Interface frontend |
| Vite | Construção do frontend |
| Nginx | Servidor do frontend |
| PostgreSQL | Banco de dados relacional |
| RabbitMQ | Sistema de mensageria |
| Redis | Cache compartilhado |
| Docker | Containerização |
| Docker Swarm | Orquestração dos serviços |
| Docker Hub | Distribuição das imagens |
| Git e GitHub | Versionamento e hospedagem do código |

## 4. Repositórios e imagens

### Código-fonte

Repositório oficial do projeto:

https://github.com/pedrogabriel123/TaskFlow-Cluster-limpo

Para obter o código:

```bash
git clone https://github.com/pedrogabriel123/TaskFlow-Cluster-limpo.git

cd TaskFlow-Cluster-limpo
```

### Imagens Docker

As imagens já foram construídas e publicadas no Docker Hub.

**Backend:**

- Repositório: https://hub.docker.com/repository/docker/pedrog203/taskflow-cluster-backend
- Imagem: `pedrog203/taskflow-cluster-backend:1.0.0`

**Frontend:**

- Repositório: https://hub.docker.com/repository/docker/pedrog203/taskflow-cluster-frontend
- Imagem: `pedrog203/taskflow-cluster-frontend:1.0.0`

As imagens também possuem a tag `latest`.

Para implantação, recomenda-se utilizar a versão explícita `1.0.0`, evitando alterações inesperadas decorrentes da atualização da tag `latest`.

### Baixar as imagens

```bash
docker pull pedrog203/taskflow-cluster-backend:1.0.0

docker pull pedrog203/taskflow-cluster-frontend:1.0.0
```

Como os repositórios são públicos, não é necessário autenticar no Docker Hub para realizar o download.

## 5. Estrutura do projeto

A organização contempla os componentes da aplicação, arquivos de containerização, configurações de implantação e documentação.

```text
TaskFlow-Cluster-limpo/
│
├── backend/
│   ├── app/
│   ├── publisher/
│   └── worker/
│
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   └── ...
│
├── deploy/
│   └── swarm.yml
│
├── scripts/
│   └── deploy-swarm.sh
│
├── tests/
│
├── Dockerfile
├── compose.local.yml
├── .dockerignore
├── .gitignore
├── .env.example
├── README.md
└── ROTEIRO-INSTALACAO-LABORATORIO.md
```

A estrutura acima representa a organização lógica dos principais componentes. Consulte o repositório para visualizar todos os arquivos e diretórios da versão publicada.

## 6. Execução local

O projeto possui uma configuração local com Docker Compose para simular o ambiente de execução e permitir testes sem depender da infraestrutura do laboratório.

### Pré-requisitos

- Docker Engine;
- Docker Compose;
- Git;
- Python e Node.js, caso seja necessário executar ou desenvolver componentes fora dos containers.

### 6.1. Obter o projeto

```bash
git clone https://github.com/pedrogabriel123/TaskFlow-Cluster-limpo.git

cd TaskFlow-Cluster-limpo
```

### 6.2. Preparar as variáveis de ambiente

```bash
cp .env.example .env
```

Edite o arquivo `.env` conforme a configuração local.

**Importante:** o arquivo `.env.example` é apenas um modelo. Os endereços e credenciais devem corresponder aos serviços utilizados no ambiente local.

### 6.3. Iniciar os serviços

```bash
docker compose -f compose.local.yml up -d --build
```

### 6.4. Verificar os containers

```bash
docker compose -f compose.local.yml ps
```

### 6.5. Consultar os logs

```bash
docker compose -f compose.local.yml logs -f
```

Para acompanhar um serviço específico:

```bash
docker compose -f compose.local.yml logs -f api
```

O nome do serviço deve corresponder ao definido no arquivo Compose.

## 7. Configuração do ambiente

As configurações da aplicação são fornecidas por variáveis de ambiente.

O arquivo `.env.example` apresenta os nomes das variáveis necessárias.

### PostgreSQL

| Variável | Finalidade |
|---|---|
| `POSTGRES_HOST` | Endereço do servidor |
| `POSTGRES_PORT` | Porta do PostgreSQL |
| `POSTGRES_DB` | Nome do banco |
| `POSTGRES_USER` | Usuário |
| `POSTGRES_PASSWORD` | Senha |

### RabbitMQ

| Variável | Finalidade |
|---|---|
| `RABBITMQ_HOST` | Endereço do servidor |
| `RABBITMQ_PORT` | Porta AMQP |
| `RABBITMQ_USER` | Usuário |
| `RABBITMQ_PASSWORD` | Senha |
| `RABBITMQ_QUEUE` | Fila utilizada |
| `RABBITMQ_VHOST` | Virtual host |

### Redis

| Variável | Finalidade |
|---|---|
| `REDIS_ENABLED` | Habilita ou desabilita o cache |
| `REDIS_HOST` | Endereço do servidor |
| `REDIS_PORT` | Porta do Redis |
| `REDIS_USER` | Usuário, quando aplicável |
| `REDIS_PASSWORD` | Senha, quando aplicável |
| `REDIS_DB` | Índice do banco Redis |
| `REDIS_CACHE_TTL` | Tempo de vida do cache |
| `REDIS_TIMEOUT` | Tempo limite de conexão |

### Imagens da aplicação

```env
TASKFLOW_IMAGE=pedrog203/taskflow-cluster-backend:1.0.0

TASKFLOW_FRONTEND_IMAGE=pedrog203/taskflow-cluster-frontend:1.0.0
```

Os valores devem corresponder às imagens publicadas no Docker Hub.

## 8. Implantação no Docker Swarm

A implantação no ambiente do laboratório utiliza o arquivo:

`deploy/swarm.yml`

O arquivo define os serviços, imagens, comandos de inicialização, portas, réplicas, variáveis de ambiente e rede overlay.

### 8.1. Verificar o estado do Swarm

```bash
docker info --format '{{.Swarm.LocalNodeState}}'
```

O resultado esperado é:

```text
active
```

### 8.2. Verificar a rede overlay

```bash
docker network ls
```

A rede esperada é:

```text
taskflow_cluster_rede
```

Caso ainda não exista, deverá ser criada pelo responsável pelo cluster:

```bash
docker network create \
  --driver overlay \
  --attachable \
  taskflow_cluster_rede
```

Não execute novamente se a rede já existir.

### 8.3. Configurar as variáveis

O responsável pelo laboratório deverá preencher as configurações reais de PostgreSQL, RabbitMQ e Redis no ambiente seguro de implantação.

Não utilize credenciais ilustrativas do `.env.example`.

### 8.4. Validar a configuração

```bash
docker stack config -c deploy/swarm.yml
```

Essa operação permite verificar a configuração expandida do stack, mas não comprova a conectividade com os serviços externos.

### 8.5. Implantar a aplicação

```bash
docker stack deploy \
  --with-registry-auth \
  -c deploy/swarm.yml \
  taskflow
```

O Docker Swarm fará o download das imagens necessárias e iniciará os serviços conforme a configuração.

## 9. Verificação e monitoramento

### Verificar os serviços

```bash
docker stack services taskflow
```

### Verificar as tarefas e réplicas

```bash
docker stack ps taskflow
```

### Consultar os logs da API

```bash
docker service logs -f taskflow_api
```

### Consultar os logs do Publisher

```bash
docker service logs -f taskflow_publisher
```

### Consultar os logs dos Workers

```bash
docker service logs -f taskflow_worker
```

### Consultar os logs do Frontend

```bash
docker service logs -f taskflow_frontend
```

### Verificar a saúde da API

Quando a API estiver acessível pela porta configurada:

```bash
curl http://IP_DO_SERVIDOR:8000/health
```

A resposta esperada, quando as dependências estiverem disponíveis, é semelhante a:

```json
{
  "status": "healthy",
  "database": "connected",
  "redis": "connected"
}
```

A resposta efetiva depende da implementação e do estado dos serviços externos.

### Acesso ao frontend

```text
http://IP_DO_SERVIDOR:8080
```

O endereço deverá ser substituído pelo IP ou DNS disponibilizado pelo laboratório.

## 10. Configuração das dependências externas

O ambiente de laboratório deve disponibilizar os seguintes serviços fora do Docker Swarm:

| Serviço | Porta padrão | Finalidade |
|---|---:|---|
| PostgreSQL | 5432 | Persistência |
| RabbitMQ | 5672 | Mensageria AMQP |
| Redis | 6379 | Cache |

Os endereços e as credenciais serão fornecidos pelo responsável pela infraestrutura.

É necessário garantir que os nós do Swarm consigam estabelecer conexões com esses serviços.

A implantação não estará pronta apenas com o download das imagens: as dependências externas precisam estar acessíveis e corretamente configuradas.

## 11. Segurança

- Nunca publique o arquivo `.env` no GitHub.
- Não armazene senhas reais nos arquivos de documentação.
- Não compartilhe credenciais por meio de repositórios públicos.
- Utilize somente credenciais fornecidas e autorizadas pelo laboratório.
- Restrinja o acesso às portas e aos serviços conforme as políticas de rede.
- Em ambientes de produção, prefira mecanismos de gerenciamento de segredos, como Docker Secrets, quando compatíveis com a aplicação e a infraestrutura.

O arquivo `.env.example` deve conter somente nomes de variáveis e valores ilustrativos.

## 12. Documentação operacional

Para a implantação no ambiente do laboratório, consulte:

**[ROTEIRO-INSTALACAO-LABORATORIO.md](./ROTEIRO-INSTALACAO-LABORATORIO.md)**

Esse documento reúne os procedimentos para preparar o ambiente, configurar as dependências externas, implantar os serviços no Docker Swarm e verificar o funcionamento da aplicação.

---

**Projeto acadêmico — Sistemas Distribuídos**

**Repositório:** https://github.com/pedrogabriel123/TaskFlow-Cluster-limpo

**Docker Hub:** https://hub.docker.com/u/pedrog203