import json
import logging
import threading
import uuid

from app.database import (
    get_task,
    iniciar_execucao,
    renovar_lease,
    concluir_tarefa,
    falhar_tarefa,
    liberar_execucao,
)
from app.processing import process_text
from app.cache import invalidar_cache_tarefa
from messaging.rabbitmq_queue import RabbitMQQueue

DURACAO_LEASE = 120
INTERVALO_HEARTBEAT = 30

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(threadName)s | %(message)s",
)
logger = logging.getLogger("taskflow.worker")


def executar_heartbeat(task_id, execution_token, parar, propriedade_perdida):
    """Renova exclusivamente a lease no PostgreSQL; nunca toca no canal Pika."""
    while not parar.wait(INTERVALO_HEARTBEAT):
        try:
            if not renovar_lease(task_id, execution_token, lease_seconds=DURACAO_LEASE):
                logger.warning("Lease perdida para a tarefa %s.", task_id)
                propriedade_perdida.set()
                return
        except Exception:
            logger.exception("Falha ao renovar lease da tarefa %s.", task_id)
            propriedade_perdida.set()
            return


def processar_evento(corpo):
    evento = json.loads(corpo.decode("utf-8") if isinstance(corpo, bytes) else corpo)
    event_id = evento.get("event_id")
    event_type = evento.get("event_type")
    task_id = evento.get("task_id")
    if not all((event_id, event_type, task_id)):
        raise ValueError("Mensagem sem event_id, event_type ou task_id.")
    if event_type != "task.created":
        raise ValueError(f"Tipo de evento desconhecido: {event_type}")

    tarefa = get_task(task_id)
    if tarefa is None:
        raise ValueError(f"A tarefa {task_id} não existe no PostgreSQL.")
    if tarefa["status"] in ("completed", "failed"):
        invalidar_cache_tarefa(task_id)
        return "ack"

    token = uuid.uuid4()
    tarefa = iniciar_execucao(task_id, token, lease_seconds=DURACAO_LEASE)
    if tarefa is None:
        raise RuntimeError(f"Tarefa {task_id} desapareceu durante aquisição.")
    if tarefa["execution_token"] != token:
        # Outra réplica possui a lease. NACK sem requeue imediato encaminha
        # para a fila TTL de retentativa declarada no adaptador.
        if tarefa["status"] in ("completed", "failed"):
            return "ack"
        return "retry"

    invalidar_cache_tarefa(task_id)
    parar = threading.Event()
    propriedade_perdida = threading.Event()
    heartbeat = threading.Thread(
        target=executar_heartbeat,
        args=(task_id, token, parar, propriedade_perdida),
        name=f"heartbeat-{str(task_id)[:8]}",
        daemon=True,
    )
    heartbeat.start()
    try:
        resultado = process_text(tarefa["input_text"], tarefa["operation"])
    except ValueError as erro:
        parar.set()
        heartbeat.join()
        if propriedade_perdida.is_set():
            return "retry"
        registrada = falhar_tarefa(task_id, token, str(erro))
        if registrada:
            invalidar_cache_tarefa(task_id)
        return "ack" if registrada else "retry"
    except Exception:
        parar.set()
        heartbeat.join()
        if not propriedade_perdida.is_set():
            if liberar_execucao(task_id, token):
                invalidar_cache_tarefa(task_id)
        raise
    finally:
        parar.set()
        heartbeat.join()

    if propriedade_perdida.is_set():
        return "retry"
    concluida = concluir_tarefa(task_id, token, resultado)
    if concluida:
        invalidar_cache_tarefa(task_id)
    return "ack" if concluida else "retry"


def ao_receber(canal, entrega, propriedades, corpo):
    try:
        resultado = processar_evento(corpo)
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as erro:
        # Mensagem inválida ou evento incompatível: não repetir indefinidamente.
        logger.error("Mensagem descartada: %s", erro)
        canal.basic_ack(delivery_tag=entrega.delivery_tag)
        return
    except Exception:
        logger.exception("Falha transitória no processamento; mensagem será retentada.")
        canal.basic_nack(delivery_tag=entrega.delivery_tag, requeue=False)
        return

    if resultado == "ack":
        canal.basic_ack(delivery_tag=entrega.delivery_tag)
    else:
        canal.basic_nack(delivery_tag=entrega.delivery_tag, requeue=False)


def iniciar_worker():
    while True:
        try:
            RabbitMQQueue().consumir(ao_receber)
        except KeyboardInterrupt:
            logger.info("Encerramento solicitado.")
            return
        except Exception:
            logger.exception("Conexão RabbitMQ interrompida; nova tentativa em 5 segundos.")
            threading.Event().wait(5)


if __name__ == "__main__":
    iniciar_worker()
