from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app import database
from app.cache import cache_redis, chave_tarefa
from app.schemas import TaskCreate, TaskResponse

router = APIRouter(prefix="/tasks", tags=["Tarefas"])


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def criar_tarefa(task_data: TaskCreate):
    tarefa = database.create_task(task_data.input_text, task_data.operation)
    cache_redis.invalidar("taskflow:tasks:list")
    return tarefa


@router.get("", response_model=list[TaskResponse])
def listar_tarefas():
    chave = "taskflow:tasks:list"
    dados = cache_redis.obter(chave)
    if dados is not None:
        return dados
    tarefas = database.list_tasks()
    serializadas = [TaskResponse.model_validate(tarefa).model_dump(mode="json") for tarefa in tarefas]
    cache_redis.armazenar(chave, serializadas)
    return serializadas


@router.get("/{task_id}", response_model=TaskResponse)
def consultar_tarefa(task_id: UUID):
    chave = chave_tarefa(str(task_id))
    dados = cache_redis.obter(chave)
    if dados is not None:
        return dados
    tarefa = database.get_task(task_id)
    if tarefa is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tarefa não encontrada.")
    serializada = TaskResponse.model_validate(tarefa).model_dump(mode="json")
    cache_redis.armazenar(chave, serializada)
    return serializada
