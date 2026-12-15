
import uuid

from publisher import publisher


def criar_evento():
    return {
        "event_id": uuid.uuid4(),
        "task_id": uuid.uuid4(),
        "payload": {
            "event_type": "task.created",
            "task_id": str(uuid.uuid4()),
        },
    }


class FilaFalsa:
    def __init__(self, falhar=False):
        self.falhar = falhar
        self.publicacoes = []

    def publicar_mensagem(self, corpo, event_id, task_id):
        if self.falhar:
            raise ConnectionError("RabbitMQ indisponível.")

        self.publicacoes.append({
            "corpo": corpo,
            "event_id": event_id,
            "task_id": task_id,
        })

        return str(event_id)


def test_publica_evento_reivindicado(monkeypatch):
    evento = criar_evento()
    fila = FilaFalsa()

    reivindicacoes = []
    eventos_publicados = []

    def reivindicar(**kwargs):
        reivindicacoes.append(kwargs)
        return [evento]

    def marcar(event_id, publicador_id):
        eventos_publicados.append((event_id, publicador_id))
        return True

    monkeypatch.setattr(
        publisher,
        "reivindicar_eventos_pendentes",
        reivindicar,
    )
    monkeypatch.setattr(
        publisher,
        "marcar_evento_publicado",
        marcar,
    )

    publicador = publisher.Publicador(fila)

    quantidade = publicador.publicar_eventos_pendentes()

    assert quantidade == 1
    assert len(fila.publicacoes) == 1
    assert len(reivindicacoes) == 1
    assert eventos_publicados[0][0] == evento["event_id"]
    assert eventos_publicados[0][1] == publicador.publicador_id

    assert reivindicacoes[0]["publicador_id"] == publicador.publicador_id
    assert reivindicacoes[0]["duracao_lease"] == 300


def test_nao_publica_quando_nao_ha_eventos(monkeypatch):
    fila = FilaFalsa()

    monkeypatch.setattr(
        publisher,
        "reivindicar_eventos_pendentes",
        lambda **kwargs: [],
    )

    publicador = publisher.Publicador(fila)

    quantidade = publicador.publicar_eventos_pendentes()

    assert quantidade == 0
    assert fila.publicacoes == []


def test_libera_evento_apos_falha_de_publicacao(monkeypatch):
    evento = criar_evento()
    fila = FilaFalsa(falhar=True)

    falhas_registradas = []

    monkeypatch.setattr(
        publisher,
        "reivindicar_eventos_pendentes",
        lambda **kwargs: [evento],
    )

    def registrar(event_id, erro, publicador_id):
        falhas_registradas.append(
            (event_id, erro, publicador_id)
        )
        return True

    monkeypatch.setattr(
        publisher,
        "registrar_falha_publicacao",
        registrar,
    )

    publicador = publisher.Publicador(fila)

    quantidade = publicador.publicar_eventos_pendentes()

    assert quantidade == 0
    assert len(falhas_registradas) == 1

    event_id, erro, publicador_id = falhas_registradas[0]

    assert event_id == evento["event_id"]
    assert isinstance(erro, ConnectionError)
    assert publicador_id == publicador.publicador_id


def test_mantem_lease_quando_falha_atualizacao_apos_publicacao(
    monkeypatch,
):
    evento = criar_evento()
    fila = FilaFalsa()

    falhas_registradas = []

    monkeypatch.setattr(
        publisher,
        "reivindicar_eventos_pendentes",
        lambda **kwargs: [evento],
    )

    def falhar_ao_marcar(event_id, publicador_id):
        raise RuntimeError("PostgreSQL indisponível.")

    def registrar(*args):
        falhas_registradas.append(args)
        return True

    monkeypatch.setattr(
        publisher,
        "marcar_evento_publicado",
        falhar_ao_marcar,
    )

    monkeypatch.setattr(
        publisher,
        "registrar_falha_publicacao",
        registrar,
    )

    publicador = publisher.Publicador(fila)

    quantidade = publicador.publicar_eventos_pendentes()

    assert quantidade == 0
    assert len(fila.publicacoes) == 1

    # Não libera a lease porque o RabbitMQ já confirmou
    # a publicação. A recuperação ocorrerá por expiração.
    assert falhas_registradas == []
