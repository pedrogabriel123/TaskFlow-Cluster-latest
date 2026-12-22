# TaskFlow Cluster

Aplicação distribuída desenvolvida para a disciplina de Sistemas Distribuídos do IFPB. O sistema recebe tarefas de processamento de texto pela interface web, registra-as no PostgreSQL e as encaminha de forma assíncrona pelo RabbitMQ para execução por workers independentes. O Redis é utilizado como cache de leitura.

> **Atenção ao ambiente compartilhado:** este documento registra a implantação realizada no laboratório LACED. Os comandos de consulta são seguros para diagnóstico. Comandos de criação, publicação ou atualização devem ser executados somente durante uma implantação autorizada. Não reinicie, reconfigure ou remova recursos compartilhados do cluster.

## 1. Arquitetura da aplicação

A aplicação é composta por quatro serviços implantados no Docker Swarm:

| Serviço Swarm | Réplicas previstas | Responsabilidade | Porta do container |
| --- | ---: | --- | ---: |
| `taskflow_frontend` | 1 | Interface React servida pelo Nginx | 80 |
| `taskflow_api` | 1 | API HTTP em FastAPI; recebe, persiste e consulta tarefas | 8000 |
| `taskflow_publisher` | 1 | Publica no RabbitMQ tarefas pendentes registradas pela API | Interna |
| `taskflow_worker` | 2 | Consome mensagens, processa textos e persiste resultados | Interna |

As dependências de infraestrutura são serviços externos disponibilizados pelo laboratório; não fazem parte da stack TaskFlow:

| Serviço externo | Servidor | Porta | Recurso utilizado |
| --- | --- | ---: | --- |
| PostgreSQL | `10.10.136.16` | 5432 | Banco `taskflow` |
| RabbitMQ | `10.10.136.21` | 5672 | Virtual Host `sd-projeto`; fila `taskflow.tasks` |
| Redis | `10.10.136.21` | 6379 | Banco lógico `0`; TTL padrão de 30 segundos |

O PostgreSQL é a fonte oficial dos dados. RabbitMQ realiza a comunicação assíncrona entre Publisher e Workers. Redis é somente cache: sua indisponibilidade não substitui nem elimina os dados persistidos no PostgreSQL.

### Fluxo de processamento

1. O usuário envia um texto e seleciona uma operação pelo frontend.
2. O frontend encaminha a requisição à API.
3. A API registra a tarefa no PostgreSQL e invalida o cache da listagem.
4. O Publisher identifica tarefas pendentes e publica mensagens no RabbitMQ.
5. Um dos Workers consome a mensagem, executa a operação e persiste o resultado.
6. A API disponibiliza o estado e o resultado ao frontend; consultas de leitura podem utilizar Redis pelo padrão Cache-Aside.

Operações disponíveis: `word_count`, `frequent_words`, `uppercase` e `text_stats`.

## 2. Topologia do laboratório e endereços

A implantação do TaskFlow foi realizada a partir do Manager 2 (`worker3`), no endereço `10.10.136.18`.

| Máquina / função | Endereço conhecido | Observação |
| --- | --- | --- |
| Manager principal | `10.10.136.24` | Gerência do Swarm e Portainer |
| Manager 2 (`worker3`) | `10.10.136.18` | Manager usado na implantação; endpoints publicados do TaskFlow |
| Manager 3 (`worker2`) | `10.10.136.22` | Manager do cluster |
| Servidor Database | `10.10.136.16` | PostgreSQL, porta 5432 |
| Servidor auxiliar | `10.10.136.21` | RabbitMQ 5672 e Redis 6379; Management RabbitMQ 15672, se habilitado |

A documentação do laboratório contém endereços repetidos para alguns nós Worker e Manager. Portanto, não use a lista de IPs dos Workers como fonte definitiva para identificar uma máquina. Consulte o estado atual do Swarm com os comandos da seção 8.

### Endpoints publicados do TaskFlow

