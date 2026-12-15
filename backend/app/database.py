
import uuid

from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.config import ConfiguracoesPostgreSQL


TASK_STATUSES = ("pending", "processing", "completed", "failed")


def obter_dsn():
    return ConfiguracoesPostgreSQL.carregar().obter_dsn()


@contextmanager
def get_connection():
    """Abre uma conexão PostgreSQL com commit e rollback automáticos."""
    with psycopg.connect(obter_dsn(), row_factory=dict_row) as conexao:
        yield conexao


def init_db():
    """Inicializa as tabelas necessárias ao TaskFlow."""
    with get_connection() as conexao:
        conexao.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id UUID PRIMARY KEY,
                input_text TEXT NOT NULL,
                operation VARCHAR(50) NOT NULL,
                status VARCHAR(20) NOT NULL
                    CHECK (status IN (
                        'pending', 'processing', 'completed', 'failed'
                    )),
                result TEXT,
                execution_token UUID,
                processing_started_at TIMESTAMPTZ,
                lease_expires_at TIMESTAMPTZ,
                attempt_count INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)

        
        conexao.execute("""
            CREATE TABLE IF NOT EXISTS outbox (
                event_id UUID PRIMARY KEY,
                task_id UUID NOT NULL REFERENCES tasks(id)
                    ON DELETE RESTRICT,
                event_type VARCHAR(100) NOT NULL,
                payload JSONB NOT NULL,
                status VARCHAR(20) NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'published')),
                attempt_count INTEGER NOT NULL DEFAULT 0,
                last_error TEXT,
                claimed_by UUID,
                claim_expires_at TIMESTAMPTZ,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                published_at TIMESTAMPTZ
            )
        """)

        # Migração compatível com bancos já existentes.
        conexao.execute("""
            ALTER TABLE outbox
            ADD COLUMN IF NOT EXISTS claimed_by UUID
        """)

        conexao.execute("""
            ALTER TABLE outbox
            ADD COLUMN IF NOT EXISTS claim_expires_at TIMESTAMPTZ
        """)

        conexao.execute("""
            CREATE INDEX IF NOT EXISTS idx_outbox_status_created
            ON outbox(status, created_at, event_id)
        """)

        conexao.execute("""
            CREATE INDEX IF NOT EXISTS idx_outbox_claim
            ON outbox(status, claim_expires_at, created_at)
        """)



def create_task(input_text, operation):
    """Cria a tarefa e o evento Outbox na mesma transação."""
    task_id = uuid.uuid4()
    event_id = uuid.uuid4()

    payload = {
        "event_id": str(event_id),
        "event_type": "task.created",
        "task_id": str(task_id),
    }

    with get_connection() as conexao:
        tarefa = conexao.execute("""
            INSERT INTO tasks (
                id, input_text, operation, status
            )
            VALUES (%s, %s, %s, 'pending')
            RETURNING *
        """, (task_id, input_text, operation)).fetchone()

        conexao.execute("""
            INSERT INTO outbox (
                event_id, task_id, event_type, payload
            )
            VALUES (%s, %s, %s, %s)
        """, (
            event_id,
            task_id,
            "task.created",
            Jsonb(payload),
        ))

        return tarefa



def reivindicar_eventos_pendentes(
    limite=10,
    publicador_id=None,
    duracao_lease=300,
):
    """
    Reivindica atomicamente eventos pendentes da Outbox.

    Cada evento fica reservado para um Publisher até a expiração
    da lease ou até a liberação explícita da reivindicação.
    """
    if not 1 <= limite <= 100:
        raise ValueError("O limite deve estar entre 1 e 100.")

    if duracao_lease <= 0:
        raise ValueError("A duração da lease deve ser positiva.")

    publicador_id = uuid.UUID(str(publicador_id or uuid.uuid4()))

    with get_connection() as conexao:
        eventos = conexao.execute("""
            WITH eventos_disponiveis AS (
                SELECT event_id
                FROM outbox
                WHERE status = 'pending'
                  AND (
                      claimed_by IS NULL
                      OR claim_expires_at <= NOW()
                  )
                ORDER BY created_at, event_id
                LIMIT %s
                FOR UPDATE SKIP LOCKED
            )
            UPDATE outbox AS o
            SET claimed_by = %s,
                claim_expires_at =
                    NOW() + (%s * INTERVAL '1 second')
            FROM eventos_disponiveis AS e
            WHERE o.event_id = e.event_id
            RETURNING o.*
        """, (
            limite,
            publicador_id,
            duracao_lease,
        )).fetchall()

    return eventos


def marcar_evento_publicado(event_id, publicador_id):
    """
    Marca o evento como publicado somente se a reivindicação
    ainda pertencer ao Publisher informado.
    """
    event_id = uuid.UUID(str(event_id))
    publicador_id = uuid.UUID(str(publicador_id))

    with get_connection() as conexao:
        cursor = conexao.execute("""
            UPDATE outbox
            SET status = 'published',
                published_at = NOW(),
                last_error = NULL,
                claimed_by = NULL,
                claim_expires_at = NULL
            WHERE event_id = %s
              AND status = 'pending'
              AND claimed_by = %s
              AND claim_expires_at > NOW()
        """, (event_id, publicador_id))

        return cursor.rowcount == 1


