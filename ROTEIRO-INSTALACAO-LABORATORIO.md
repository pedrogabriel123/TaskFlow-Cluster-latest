# Roteiro de Instalação — TaskFlow Cluster

**Documento operacional para implantação no ambiente do laboratório**

## 1. Objetivo

Este documento apresenta os procedimentos necessários para implantar o TaskFlow Cluster no ambiente disponibilizado pelo laboratório, utilizando Docker Swarm.

A aplicação já possui imagens Docker construídas e publicadas no Docker Hub. Portanto, não é necessário reconstruir as imagens durante a implantação.

O responsável pelo ambiente deverá configurar as dependências externas, preparar a rede do Swarm, fornecer as variáveis de ambiente e executar a implantação dos serviços.

## 2. Informações do projeto

### Repositório GitHub

https://github.com/pedrogabriel123/TaskFlow-Cluster-limpo

### Imagens Docker

**Backend:**

`pedrog203/taskflow-cluster-backend:1.0.0`

https://hub.docker.com/repository/docker/pedrog203/taskflow-cluster-backend

**Frontend:**

`pedrog203/taskflow-cluster-frontend:1.0.0`

https://hub.docker.com/repository/docker/pedrog203/taskflow-cluster-frontend

As imagens são públicas e podem ser baixadas sem autenticação.

## 3. Arquitetura de implantação

A aplicação é executada no Docker Swarm, enquanto os serviços de persistência, mensageria e cache são disponibilizados externamente.

### Serviços da aplicação

| Serviço | Réplicas | Porta |
|---|---:|---:|
| API | 1 | 8000 |
| Publisher | 1 | Interna |
| Worker | 2 | Interna |
| Frontend | 1 | 8080 |

### Dependências externas

| Serviço | Porta padrão |
|---|---:|
| PostgreSQL | 5432 |
| RabbitMQ | 5672 |
| Redis | 6379 |

A configuração inicial prevê cinco réplicas da aplicação.

## 4. Pré-requisitos

Antes da implantação, o responsável deverá verificar:

- [ ] Cluster Docker Swarm inicializado e operacional.
- [ ] Acesso administrativo ao nó Manager.
- [ ] Nós do cluster com conectividade de rede.
- [ ] Docker Engine instalado nos nós necessários.
- [ ] Conectividade com o Docker Hub.
- [ ] PostgreSQL externo disponível.
- [ ] RabbitMQ externo disponível.
- [ ] Redis externo disponível.
- [ ] Credenciais válidas dos serviços externos.
- [ ] Portas necessárias liberadas na infraestrutura.
- [ ] Endereços dos serviços externos conhecidos.

**Importante:** os endereços e as credenciais de PostgreSQL, RabbitMQ e Redis devem ser fornecidos pelo laboratório. Não utilize os valores ilustrativos do `.env.example`.

## 5. Obter os arquivos de implantação

O responsável poderá obter os arquivos de duas maneiras.

### Opção A — Clonar o repositório

```bash
git clone https://github.com/pedrogabriel123/TaskFlow-Cluster-limpo.git

cd TaskFlow-Cluster-limpo
```

Essa alternativa disponibiliza os arquivos de configuração, documentação e scripts do projeto.

### Opção B — Obter somente os arquivos necessários

Caso não seja necessário acessar o código-fonte, basta disponibilizar os arquivos de implantação, principalmente:

```text
deploy/swarm.yml
```

Também é necessário preparar o arquivo de variáveis de ambiente no diretório de trabalho utilizado para executar a implantação.

O arquivo `.env.example` pode ser consultado como referência para identificar as variáveis exigidas.

## 6. Verificar o Docker Swarm

No nó Manager, execute:

```bash
docker info --format '{{.Swarm.LocalNodeState}}'
```

Resultado esperado:

```text
active
```

Para visualizar os nós:

```bash
docker node ls
```

O comando deverá apresentar os nós participantes do cluster e seus respectivos estados.

Caso o Swarm ainda não esteja inicializado, sua configuração deverá ser realizada pelo administrador da infraestrutura, conforme a política do laboratório.

**Não inicialize um novo Swarm sobre uma infraestrutura já administrada sem autorização.**

## 7. Criar ou verificar a rede overlay

A aplicação utiliza a rede:

`taskflow_cluster_rede`

Verifique sua existência:

```bash
docker network ls
```

Se ainda não existir, execute no Manager:

```bash
docker network create \
  --driver overlay \
  --attachable \
  taskflow_cluster_rede
```

Caso já exista, não é necessário recriá-la.

Essa rede permite que os serviços da aplicação se comuniquem independentemente do nó em que suas réplicas estejam executando.

## 8. Verificar a conectividade com os serviços externos

Antes da implantação, confirme que os nós do Swarm conseguem alcançar os servidores externos.

### Portas necessárias

