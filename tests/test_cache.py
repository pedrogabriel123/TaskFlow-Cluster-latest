import json

from app.cache import CacheRedis
from app.config import ConfiguracoesRedis


class RedisFalso:
    def __init__(self):
        self.dados = {}

    def get(self, chave):
        return self.dados.get(chave)

    def setex(self, chave, ttl, valor):
        self.dados[chave] = valor

    def delete(self, *chaves):
        for chave in chaves:
            self.dados.pop(chave, None)

    def ping(self):
        return True


def criar_cache():
    config = ConfiguracoesRedis(True, "localhost", 6379, "", "", 0, 30, 0.1)
    cache = CacheRedis(config)
    cache._cliente = RedisFalso()
    return cache


def test_cache_armazena_e_recupera_json():
    cache = criar_cache()
    cache.armazenar("chave", {"status": "completed"})
    assert cache.obter("chave") == {"status": "completed"}


def test_cache_invalida_chaves():
    cache = criar_cache()
    cache.armazenar("tarefa:1", {"id": 1})
    cache.invalidar("tarefa:1")
    assert cache.obter("tarefa:1") is None


def test_cache_desabilitado():
    config = ConfiguracoesRedis(False, "localhost", 6379, "", "", 0, 30, 0.1)
    cache = CacheRedis(config)
    assert cache.obter("qualquer") is None
    cache.armazenar("qualquer", {"x": 1})