def registrar_falha_publicacao(
    event_id,
    erro,
    publicador_id,
):
    """
    Registra a falha e libera o evento para nova tentativa,
    desde que a reivindicação ainda pertença ao Publisher.
    """
    event_id = uuid.UUID(str(event_id))
    publicador_id = uuid.UUID(str(publicador_id))

    with get_connection() as conexao:
        cursor = conexao.execute("""
            UPDATE outbox
            SET attempt_count = attempt_count + 1,
                last_error = %s,
                claimed_by = NULL,
                claim_expires_at = NULL
            WHERE event_id = %s
              AND status = 'pending'
              AND claimed_by = %s
              AND claim_expires_at > NOW()
        """, (
            str(erro)[:4000],
            event_id,
            publicador_id,
        ))

        return cursor.rowcount == 1



def get_task(task_id):
    task_id = uuid.UUID(str(task_id))
    with get_connection() as conexao:
        return conexao.execute("""
            SELECT *
            FROM tasks
            WHERE id = %s
        """, (task_id,)).fetchone()


def list_tasks():
    with get_connection() as conexao:
        return conexao.execute("""
            SELECT *
            FROM tasks
            ORDER BY created_at DESC
        """).fetchall()


def iniciar_execucao(task_id, execution_token, lease_seconds=120):
    """Adquire atomicamente uma tarefa pendente ou com lease expirada."""
    task_id = uuid.UUID(str(task_id))
    execution_token = uuid.UUID(str(execution_token))
    if lease_seconds <= 0:
        raise ValueError("A duração da lease deve ser positiva.")

    with get_connection() as conexao:
        tarefa = conexao.execute("""
            UPDATE tasks
            SET status = 'processing',
                execution_token = %s,
                processing_started_at = NOW(),
                lease_expires_at = NOW() + (%s * INTERVAL '1 second'),
                attempt_count = attempt_count + 1,
                updated_at = NOW()
            WHERE id = %s
              AND (
                    status = 'pending'
                    OR (
                        status = 'processing'
                        AND (
                            lease_expires_at IS NULL
                            OR lease_expires_at <= NOW()
                        )
                    )
              )
            RETURNING *
        """, (execution_token, lease_seconds, task_id)).fetchone()

        if tarefa is not None:
            return tarefa

        return conexao.execute("""
            SELECT * FROM tasks WHERE id = %s
        """, (task_id,)).fetchone()


def renovar_lease(task_id, execution_token, lease_seconds=120):
    task_id = uuid.UUID(str(task_id))
    execution_token = uuid.UUID(str(execution_token))
    if lease_seconds <= 0:
        raise ValueError("A duração da lease deve ser positiva.")

    with get_connection() as conexao:
        cursor = conexao.execute("""
            UPDATE tasks
            SET lease_expires_at = NOW() + (%s * INTERVAL '1 second'),
                updated_at = NOW()
            WHERE id = %s
              AND status = 'processing'
              AND execution_token = %s
              AND lease_expires_at > NOW()
        """, (lease_seconds, task_id, execution_token))

        return cursor.rowcount == 1


def concluir_tarefa(task_id, execution_token, result):
    task_id = uuid.UUID(str(task_id))
    execution_token = uuid.UUID(str(execution_token))
    with get_connection() as conexao:
        cursor = conexao.execute("""
            UPDATE tasks
            SET status = 'completed',
                result = %s,
                execution_token = NULL,
                processing_started_at = NULL,
                lease_expires_at = NULL,
                updated_at = NOW()
            WHERE id = %s
              AND status = 'processing'
              AND execution_token = %s
              AND lease_expires_at > NOW()
        """, (result, task_id, execution_token))

        return cursor.rowcount == 1


def falhar_tarefa(task_id, execution_token, erro):
    task_id = uuid.UUID(str(task_id))
    execution_token = uuid.UUID(str(execution_token))
    with get_connection() as conexao:
        cursor = conexao.execute("""
            UPDATE tasks
            SET status = 'failed',
                result = %s,
                execution_token = NULL,
                processing_started_at = NULL,
                lease_expires_at = NULL,
                updated_at = NOW()
            WHERE id = %s
              AND status = 'processing'
              AND execution_token = %s
              AND lease_expires_at > NOW()
        """, (erro, task_id, execution_token))

        return cursor.rowcount == 1


def liberar_execucao(task_id, execution_token):
    task_id = uuid.UUID(str(task_id))
    execution_token = uuid.UUID(str(execution_token))
    with get_connection() as conexao:
        cursor = conexao.execute("""
            UPDATE tasks
            SET status = 'pending',
                execution_token = NULL,
                processing_started_at = NULL,
                lease_expires_at = NULL,
                updated_at = NOW()
            WHERE id = %s
              AND status = 'processing'
              AND execution_token = %s
              AND lease_expires_at > NOW()
        """, (task_id, execution_token))

        return cursor.rowcount == 1


def verificar_conexao():
    with get_connection() as conexao:
        conexao.execute("SELECT 1")

    return True