| Serviço | Porta |
|---|---:|
| PostgreSQL | 5432 |
| RabbitMQ | 5672 |
| Redis | 6379 |

No Linux, pode-se utilizar `nc` para testar a conectividade TCP:

```bash
nc -vz -w 5 IP_POSTGRESQL 5432

nc -vz -w 5 IP_RABBITMQ 5672

nc -vz -w 5 IP_REDIS 6379
```

Substitua os endereços pelos fornecidos pelo laboratório.

Uma conexão TCP bem-sucedida indica que a porta está acessível, mas não comprova que as credenciais ou a configuração do serviço estejam corretas.

As verificações de autenticação devem ser realizadas com ferramentas apropriadas e credenciais autorizadas.

## 9. Baixar as imagens Docker

As imagens estão publicadas no Docker Hub.

Execute no ambiente de administração:

```bash
docker pull pedrog203/taskflow-cluster-backend:1.0.0

docker pull pedrog203/taskflow-cluster-frontend:1.0.0
```

Verifique se foram baixadas:

```bash
docker images
```

O Docker Swarm também pode realizar o download automaticamente durante a implantação.

Como os repositórios são públicos, não é necessário executar `docker login` para baixar as imagens.

## 10. Configurar as variáveis de ambiente

O arquivo `deploy/swarm.yml` utiliza variáveis de ambiente para conectar os serviços às dependências externas.

O responsável deverá criar um arquivo `.env` no ambiente de implantação e preencher os valores reais fornecidos pelo laboratório.

### 10.1. Modelo de configuração

```env
# PostgreSQL externo
POSTGRES_HOST=
POSTGRES_PORT=5432
POSTGRES_DB=
POSTGRES_USER=
POSTGRES_PASSWORD=

# RabbitMQ externo
RABBITMQ_HOST=
RABBITMQ_PORT=5672
RABBITMQ_USER=
RABBITMQ_PASSWORD=
RABBITMQ_QUEUE=taskflow.tasks
RABBITMQ_VHOST=/

# Redis externo
REDIS_ENABLED=true
REDIS_HOST=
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

Os campos vazios deverão ser preenchidos com as informações reais do laboratório.

As credenciais devem ser armazenadas e manipuladas de maneira segura.

### 10.2. Validar as variáveis obrigatórias

Antes de continuar, confira se as configurações necessárias foram preenchidas.

O seguinte procedimento verifica a presença dos valores obrigatórios sem exibir as senhas:

```bash
set -a
source .env
set +a

for variavel in \
  POSTGRES_HOST \
  POSTGRES_DB \
  POSTGRES_USER \
  POSTGRES_PASSWORD \
  RABBITMQ_HOST \
  RABBITMQ_USER \
  RABBITMQ_PASSWORD \
  REDIS_HOST
do
  if [ -z "${!variavel}" ]; then
    echo "ERRO: variável obrigatória não preenchida: $variavel"
    exit 1
  fi
done

echo "Variáveis obrigatórias preenchidas."
```

**Atenção:** esse exemplo utiliza Bash. O arquivo `.env` deve possuir sintaxe compatível com `source`; valores contendo caracteres especiais devem ser adequadamente protegidos. Não compartilhe a saída de comandos que exibam o conteúdo completo desse arquivo.

### 10.3. Carregar as variáveis no terminal

Como o comando `docker stack deploy` não utiliza automaticamente o arquivo `.env` da mesma maneira que o Docker Compose, carregue as variáveis no shell:

```bash
set -a
source .env
set +a
```

Mantenha esse terminal aberto durante a validação e a implantação.

## 11. Validar o arquivo de implantação

Com as variáveis carregadas, execute:

```bash
docker stack config -c deploy/swarm.yml
```

O comando apresenta a configuração final expandida do stack.

Verifique se:

- As imagens correspondem às publicadas no Docker Hub.
- As variáveis de ambiente estão preenchidas corretamente.
- A rede utilizada é `taskflow_cluster_rede`.
- As quantidades de réplicas estão corretas.
- As portas correspondem às definidas no projeto.

**Segurança:** a saída expandida pode conter credenciais. Não a publique, compartilhe ou anexe a chamados sem remover os valores sensíveis.

A validação do arquivo não comprova que os serviços externos estejam acessíveis. Essa verificação deve ser realizada separadamente.

## 12. Implantar a aplicação

Após confirmar a rede, as variáveis, as imagens e a conectividade com os serviços externos, execute no nó Manager:

```bash
docker stack deploy \
  --with-registry-auth \
  -c deploy/swarm.yml \
  taskflow
