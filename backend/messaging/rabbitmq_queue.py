import json
import logging

import pika

from app.config import ConfiguracoesRabbitMQ

logger = logging.getLogger(__name__)


class RabbitMQQueue:
    """Adaptador RabbitMQ: publicação confirmada e consumo com ACK/NACK."""

    def __init__(self, configuracoes=None):
        self.config = configuracoes or ConfiguracoesRabbitMQ.carregar()

    def _nova_conexao(self):
        credenciais = pika.PlainCredentials(self.config.usuario, self.config.senha)
        parametros = pika.ConnectionParameters(
            host=self.config.host,
            port=self.config.porta,
            virtual_host=self.config.vhost,
            credentials=credenciais,
            heartbeat=600,
            blocked_connection_timeout=300,
            connection_attempts=3,
            retry_delay=3,
        )
        return pika.BlockingConnection(parametros)

    def _declarar_topologia(self, canal):
        fila = self.config.fila
        exchange_retentativa = f"{fila}.retry.exchange"
        fila_retentativa = f"{fila}.retry"
        chave_retentativa = f"{fila}.retry"

        canal.exchange_declare(exchange=exchange_retentativa, exchange_type="direct", durable=True)
        canal.queue_declare(
            queue=fila,
            durable=True,
            arguments={
                "x-dead-letter-exchange": exchange_retentativa,
                "x-dead-letter-routing-key": chave_retentativa,
            },
        )
        canal.queue_declare(
            queue=fila_retentativa,
            durable=True,
            arguments={
                "x-message-ttl": 5000,
                "x-dead-letter-exchange": "",
                "x-dead-letter-routing-key": fila,
            },
        )
        canal.queue_bind(queue=fila_retentativa, exchange=exchange_retentativa, routing_key=chave_retentativa)

    def publicar_mensagem(self, corpo, event_id, task_id):
        if not isinstance(corpo, str):
            corpo = json.dumps(corpo, ensure_ascii=False)
        conexao = self._nova_conexao()
        try:
            canal = conexao.channel()
            self._declarar_topologia(canal)
            canal.confirm_delivery()
            canal.basic_publish(
                exchange="",
                routing_key=self.config.fila,
                body=corpo.encode("utf-8"),
                properties=pika.BasicProperties(
                    delivery_mode=2,
                    content_type="application/json",
                    content_encoding="utf-8",
                    message_id=str(event_id),
                    correlation_id=str(task_id),
                ),
                mandatory=True,
            )
            return str(event_id)
        finally:
            if conexao.is_open:
                conexao.close()

    def consumir(self, callback):
        """Executa callback(canal, entrega, propriedades, corpo); callback deve ACK/NACK."""
        conexao = self._nova_conexao()
        try:
            canal = conexao.channel()
            self._declarar_topologia(canal)
            canal.basic_qos(prefetch_count=1)

            def ao_receber(canal_atual, entrega, propriedades, corpo):
                callback(canal_atual, entrega, propriedades, corpo)

            canal.basic_consume(queue=self.config.fila, on_message_callback=ao_receber, auto_ack=False)
            logger.info("Consumindo RabbitMQ: fila=%s", self.config.fila)
            canal.start_consuming()
        finally:
            if conexao.is_open:
                conexao.close()