| Recurso | Endereço | Mapeamento |
| --- | --- | --- |
| Frontend | [http://10.10.136.18:8080](http://10.10.136.18:8080) | Host 8080 → container 80 |
| API | `http://10.10.136.18:8001` | Host 8001 → container 8000 |
| Health da API | [http://10.10.136.18:8001/health](http://10.10.136.18:8001/health) | Endpoint de saúde |
| PostgreSQL | `10.10.136.16:5432` | Serviço externo |
| RabbitMQ | `10.10.136.21:5672` | Serviço externo para AMQP |
| RabbitMQ Management | `http://10.10.136.21:15672` | Interface administrativa, se habilitada e acessível |
| Redis | `10.10.136.21:6379` | Serviço externo |

As portas 8001 e 8080 são publicadas pelo Swarm. A API escuta internamente na porta 8000, e o Nginx do frontend encaminha requisições para `http://api:8000` pela rede overlay. Publisher e Workers não expõem portas HTTP públicas.

## 3. Estrutura relevante do repositório

```text
TaskFlow-Cluster/
├── backend/
│   ├── app/                 # API, persistência, cache e processamento
│   ├── messaging/           # Integração com RabbitMQ
│   ├── publisher/           # Publicador de tarefas
│   ├── worker/              # Consumidor e executor
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                # Aplicação React e configuração Nginx
├── deploy/
│   └── swarm.yml            # Definição da stack no Docker Swarm
├── scripts/
│   └── deploy-swarm.sh      # Construção, publicação e implantação
├── tests/                   # Testes automatizados
├── compose.teste_local.yml  # Ambiente local isolado
├── .env.example             # Modelo sem credenciais
└── README.md
```

## 4. Pré-requisitos e configuração

Para a implantação são necessários:

- acesso autorizado a um Manager do Swarm;
- Docker Engine e Docker Compose plugin no ambiente de desenvolvimento, quando aplicável;
- Docker Hub acessível para publicar ou baixar as imagens;
- conectividade dos nós do Swarm com PostgreSQL, RabbitMQ e Redis;
- banco, usuários, Virtual Host e permissões provisionados pelo responsável do laboratório;
- arquivo `.env` com os parâmetros da implantação.

O arquivo `.env` contém credenciais reais e **não deve ser versionado, enviado em ZIP público ou compartilhado**. O `.env.example` é apenas um modelo. Para preparar uma nova configuração:

```bash
cp .env.example .env
```

Preencha o `.env` com os dados e credenciais fornecidos pelo laboratório. Na implantação registrada, os parâmetros de infraestrutura foram:

```dotenv
POSTGRES_HOST=10.10.136.16
POSTGRES_PORT=5432
POSTGRES_DB=taskflow

RABBITMQ_HOST=10.10.136.21
RABBITMQ_PORT=5672
RABBITMQ_VHOST=sd-projeto
RABBITMQ_QUEUE=taskflow.tasks

REDIS_ENABLED=true
REDIS_HOST=10.10.136.21
REDIS_PORT=6379
REDIS_DB=0
REDIS_CACHE_TTL=30
REDIS_TIMEOUT=0.5

TASKFLOW_BACKEND_IMAGE=pedrog203/taskflow-cluster-backend:1.0.0
TASKFLOW_FRONTEND_IMAGE=pedrog203/taskflow-cluster-frontend:1.0.0
```

Os usuários e senhas não são mostrados aqui intencionalmente. Redis estava configurado sem usuário/senha no ambiente testado; se a política do servidor mudar, ajuste as variáveis de autenticação conforme a configuração real e a forma como elas são disponibilizadas aos serviços.

> **Importante sobre nomes de variáveis:** a configuração atual do projeto utiliza `TASKFLOW_BACKEND_IMAGE` e `TASKFLOW_FRONTEND_IMAGE`. Não use instruções antigas que mencionem `TASKFLOW_IMAGE`.

## 5. Preparação das dependências externas

Esta seção registra o que precisa existir antes da stack. PostgreSQL, RabbitMQ e Redis são serviços do laboratório: não os crie como containers da stack TaskFlow.

### 5.1. PostgreSQL: criação do banco

O servidor PostgreSQL já é disponibilizado pelo laboratório em `10.10.136.16:5432`. O banco lógico `taskflow` foi criado separadamente da implantação da stack, por meio de SQL no servidor PostgreSQL:

```sql
CREATE DATABASE taskflow;
```

Esse comando é executado uma única vez por um administrador/usuário autorizado, conectado ao servidor PostgreSQL. A criação do banco não cria automaticamente um usuário nem concede permissões à conta da aplicação. O responsável pelo banco deve garantir que o usuário informado em `POSTGRES_USER` tenha os privilégios necessários sobre `taskflow`.

Verificações SQL, após conectar ao servidor com uma conta autorizada:

```sql
SELECT current_database(), current_user;
```

Para listar bancos no `psql`:

```text
\l
```

Para conectar ao banco:

```text
\c taskflow
```

Não execute novamente `CREATE DATABASE taskflow` se o banco já existir. Não remova nem recrie o banco para resolver falhas da aplicação: isso pode destruir dados.

### 5.2. RabbitMQ: Virtual Host, usuário e fila

O broker do laboratório está em `10.10.136.21:5672`. A aplicação foi configurada para usar o Virtual Host `sd-projeto` e a fila `taskflow.tasks`.

Antes da implantação, o Virtual Host precisa existir e o usuário configurado em `RABBITMQ_USER` precisa ter permissões de configuração, escrita e leitura necessárias nesse Virtual Host. A criação de usuário, Virtual Host e concessão de permissões é uma atividade administrativa do RabbitMQ; deve ser realizada pelo responsável pelo broker, caso esses recursos ainda não estejam provisionados.

A fila é utilizada pela aplicação no Virtual Host configurado. Não crie filas alternativas nem altere políticas, dead-letter, TTL ou permissões sem conferir o código e obter autorização do administrador.

Se a interface RabbitMQ Management estiver habilitada, o estado do Virtual Host, das filas, das mensagens e dos consumidores pode ser consultado em `http://10.10.136.21:15672` com credenciais autorizadas. A porta AMQP `5672` é a conexão usada pela aplicação; a porta `15672` é apenas para gerenciamento web.

### 5.3. Redis: serviço de cache

O Redis do laboratório está em `10.10.136.21:6379`, banco lógico `0`. A aplicação utiliza Cache-Aside com TTL padrão de 30 segundos.

Não é necessário criar banco, tabela ou chave manualmente. A API grava e invalida as chaves durante as consultas e operações. Uma chave pode expirar e ser recriada pela próxima consulta à API.

### 5.4. Testar conectividade TCP

Em um nó autorizado do cluster ou máquina com acesso à rede do laboratório, teste as portas:

```bash
nc -vz -w 5 10.10.136.16 5432
nc -vz -w 5 10.10.136.21 5672
nc -vz -w 5 10.10.136.21 6379
```

Uma conexão TCP bem-sucedida comprova somente que a porta está acessível. Ela não comprova autenticação, permissões, existência do banco/Virtual Host nem processamento correto.

## 6. Rede overlay do Docker Swarm

A stack utiliza a rede overlay externa `taskflow_cluster_rede`. O arquivo `deploy/swarm.yml` referencia essa rede como externa; portanto, o `docker stack deploy` não a cria automaticamente.

No Manager, primeiro consulte:

```bash
docker network ls
```

Para inspecionar a rede, se existir:

```bash
docker network inspect taskflow_cluster_rede
```

Somente se a rede não existir e houver autorização do administrador, crie-a uma única vez no Swarm:

```bash
docker network create \
  --driver overlay \
  --attachable \
  taskflow_cluster_rede
```

A rede overlay permite a comunicação entre os serviços TaskFlow independentemente do nó em que as tarefas forem executadas. Como ela é compartilhada pela stack, não a remova nem recrie enquanto houver serviços que dependam dela.

## 7. Imagens e implantação da stack

### 7.1. Imagens publicadas

As imagens utilizadas na implantação são:

- Backend: `pedrog203/taskflow-cluster-backend:1.0.0`.
- Frontend: `pedrog203/taskflow-cluster-frontend:1.0.0`.

Repositórios: [Backend no Docker Hub](https://hub.docker.com/r/pedrog203/taskflow-cluster-backend) · [Frontend no Docker Hub](https://hub.docker.com/r/pedrog203/taskflow-cluster-frontend).

O Swarm executa imagens publicadas em um registry; `docker stack deploy` não constrói imagens a partir do código-fonte. A construção e publicação devem ocorrer antes do deploy, por meio do script do projeto ou de procedimento equivalente autorizado.

### 7.2. Obter o projeto

```bash
git clone https://github.com/pedrogabriel123/TaskFlow-Cluster-latest.git
cd TaskFlow-Cluster-latest
```

Disponibilize o `.env` preenchido com as credenciais autorizadas. Não publique esse arquivo.

### 7.3. Implantação realizada pelo script

O procedimento automatizado do projeto é:

```bash
./scripts/deploy-swarm.sh
```

O script carrega as variáveis do `.env`, verifica o contexto Swarm, constrói as imagens do backend e frontend, publica as imagens no Docker Hub e executa o deploy da stack. A conta utilizada para publicar precisa ter permissão nos repositórios correspondentes.

O comando de implantação utilizado foi:

```bash
docker stack deploy --with-registry-auth -c deploy/swarm.yml taskflow
```

### 7.4. Alternativa manual

Se for necessário executar manualmente, carregue as variáveis do `.env` no shell antes de validar e implantar. O `docker stack deploy` não lê o arquivo `.env` automaticamente:

```bash
set -a
source .env
set +a

docker stack config -c deploy/swarm.yml
docker stack deploy --with-registry-auth -c deploy/swarm.yml taskflow
```

A saída expandida de `docker stack config` pode conter valores sensíveis. Não a publique nem compartilhe sem sanitização.

### 7.5. Réplicas e portas previstas

A stack prevê cinco réplicas:

| Serviço | Réplicas | Porta publicada no host | Porta no container |
| --- | ---: | ---: | ---: |
| API | 1 | 8001 | 8000 |
| Publisher | 1 | Não publicada | Interna |
| Worker | 2 | Não publicada | Interna |
| Frontend | 1 | 8080 | 80 |

A API foi publicada externamente em `8001` para evitar conflito com outro serviço do laboratório que utiliza a porta `8000`. O frontend usa `http://api:8000` internamente na rede overlay.

### 7.6. Resolução de conflitos de portas no Docker Swarm

Como o TaskFlow é executado em um cluster compartilhado com aplicações de outros estudantes, pode ocorrer conflito na publicação de portas quando dois serviços tentam utilizar simultaneamente a mesma porta externa e o mesmo protocolo.

No Docker Swarm, utilizando o modo de publicação padrão `ingress`, cada porta publicada precisa estar disponível para o serviço. A existência de aplicações em stacks diferentes não elimina essa restrição.

#### 7.6.1. Identificar as portas utilizadas no cluster

Antes de iniciar a aplicação ou modificar sua configuração, consulte os serviços ativos:

```bash
docker service ls
```

A coluna `PORTS` apresenta as portas publicadas pelos serviços.

Para consultar especificamente as portas da API e do frontend do TaskFlow:

```bash
docker service inspect taskflow_api \
  --format '{{json .Endpoint.Ports}}'

docker service inspect taskflow_frontend \
  --format '{{json .Endpoint.Ports}}'
```

Caso a stack ainda não esteja implantada, utilize `docker service ls` para identificar possíveis conflitos com os serviços dos demais projetos.

#### 7.6.2. Identificar onde modificar as portas

As portas externas da aplicação são configuradas no arquivo:

```text
deploy/swarm.yml
```

Configuração original:

```yaml
# Serviço da API
ports:
  - "8001:8000"

# Serviço do Frontend
ports:
  - "8080:80"
```

O primeiro número representa a porta publicada externamente pelo Swarm, enquanto o segundo representa a porta interna do container.

Caso uma porta esteja ocupada, altere somente o primeiro número.

Exemplo de configuração alternativa:

```yaml
# Serviço da API
ports:
  - "8002:8000"

# Serviço do Frontend
ports:
  - "8081:80"
```

As portas internas devem permanecer inalteradas, pois são utilizadas pela comunicação entre os serviços na rede overlay.

**Importante:** o frontend encaminha as requisições da API pelo endereço interno `http://api:8000`, configurado no Nginx. Portanto, modificar somente a porta externa da API não exige alterar o código do frontend nem sua configuração de proxy.

#### 7.6.3. Validar as alterações

Depois de modificar o arquivo `deploy/swarm.yml`, carregue as variáveis de ambiente:

```bash
set -a
source .env
set +a
```

Valide a configuração:

```bash
docker stack config -c deploy/swarm.yml
```

Verifique se as portas publicadas correspondem às alterações desejadas antes de prosseguir.

#### 7.6.4. Reimplantar a stack

Aplique a configuração atualizada:

```bash
docker stack deploy \
  --with-registry-auth \
  -c deploy/swarm.yml \
  taskflow
```

Não é necessário reconstruir ou publicar novamente as imagens Docker quando a única alteração realizada for a porta publicada no arquivo de implantação.

O Docker Swarm aplicará a configuração atualizada aos serviços correspondentes. Durante a atualização, pode ocorrer uma breve indisponibilidade.

#### 7.6.5. Verificar a implantação

Consulte o estado dos serviços:

```bash
docker stack services taskflow
```

Verifique as portas efetivamente publicadas:

```bash
docker service inspect taskflow_api \
  --format '{{json .Endpoint.Ports}}'

docker service inspect taskflow_frontend \
  --format '{{json .Endpoint.Ports}}'
```

Caso necessário, consulte as tarefas e os logs:

```bash
docker service ps taskflow_api
docker service ps taskflow_frontend

docker service logs --tail 50 taskflow_api
docker service logs --tail 50 taskflow_frontend
```

#### 7.6.6. Atualizar os endereços de acesso

Depois de alterar as portas, utilize os novos endereços para acessar a aplicação.

Exemplo, considerando as portas alternativas 8081 e 8002:

| Recurso | Endereço |
| --- | --- |
| Frontend | `http://IP_DO_MANAGER:8081` |
| API | `http://IP_DO_MANAGER:8002` |
| Health da API | `http://IP_DO_MANAGER:8002/health` |

Substitua `IP_DO_MANAGER` pelo endereço IP do manager utilizado para acessar os serviços.

Atualize também os endereços correspondentes nas demais seções deste README, evitando manter referências às portas anteriores.

#### 7.6.7. Cuidados operacionais

- Não altere as portas internas dos containers para resolver conflitos de publicação externa.
- Não modifique ou remova serviços pertencentes a outros estudantes.
- Não utilize `docker stack rm` como tentativa de liberar uma porta.
- Não remova redes, volumes ou serviços compartilhados do laboratório.
- Não altere PostgreSQL, RabbitMQ, Redis ou Portainer para resolver conflitos nas portas do TaskFlow.
- Verifique a disponibilidade das portas antes de aplicar uma nova configuração.
- Execute a implantação a partir de um manager autorizado do Docker Swarm.

**Observação:** a alteração de portas publicadas resolve conflitos de exposição externa. Ela não resolve problemas de conectividade, indisponibilidade de nós ou falhas nas dependências externas da aplicação.

## 8. Diagnóstico do Docker Swarm: onde cada serviço está executando

Execute os comandos desta seção em um Manager do Swarm. O Swarm pode reposicionar tarefas entre nós após falhas, reinicializações ou atualizações; por isso, o nó atual deve ser consultado, não presumido a partir do endereço de acesso.

### 8.1. Identificar o Manager e o estado do cluster

```bash
hostname
hostname -I
docker info --format '{{.Swarm.LocalNodeState}}'
docker node ls
```

`docker node ls` apresenta os nomes dos nós, seus estados, disponibilidade e papel (Manager/Worker). Para consultar o endereço de um nó específico:

```bash
docker node inspect NOME_DO_NO \
  --format 'Nome={{.Description.Hostname}} IP={{.Status.Addr}} Papel={{.Spec.Role}} Estado={{.Status.State}}'
```

Substitua `NOME_DO_NO` pelo nome apresentado em `docker node ls`.

### 8.2. Verificar stack, serviços e tarefas

```bash
docker stack ls
docker stack services taskflow
docker stack ps taskflow
docker service ls
```

Para ver a máquina onde cada tarefa está executando:

```bash
docker service ps taskflow_api

docker service ps taskflow_publisher
docker service ps taskflow_worker
docker service ps taskflow_frontend
```

Uma visão compacta, com estado e nó:

```bash
for servico in taskflow_api taskflow_publisher taskflow_worker taskflow_frontend; do
  echo "===== ${servico} ====="
  docker service ps "$servico" \
    --filter desired-state=running \
    --format 'Tarefa={{.Name}} Estado={{.CurrentState}} No={{.Node}}'
done
```

A coluna `Node` identifica o nome da máquina do cluster. Para descobrir o IP correspondente, use `docker node inspect` com o nome retornado.

### 8.3. Verificar as portas publicadas

```bash
docker service inspect taskflow_api \
  --format '{{json .Endpoint.Ports}}'

docker service inspect taskflow_frontend \
  --format '{{json .Endpoint.Ports}}'
```

A configuração esperada é API `8001:8000` e frontend `8080:80`. Publisher e Worker não publicam portas externas.

### 8.4. Verificar logs

```bash
docker service logs --tail 100 taskflow_api
docker service logs --tail 100 taskflow_publisher
docker service logs --tail 100 taskflow_worker
docker service logs --tail 100 taskflow_frontend
```

Para acompanhar continuamente um serviço:

```bash
docker service logs --tail 50 --follow taskflow_worker
```

Interrompa o acompanhamento com `Ctrl+C`. Acompanhar logs não altera o serviço.

### 8.5. Verificar a API e o frontend

De uma máquina com acesso à rede do laboratório:

```bash
curl -i http://10.10.136.18:8001/health
```

A resposta HTTP de sucesso do endpoint `/health` indica que a API respondeu ao teste de saúde configurado. A interface pode ser acessada em:

```text
http://10.10.136.18:8080
```

Também é válido abrir a interface em outra máquina física do laboratório e enviar uma tarefa de teste. Esse teste comprova acesso pela rede e funcionamento funcional observado, mas não identifica sozinho qual nó atendeu à conexão: para isso, consulte `docker service ps`.

## 9. Verificação das dependências externas

Os testes a seguir são de leitura/consulta. Execute-os com credenciais autorizadas e sem expor senhas em capturas de tela, logs ou repositórios.

### 9.1. PostgreSQL

**Dados de conexão:** `10.10.136.16:5432`, banco `taskflow`.

Se `psql` estiver instalado na máquina de diagnóstico:

```bash
psql -h 10.10.136.16 -p 5432 -U USUARIO -d taskflow
```

O cliente solicitará a senha. Dentro do `psql`, consulte:

```sql
SELECT current_database(), current_user;
SELECT COUNT(*) AS total_tarefas FROM tasks;
```

A tabela `tasks` deve existir após a inicialização da aplicação. A consulta de contagem comprova que a tabela pode ser lida pela conta utilizada; para validar o processamento, compare o registro de uma tarefa enviada pela interface com seu estado e resultado persistidos.

Se o cliente `psql` não estiver instalado localmente, a conectividade TCP pode ser verificada com `nc`, mas isso não substitui a autenticação SQL. A criação do banco e a concessão de privilégios devem ser tratadas pelo administrador PostgreSQL.

### 9.2. Redis

**Dados de conexão:** `10.10.136.21:6379`, banco lógico `0`.

No laboratório, o Manager não possuía `redis-cli`. Foi utilizado um container descartável somente como cliente, sem iniciar um servidor Redis local:

```bash
docker run --rm redis:7-alpine \
  redis-cli -h 10.10.136.21 -p 6379 PING
```

Resposta esperada:

```text
PONG
```

Para verificar se a chave de listagem usada pela aplicação existe, qual é seu tipo e quanto falta para expirar:

```bash
# 1 significa que a chave existe; 0 significa que não existe.
docker run --rm redis:7-alpine redis-cli \
  -h 10.10.136.21 -p 6379 EXISTS taskflow:tasks:list

# A chave de listagem deve ser do tipo string.
docker run --rm redis:7-alpine redis-cli \
  -h 10.10.136.21 -p 6379 TYPE taskflow:tasks:list

# Retorna o TTL em segundos.
docker run --rm redis:7-alpine redis-cli \
  -h 10.10.136.21 -p 6379 TTL taskflow:tasks:list
```

Para visualizar efetivamente os dados armazenados nessa chave:

```bash
docker run --rm redis:7-alpine redis-cli --raw \
  -h 10.10.136.21 -p 6379 GET taskflow:tasks:list
```

A opção `--raw` exibe o valor sem a formatação adicional do `redis-cli`. O conteúdo esperado é um JSON serializado com a representação em cache da listagem de tarefas. Se a resposta vier vazia (nil), a chave não existe naquele instante; faça uma consulta de listagem pela interface/API e consulte novamente. A consulta à interface/API é que aciona o código Cache-Aside da aplicação.

**Importante:** esses dados são uma cópia temporária para acelerar leituras, não a persistência definitiva das tarefas. A fonte oficial continua sendo o PostgreSQL. Evite publicar o conteúdo do cache, pois ele pode conter textos enviados por usuários.

Acompanhar o TTL a cada segundo:

```bash
docker run --rm redis:7-alpine sh -c '
while true; do
  printf "%s TTL=" "$(date +%H:%M:%S)"
  redis-cli -h 10.10.136.21 -p 6379 TTL taskflow:tasks:list
  sleep 1
done'
```

Interpretação do `TTL`:

- número positivo: quantidade aproximada de segundos restantes;
- `-1`: a chave existe sem expiração;
- `-2`: a chave não existe.

No código TaskFlow, o TTL padrão é 30 segundos e é definido quando a API grava a chave (`SETEX`). Uma consulta que encontra a chave no cache não renova, por si só, esse TTL. Quando a chave expira, o Redis não consulta o PostgreSQL automaticamente: a próxima requisição à API consulta o banco e pode preencher novamente o cache.

**Limite da evidência:** observar o TTL diminuir e voltar a 30 segundos é compatível com expiração e recriação, mas isoladamente não prova que foi a API TaskFlow que recriou a chave, pois Redis é compartilhado. Combine a observação com uma consulta feita pela interface/API e com os logs disponíveis.

Se Redis exigir autenticação, os comandos precisam incluir as credenciais de forma segura; não coloque senhas diretamente em comandos que possam ficar no histórico do terminal.

### 9.3. RabbitMQ

**Dados de conexão:** `10.10.136.21:5672`, Virtual Host `sd-projeto`, fila `taskflow.tasks`.

Primeiro, teste a porta AMQP:

```bash
nc -vz -w 5 10.10.136.21 5672
```

Se RabbitMQ Management estiver habilitado e sua conta tiver permissão, abra:

```text
http://10.10.136.21:15672
```

Na interface, selecione o Virtual Host `sd-projeto` e verifique a fila `taskflow.tasks`. Observe mensagens prontas (*Ready*), mensagens não confirmadas (*Unacked*) e consumidores (*Consumers*). Em funcionamento normal, o Publisher deve publicar mensagens e Workers devem consumi-las; os números variam conforme o volume e o instante da consulta. Uma fila vazia não significa falha: pode indicar que os Workers consumiram as mensagens.

Se houver acesso administrativo autorizado ao host/container do RabbitMQ, os comandos de consulta equivalentes são:

```bash
rabbitmqctl list_vhosts
rabbitmqctl list_queues -p sd-projeto name messages_ready messages_unacknowledged consumers
```

Esses comandos devem ser executados no ambiente que possui `rabbitmqctl` e com permissões adequadas. Não os execute em um Manager qualquer presumindo que o broker esteja instalado nele.

Para avaliar o fluxo de ponta a ponta, envie uma tarefa pela interface e observe os logs:

```bash
docker service logs --tail 100 taskflow_publisher
docker service logs --tail 100 taskflow_worker
```

A confirmação mais forte é observar uma tarefa ser publicada, consumida e concluída, com o resultado persistido e retornado pela API. A simples abertura da porta 5672 comprova conectividade TCP, não autenticação nem consumo de mensagens.

## 10. Portainer: inspeção visual

O Portainer do laboratório está disponível em:

- `http://10.10.136.24:9000`
- no próprio Manager principal: `http://localhost:9000`

A URL e a disponibilidade dependem do serviço Portainer mantido pelo laboratório. Entre somente com uma conta autorizada.

No ambiente Portainer, selecione o ambiente/endpoint correto e consulte:

| Área do Portainer | O que verificar |
| --- | --- |
| **Nodes** | Nome, papel, disponibilidade e estado dos nós Swarm |
| **Stacks** | Stack `taskflow` e seus serviços |
| **Services** | Réplicas desejadas/ativas, imagem, portas e estado |
| **Tasks** | Nó de execução, estado e histórico das tarefas dos serviços |
| **Containers** | Containers efetivamente presentes no endpoint/nó selecionado e seus logs |
| **Networks** | Rede overlay `taskflow_cluster_rede` |
| **Images** | Imagens presentes localmente no endpoint/nó selecionado |
| **Volumes** | Volumes locais visíveis no endpoint selecionado; não remova volumes compartilhados |

**Importante sobre imagens:** imagens Docker são armazenadas localmente em cada Docker Engine. A aba Images pode mostrar somente as imagens do endpoint/nó selecionado, mesmo que serviços e stacks apareçam na visão do Swarm. Portanto, a ausência de uma imagem nessa tela não prova que a stack esteja com defeito. Verifique também Services e Tasks.

O Portainer ajuda a inspecionar recursos Docker/Swarm. Ele não substitui as interfaces e os clientes específicos para verificar conteúdo SQL do PostgreSQL, filas e consumidores do RabbitMQ ou chaves/TTL do Redis. Para esses detalhes, utilize as seções 9.1 a 9.3.

Não instale Portainer Agent, não altere endpoints e não atualize o Portainer por conta própria: a administração dessa infraestrutura pertence ao laboratório.

## 11. Monitoramento em tempo real do processamento distribuído

Esta seção reúne os pontos de observação para acompanhar uma tarefa enquanto ela percorre a arquitetura TaskFlow. O roteiro utiliza apenas consultas, logs e interfaces de monitoramento: não altera configurações nem instala componentes no cluster.

### 11.1. Preparar a demonstração

Antes de enviar uma tarefa, abra a interface e prepare os observadores. Se possível, utilize janelas ou terminais separados para não perder eventos rápidos.

1. Abra o frontend: [http://10.10.136.18:8080](http://10.10.136.18:8080).
2. Abra o RabbitMQ Management: [http://10.10.136.21:15672](http://10.10.136.21:15672), caso esteja habilitado e sua conta tenha acesso.
3. Em um terminal conectado a um Manager do Swarm, acompanhe os logs do Publisher:

   ```bash
   docker service logs --tail 50 --follow taskflow_publisher
   ```

4. Em outro terminal, acompanhe os logs dos Workers:

   ```bash
   docker service logs --tail 50 --follow taskflow_worker
   ```

5. Em um terceiro terminal, conecte-se ao PostgreSQL:

   ```bash
   psql -h 10.10.136.16 -p 5432 -U USUARIO -d taskflow
   ```

   A senha será solicitada pelo cliente. Não a coloque diretamente no comando. Dentro do `psql`, execute a consulta de leitura:

   ```sql
   SELECT COUNT(*) AS total_tarefas FROM tasks;
   SELECT * FROM tasks LIMIT 10;
   ```

   Para acompanhar a quantidade de registros automaticamente a cada dois segundos, execute novamente a consulta `SELECT COUNT(*) AS total_tarefas FROM tasks;` e, em seguida, `\watch 2`. O `\watch` repete a última consulta; encerre com `Ctrl+C`. Use `SELECT * ... LIMIT 10` separadamente para inspecionar alguns registros sem despejar toda a tabela no terminal.

6. Em um quarto terminal, consulte o cache Redis. Primeiro, verifique a existência, o tipo e o TTL da chave de listagem:

   ```bash
   docker run --rm redis:7-alpine redis-cli \
     -h 10.10.136.21 -p 6379 EXISTS taskflow:tasks:list

   docker run --rm redis:7-alpine redis-cli \
     -h 10.10.136.21 -p 6379 TYPE taskflow:tasks:list

   docker run --rm redis:7-alpine redis-cli \
     -h 10.10.136.21 -p 6379 TTL taskflow:tasks:list
   ```

   Para visualizar as tarefas representadas no valor armazenado em cache:

   ```bash
   docker run --rm redis:7-alpine redis-cli --raw \
     -h 10.10.136.21 -p 6379 GET taskflow:tasks:list
   ```

   O `GET` mostra o JSON armazenado naquele instante. Se retornar `(nil)`, a chave não existe naquele momento; faça uma consulta de listagem pela interface/API e consulte novamente. Lembre-se de que o Redis contém uma cópia temporária, não os registros persistentes definitivos — esses ficam no PostgreSQL.

   Para observar o TTL continuamente:

   ```bash
   docker run --rm redis:7-alpine sh -c '
   while true; do
     printf "%s TTL=" "$(date +%H:%M:%S)"
     redis-cli -h 10.10.136.21 -p 6379 TTL taskflow:tasks:list
     sleep 1
   done'
   ```

   Interrompa com `Ctrl+C`. Esse monitoramento consulta somente a chave conhecida da aplicação.

### 11.2. Enviar uma tarefa e acompanhar o fluxo

Com os observadores preparados:

1. Pela interface, envie um texto de teste e selecione uma operação, por exemplo `text_stats`.
2. Observe a interface: a tarefa deve aparecer e seu estado deve evoluir conforme o processamento.
3. No terminal do Publisher, procure os registros produzidos durante a publicação da tarefa.
4. No terminal dos Workers, procure os registros produzidos durante o consumo e processamento.
5. Na interface RabbitMQ Management, selecione o Virtual Host `sd-projeto` e a fila `taskflow.tasks`. Observe `Ready`, `Unacked` e `Consumers` durante o envio e o consumo.
6. No `psql`, observe se o registro da tarefa e seu resultado aparecem na tabela `tasks`.
7. Depois de uma consulta de leitura pela interface, consulte novamente a chave `taskflow:tasks:list` no Redis para verificar o cache.
8. Confirme na interface que a tarefa terminou e que o resultado esperado foi apresentado.

O processamento pode ser rápido. Por isso, talvez não seja possível enxergar uma mensagem parada em `Ready` ou `Unacked`: a fila pode voltar a zero logo após o Worker consumir a mensagem. Isso não indica falha por si só. Para a demonstração, deixe a tela da fila aberta antes de enviar a tarefa e observe os contadores durante o envio.

### 11.3. O que cada observador comprova

| Componente / observador | Evidência que pode ser observada | O que não comprova isoladamente |
| --- | --- | --- |
| Frontend | Envio da tarefa, estado e resultado exibidos ao usuário | Qual nó do Swarm atendeu à conexão ou o estado interno de cada dependência |
| Logs do Publisher | Atividade do serviço responsável por publicar tarefas | Que o Worker concluiu e persistiu o resultado |
| RabbitMQ Management | Mensagens prontas (`Ready`), não confirmadas (`Unacked`) e consumidores (`Consumers`) na fila | Persistência final no PostgreSQL ou resultado correto do processamento |
| Logs dos Workers | Atividade de consumo e execução nos Workers | Persistência confirmada, a menos que isso esteja explicitamente registrado no log |
| PostgreSQL | Registro persistido da tarefa e dos dados/resultados armazenados | Que uma leitura recente foi atendida pelo Redis |
| Redis (`EXISTS`, `TYPE`, `GET` e `TTL`) | Existência, tipo, conteúdo JSON e tempo restante da chave de cache | Persistência definitiva ou que o valor foi criado exclusivamente pela requisição demonstrada; o Redis é compartilhado |
| Portainer | Estado da stack, serviços, réplicas, tarefas e nós de execução | Conteúdo SQL, payloads AMQP ou valor/TTL das chaves Redis |

**Como interpretar o Redis durante a demonstração:** o TaskFlow utiliza Cache-Aside. Uma leitura da API tenta obter o valor no Redis; em caso de cache miss, a API consulta o PostgreSQL e grava o resultado no Redis com TTL padrão de 30 segundos. Um TTL positivo diminui com o tempo. Quando a chave expira, a próxima leitura pode consultar o PostgreSQL e preencher o cache novamente. A leitura de uma chave existente não renova, por si só, o TTL. Como o Redis é compartilhado, a variação do TTL é uma evidência complementar, não uma prova isolada de qual cliente gravou a chave.

**Como interpretar o RabbitMQ:** a fila é o intermediário assíncrono entre Publisher e Workers. `Ready` representa mensagens aguardando consumo; `Unacked` representa mensagens entregues a consumidores, mas ainda não confirmadas; `Consumers` informa quantos consumidores estão registrados. Os valores são dinâmicos e podem mudar rapidamente.

### 11.4. Confirmar em qual nó os serviços estão executando

Para associar a atividade observada às máquinas do cluster, consulte em outro terminal:

```bash
for servico in taskflow_api taskflow_publisher taskflow_worker taskflow_frontend; do
  echo ""
  echo "========== ${servico} =========="

  replicas=$(docker service ls \
    --filter "name=${servico}" \
    --format '{{.Replicas}}')

  echo "Réplicas (em execução/desejadas): ${replicas:-Indisponível}"
  echo "------------------------------------------------------------"

  docker service ps "$servico" \
    --filter desired-state=running \
    --format '{{.Name}}|{{.CurrentState}}|{{.Node}}' |
  while IFS='|' read -r tarefa estado no; do
    ip=$(docker node inspect "$no" \
      --format '{{.Status.Addr}}' 2>/dev/null)

    printf "Tarefa: %-30s Estado: %-15s Nó: %-15s IP: %s\n" \
      "$tarefa" "$estado" "$no" "${ip:-Indisponível}"
  done
done
```

O Swarm pode reposicionar tarefas; portanto, a localização deve ser consultada durante a demonstração, e não presumida a partir do endereço do frontend.

### 11.5. Cuidados durante o monitoramento

- Use somente contas e permissões autorizadas para PostgreSQL, RabbitMQ Management e Portainer.
- Não execute `MONITOR` no Redis compartilhado: ele pode gerar grande volume de saída e expor dados de outros clientes.
- Evite `KEYS *` no Redis compartilhado; consulte as chaves conhecidas do TaskFlow.
- Não publique textos enviados, resultados, credenciais ou saídas que possam conter dados de outros usuários.
- Não altere filas, mensagens, chaves, TTLs, bancos, serviços ou configurações para produzir uma demonstração.
- Encerre os acompanhamentos de logs e consultas com `Ctrl+C`; isso interrompe somente a visualização no terminal.

## 12. Recuperação da aplicação após desligamento do cluster

Após o desligamento e a posterior inicialização das máquinas do laboratório, os serviços da aplicação podem não estar imediatamente disponíveis. O Docker Swarm normalmente tenta restabelecer as tarefas automaticamente, mas é importante verificar seu estado antes de realizar qualquer intervenção.

A recuperação deve ser feita a partir de um Manager autorizado, utilizando exclusivamente comandos direcionados aos serviços da stack `taskflow`.

### 12.1. Verificar os nós do cluster

```bash
docker node ls
```

Confirme se os nós necessários estão disponíveis (`Ready`) e ativos (`Active`).

### 12.2. Verificar os serviços da aplicação

```bash
docker stack services taskflow
```

A quantidade esperada de réplicas é:

| Serviço | Réplicas |
| --- | ---: |
| taskflow_frontend | 1/1 |
| taskflow_api | 1/1 |
| taskflow_publisher | 1/1 |
| taskflow_worker | 2/2 |

### 12.3. Identificar tarefas e possíveis falhas

```bash
docker service ps taskflow_api
docker service ps taskflow_frontend
docker service ps taskflow_publisher
docker service ps taskflow_worker
```

Para consultar os registros de execução:

```bash
docker service logs --tail 50 taskflow_api
docker service logs --tail 50 taskflow_frontend
docker service logs --tail 50 taskflow_publisher
docker service logs --tail 50 taskflow_worker
```

### 12.4. Recuperar serviços inoperantes

Se algum serviço estiver inoperante, mas os nós estiverem disponíveis e não houver problemas de infraestrutura pendentes, pode-se solicitar ao Swarm a recriação de suas tarefas.

Execute somente o comando correspondente ao serviço que necessita de recuperação:

```bash
docker service update --force taskflow_api
docker service update --force taskflow_frontend
docker service update --force taskflow_publisher
docker service update --force taskflow_worker
```

**Atenção:** não é necessário executar todos os comandos. O parâmetro `--force` força a atualização do serviço, recriando suas tarefas sem alterar sua configuração. A operação pode causar uma breve indisponibilidade.

Se as réplicas desejadas estiverem configuradas como zero, ou se as tarefas estiverem pendentes devido a nós indisponíveis, investigue a situação antes de qualquer alteração.

### 12.5. Confirmar a recuperação

Após a intervenção, verifique novamente:

```bash
docker stack services taskflow
docker stack ps taskflow
```

Confirme se todas as réplicas estão em execução.

Verifique também a saúde da API:

```bash
curl -i http://10.10.136.18:8001/health
```

O resultado esperado indica:

- `status`: healthy;
- `database`: connected;
- `redis`: connected.

### 12.6. Testar a aplicação

Acesse a interface:

<http://10.10.136.18:8080>

Envie uma nova tarefa e confirme se o processamento é concluído corretamente.

### Observações importantes

- Não execute novamente o processo de implantação se a stack já estiver configurada.
- Não utilize `docker stack rm`, `docker swarm leave`, `docker swarm init` ou comandos de remoção de volumes.
- Não reinicie nem reconfigure PostgreSQL, RabbitMQ ou Redis, pois são serviços compartilhados do laboratório.
- Não altere configurações de nós, redes ou serviços de outras aplicações.
- Se algum nó estiver indisponível ou houver falhas persistentes, procure o responsável pelo cluster antes de realizar alterações.

A recuperação descrita é direcionada exclusivamente aos serviços da aplicação TaskFlow e não exige a reconstrução do projeto ou a criação de uma nova stack.

## 13. Validação funcional de ponta a ponta

A validação deve combinar evidências de infraestrutura e uma tarefa real:

1. Acesse `http://10.10.136.18:8080`.
2. Envie um texto de teste e selecione uma operação, por exemplo `text_stats`.
3. Confirme que a API recebeu a solicitação e que a tarefa aparece na interface.
4. Consulte os logs de `taskflow_publisher` e `taskflow_worker` para verificar a atividade de publicação e consumo.
5. Confirme que a tarefa termina como concluída e que o resultado é exibido.
6. Quando houver acesso SQL, confirme a persistência no PostgreSQL.
7. Consulte Redis para verificar as chaves de cache após uma consulta de leitura.

Uma tarefa concluída, com resultado retornado e persistido, comprova o fluxo principal da aplicação. As verificações individuais de Redis, RabbitMQ e PostgreSQL complementam essa evidência e ajudam a localizar falhas por camada.

## 14. Execução local para testes (não é o cluster)

O arquivo `compose.teste_local.yml` cria um ambiente isolado com PostgreSQL, RabbitMQ, Redis, API, Publisher, Workers e frontend. Ele é destinado a testes locais e não é o arquivo de implantação do laboratório.

Na raiz do projeto:

```bash
docker compose -f compose.teste_local.yml up -d --build
docker compose -f compose.teste_local.yml ps
docker compose -f compose.teste_local.yml logs -f
```

A interface local fica em `http://localhost:8080` e a API em `http://localhost:8000`. Para encerrar **somente o ambiente local**:

```bash
docker compose -f compose.teste_local.yml down
```

Não execute esse comando esperando encerrar a stack do laboratório; ele atua apenas sobre o projeto Compose local.

## 15. Segurança e cuidados operacionais

- PostgreSQL, RabbitMQ e Redis são serviços externos compartilhados; não os inclua na stack TaskFlow.
- Não execute `docker stack rm`, `docker volume rm`, `docker swarm leave` ou `docker swarm init` como tentativa de diagnóstico ou recuperação do cluster.
- Não reinicie, reconfigure ou instale componentes no Swarm/Portainer sem autorização do responsável pelo laboratório.
- Não remova nem recrie a rede `taskflow_cluster_rede` enquanto a stack depender dela.
- Não execute comandos destrutivos no PostgreSQL nem altere filas, Virtual Hosts, políticas ou chaves compartilhadas.
- Não compartilhe `.env`, senhas, tokens, saída completa de `docker stack config` ou dados pessoais presentes em tarefas.
- A documentação do cluster contém informações administrativas e endereços repetidos para alguns nós; confirme os dados com o responsável antes de qualquer manutenção.
- Atualizar o código no GitHub não atualiza automaticamente os containers em execução: uma nova versão exige construir/publicar imagens e atualizar a stack por procedimento autorizado.

## 16. Repositório

Código-fonte: [github.com/pedrogabriel123/TaskFlow-Cluster-latest](https://github.com/pedrogabriel123/TaskFlow-Cluster-latest.git).
