
import logging
import time
import uuid

from app.database import (
    reivindicar_eventos_pendentes,
    marcar_evento_publicado,
    registrar_falha_publicacao,
)
from messaging.rabbitmq_queue import RabbitMQQueue

logger = logging.getLogger(__name__)


class Publicador:
    def __init__(
        self,
        fila,
        intervalo_verificacao=5,
        tamanho_lote=10,
        duracao_lease=300,
    ):
        if intervalo_verificacao < 1:
            raise ValueError("O intervalo deve ser de pelo menos 1 segundo.")

        if not 1 <= tamanho_lote <= 100:
            raise ValueError("O tamanho do lote deve estar entre 1 e 100.")

        if duracao_lease <= 0:
            raise ValueError("A duração da lease deve ser positiva.")

        self.fila = fila
        self.intervalo_verificacao = intervalo_verificacao
        self.tamanho_lote = tamanho_lote
        self.duracao_lease = duracao_lease

        # Identidade exclusiva desta instância do Publisher.
        self.publicador_id = uuid.uuid4()

    def publicar_eventos_pendentes(self):
        eventos = reivindicar_eventos_pendentes(
            limite=self.tamanho_lote,
            publicador_id=self.publicador_id,
            duracao_lease=self.duracao_lease,
        )

        if not eventos:
            return 0

        quantidade_publicada = 0

        for evento in eventos:
            event_id = evento["event_id"]

            try:
                # Publica no RabbitMQ e aguarda a confirmação do broker.
                mensagem = self.fila.publicar_mensagem(
                    corpo=evento["payload"],
                    event_id=event_id,
                    task_id=evento["task_id"],
                )

            except Exception as erro:
                logger.exception(
                    "Falha ao publicar evento %s no RabbitMQ.",
                    event_id,
                )

                try:
                    liberado = registrar_falha_publicacao(
                        event_id,
                        erro,
                        self.publicador_id,
                    )

                    if not liberado:
                        logger.warning(
                            "Não foi possível liberar o evento %s: "
                            "a reivindicação não pertence mais a este Publisher.",
                            event_id,
                        )

                except Exception:
                    # Se o PostgreSQL estiver indisponível,
                    # a lease expirará e permitirá nova tentativa.
                    logger.exception(
                        "Falha ao registrar erro do evento %s.",
                        event_id,
                    )

                continue

            # A publicação foi confirmada pelo RabbitMQ.
            # Se o PostgreSQL falhar aqui, não liberamos a lease:
            # ela expirará naturalmente, evitando retry imediato.
            try:
                atualizado = marcar_evento_publicado(
                    event_id,
                    self.publicador_id,
                )

                if atualizado:
                    quantidade_publicada += 1
                    logger.info(
                        "Evento %s publicado e confirmado: %s",
                        event_id,
                        mensagem,
                    )
                else:
                    logger.warning(
                        "Evento %s foi publicado, mas não pôde ser "
                        "marcado como publicado. Verifique a reivindicação.",
                        event_id,
                    )

            except Exception:
                logger.exception(
                    "RabbitMQ confirmou o evento %s, mas houve falha "
                    "ao atualizar a Outbox. A lease será mantida.",
                    event_id,
                )

        return quantidade_publicada

    def executar(self):
        logger.info(
            "Publisher RabbitMQ iniciado. Identificador: %s",
            self.publicador_id,
        )

        while True:
            try:
                self.publicar_eventos_pendentes()

            except Exception:
                logger.exception("Erro no ciclo do Publisher.")

            time.sleep(self.intervalo_verificacao)


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )

    Publicador(RabbitMQQueue()).executar()


if __name__ == "__main__":
    main()
