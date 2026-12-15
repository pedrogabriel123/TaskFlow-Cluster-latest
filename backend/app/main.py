from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.cache import cache_redis
from app.database import init_db, verificar_conexao
from app.routes import router as tasks_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="TaskFlow Cluster",
    description="Sistema distribuído de processamento assíncrono com PostgreSQL, RabbitMQ e Redis.",
    version="2.0.0",
    lifespan=lifespan,
)
app.include_router(tasks_router)


@app.get("/")
def pagina_inicial():
    return {
        "aplicacao": "TaskFlow Cluster",
        "mensagem": "Servidor funcionando!",
        "status": "online",
        "infraestrutura": ["PostgreSQL", "RabbitMQ", "Redis", "Docker Swarm"],
    }


@app.get("/health")
def verificar_saude():
    try:
        verificar_conexao()
    except Exception as erro:
        raise HTTPException(
            status_code=503,
            detail={"status": "unhealthy", "database": "unavailable"},
        ) from erro
    if not cache_redis.config.habilitado:
        redis_status = "disabled"
        status_geral = "healthy"
    else:
        redis_ok = cache_redis.verificar_conexao()
        redis_status = "connected" if redis_ok else "unavailable_using_fallback"
        status_geral = "healthy" if redis_ok else "degraded"
    return {
        "status": status_geral,
        "database": "connected",
        "redis": redis_status,
    }
