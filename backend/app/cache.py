"""Cache Redis opcional; falhas no cache nunca interrompem a aplicação."""

import json
import logging
from typing import Any

try:
    import redis
    from redis.exceptions import RedisError
except ImportError:  # permite iniciar em modo degradado até instalar as dependências
    redis = None

    class RedisError(Exception):
        pass

from app.config import ConfiguracoesRedis

logger = logging.getLogger(__name__)



class CacheRedis:
    """Implementa cache-aside com fail-open e invalidação explícita."""

    def __init__(self, configuracoes: ConfiguracoesRedis | None = None):
        self._config = configuracoes
        self._cliente = None

    @property
    def config(self) -> ConfiguracoesRedis:
        if self._config is None:
            self._config = ConfiguracoesRedis.carregar()
        return self._config

    @property
    def cliente(self):
        if not self.config.habilitado:
            return None

        if self._cliente is None:
            if redis is None:
                logger.warning(
                    "Dependência redis-py ausente; cache desativado nesta execução."
                )
                return None

            self._cliente = redis.Redis(
                host=self.config.host,
                port=self.config.porta,
                username=self.config.usuario or None,
                password=self.config.senha or None,
                db=self.config.banco,
                socket_connect_timeout=self.config.timeout,
                socket_timeout=self.config.timeout,
                health_check_interval=30,
                decode_responses=True,
            )

        return self._cliente

    def obter(self, chave: str) -> Any | None:
        cliente = self.cliente
        if cliente is None:
            return None

        try:
            valor = cliente.get(chave)
            return json.loads(valor) if valor is not None else None
        except (RedisError, json.JSONDecodeError, TypeError):
            logger.warning(
                "Cache Redis indisponível ao consultar %s; usando PostgreSQL.",
                chave,
                exc_info=True,
            )
            return None

    def armazenar(self, chave: str, valor: Any, ttl: int | None = None) -> None:
        cliente = self.cliente
        if cliente is None:
            return

        try:
            cliente.setex(
                chave,
                ttl or self.config.ttl_segundos,
                json.dumps(
                    valor,
                    ensure_ascii=False,
                    separators=(",", ":"),
                    default=str,
                ),
            )
        except (RedisError, TypeError, ValueError):
            logger.warning(
                "Não foi possível armazenar %s no Redis.",
                chave,
                exc_info=True,
            )

    def invalidar(self, *chaves: str) -> None:
        cliente = self.cliente
        if cliente is None or not chaves:
            return

        try:
            cliente.delete(*chaves)
        except RedisError:
            logger.warning(
                "Não foi possível invalidar o cache Redis.",
                exc_info=True,
            )

    def verificar_conexao(self) -> bool:
        cliente = self.cliente
        if cliente is None:
            return False

        try:
            return bool(cliente.ping())
        except RedisError:
            return False


cache_redis = CacheRedis()



def chave_tarefa(task_id: str) -> str:
    return f"taskflow:task:{task_id}"


def invalidar_cache_tarefa(task_id: str) -> None:
    cache_redis.invalidar(chave_tarefa(str(task_id)), "taskflow:tasks:list")
