import os
from dataclasses import dataclass
from urllib.parse import quote

from dotenv import load_dotenv

load_dotenv()


def _booleano(nome: str, padrao: bool) -> bool:
    valor = os.getenv(nome)
    if valor is None:
        return padrao
    return valor.strip().lower() in {"1", "true", "yes", "sim", "on"}


@dataclass(frozen=True)
class ConfiguracoesPostgreSQL:
    host: str
    porta: int
    banco: str
    usuario: str
    senha: str

    @classmethod
    def carregar(cls):
        config = cls(
            host=os.getenv("POSTGRES_HOST", "").strip(),
            porta=int(os.getenv("POSTGRES_PORT", "5432")),
            banco=os.getenv("POSTGRES_DB", "").strip(),
            usuario=os.getenv("POSTGRES_USER", "").strip(),
            senha=os.getenv("POSTGRES_PASSWORD", ""),
        )
        if not all((config.host, config.banco, config.usuario, config.senha)):
            raise RuntimeError(
                "Configure POSTGRES_HOST, POSTGRES_DB, POSTGRES_USER e POSTGRES_PASSWORD."
            )
        return config

    def obter_dsn(self):
        return (
            f"postgresql://{quote(self.usuario, safe='')}:{quote(self.senha, safe='')}"
            f"@{self.host}:{self.porta}/{quote(self.banco, safe='')}"
        )


@dataclass(frozen=True)
class ConfiguracoesRabbitMQ:
    host: str
    porta: int
    usuario: str
    senha: str
    fila: str
    vhost: str

    @classmethod
    def carregar(cls):
        config = cls(
            host=os.getenv("RABBITMQ_HOST", "").strip(),
            porta=int(os.getenv("RABBITMQ_PORT", "5672")),
            usuario=os.getenv("RABBITMQ_USER", "").strip(),
            senha=os.getenv("RABBITMQ_PASSWORD", ""),
            fila=os.getenv("RABBITMQ_QUEUE", "taskflow.tasks").strip(),
            vhost=os.getenv("RABBITMQ_VHOST", "/"),
        )
        if not all((config.host, config.usuario, config.senha)):
            raise RuntimeError(
                "Configure RABBITMQ_HOST, RABBITMQ_USER e RABBITMQ_PASSWORD."
            )
        if not config.fila:
            raise RuntimeError("RABBITMQ_QUEUE não pode ser vazio.")
        return config


@dataclass(frozen=True)
class ConfiguracoesRedis:
    habilitado: bool
    host: str
    porta: int
    usuario: str
    senha: str
    banco: int
    ttl_segundos: int
    timeout: float

    @classmethod
    def carregar(cls):
        config = cls(
            habilitado=_booleano("REDIS_ENABLED", True),
            host=os.getenv("REDIS_HOST", "").strip(),
            porta=int(os.getenv("REDIS_PORT", "6379")),
            usuario=os.getenv("REDIS_USER", "").strip(),
            senha=os.getenv("REDIS_PASSWORD", ""),
            banco=int(os.getenv("REDIS_DB", "0")),
            ttl_segundos=int(os.getenv("REDIS_CACHE_TTL", "30")),
            timeout=float(os.getenv("REDIS_TIMEOUT", "0.5")),
        )
        if config.habilitado and not config.host:
            raise RuntimeError(
                "Configure REDIS_HOST quando REDIS_ENABLED=true."
            )
        if config.ttl_segundos < 1:
            raise RuntimeError("REDIS_CACHE_TTL deve ser maior que zero.")
        if config.timeout <= 0:
            raise RuntimeError("REDIS_TIMEOUT deve ser maior que zero.")
        return config