```

O Docker Swarm criará ou atualizará os serviços definidos no arquivo de implantação.

O uso de `--with-registry-auth` encaminha as informações de autenticação do registry aos nós, quando necessárias. Como as imagens são públicas, o acesso autenticado ao Docker Hub não é requisito para baixá-las.

## 13. Verificar a implantação

### 13.1. Verificar os serviços

```bash
docker stack services taskflow
```

A distribuição esperada é:

| Serviço | Réplicas desejadas |
|---|---:|
| taskflow_api | 1 |
| taskflow_publisher | 1 |
| taskflow_worker | 2 |
| taskflow_frontend | 1 |

O estado efetivo deverá apresentar as réplicas em execução.

### 13.2. Verificar as tarefas

```bash
docker stack ps taskflow
```

O comando apresenta as tarefas distribuídas pelos nós, permitindo identificar serviços em execução ou com falhas.

### 13.3. Consultar os logs

API:

```bash
docker service logs -f taskflow_api
```

Publisher:

```bash
docker service logs -f taskflow_publisher
```

Workers:

```bash
docker service logs -f taskflow_worker
```

Frontend:

```bash
docker service logs -f taskflow_frontend
```

## 14. Testar o funcionamento da aplicação

### 14.1. Testar a API

```bash
curl http://IP_DO_SERVIDOR:8000/health
```

A resposta esperada, quando todas as dependências estiverem operacionais, é semelhante a:

```json
{
  "status": "healthy",
  "database": "connected",
  "redis": "connected"
}
```

### 14.2. Acessar o frontend

Abra no navegador:

```text
http://IP_DO_SERVIDOR:8080
```

Substitua `IP_DO_SERVIDOR` pelo endereço disponibilizado pelo laboratório.

### 14.3. Verificar o processamento distribuído

Realize uma operação de criação e processamento de tarefa pela aplicação.

A verificação deverá considerar:

1. Recebimento da requisição pela API.
2. Publicação da tarefa pelo Publisher.
3. Disponibilização da mensagem no RabbitMQ.
4. Consumo e processamento por um Worker.
5. Persistência dos dados no PostgreSQL.
6. Funcionamento do cache Redis, conforme a operação executada.

Consulte os logs dos serviços para acompanhar a comunicação e identificar possíveis falhas.

## 15. Diagnóstico de problemas

### Serviços não iniciam

Verifique:

```bash
docker stack services taskflow

docker stack ps taskflow
```

Consulte os logs do serviço que apresentar falha.

### Falha de autenticação no PostgreSQL

Verifique:

- Endereço do servidor.
- Nome do banco.
- Usuário e senha.
- Permissões do usuário.
- Regras de acesso do servidor PostgreSQL.

### RabbitMQ apresenta ACCESS_REFUSED

Verifique:

- Usuário e senha.
- Virtual host.
- Permissões de acesso à fila.
- Disponibilidade da porta AMQP.

### Redis não conecta

Verifique:

- Endereço e porta.
- Autenticação, quando aplicável.
- Índice do banco.
- Regras de firewall e conectividade.

### Frontend não consegue acessar a API

Verifique:

- Estado da API.
- Estado do serviço frontend.
- Comunicação interna pela rede overlay.
- Configuração `API_UPSTREAM` do frontend.
- Logs do Nginx e da API.

Na configuração atual, o frontend utiliza:

`http://api:8000`

Esse endereço é resolvido internamente pelo Docker Swarm.

## 16. Atualização das imagens

Quando uma nova versão do projeto for publicada, será necessário construir e publicar novas imagens no Docker Hub.

Depois, o responsável deverá atualizar as tags utilizadas no arquivo `deploy/swarm.yml` ou nas variáveis de ambiente correspondentes e executar novamente:

```bash
docker stack deploy \
  --with-registry-auth \
  -c deploy/swarm.yml \
  taskflow
```

A atualização do código no GitHub, isoladamente, não modifica as imagens que estão em execução no cluster.

Recomenda-se utilizar tags de versão explícitas para manter a rastreabilidade das implantações.

## 17. Informações importantes

- O código-fonte está disponível no GitHub.
- As imagens de execução estão disponíveis no Docker Hub.
- O cluster não precisa clonar o repositório para executar os containers.
- O arquivo `deploy/swarm.yml` é necessário para reproduzir a configuração do stack, podendo ser obtido pelo GitHub ou entregue separadamente.
- PostgreSQL, RabbitMQ e Redis devem estar disponíveis externamente.
- As credenciais reais devem ser fornecidas pelo laboratório.
- O ambiente de laboratório ainda precisa ser validado quanto à conectividade e ao funcionamento dos serviços.

**Não execute operações de remoção do stack, volumes ou dados persistentes como procedimento de diagnóstico.** Qualquer intervenção desse tipo exige autorização explícita do administrador.

---

**Projeto:** TaskFlow Cluster  
**Repositório:** https://github.com/pedrogabriel123/TaskFlow-Cluster-limpo  
**Imagens:** https://hub.docker.com/u/pedrog203

**Documento destinado ao responsável técnico pela infraestrutura do laboratório.**