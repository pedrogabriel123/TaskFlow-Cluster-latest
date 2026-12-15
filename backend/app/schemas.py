from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

TaskOperation = Literal["word_count", "frequent_words", "uppercase", "text_stats"]
TaskStatus = Literal["pending", "processing", "completed", "failed"]


class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    input_text: str = Field(min_length=1, max_length=10000, description="Texto que será processado")
    operation: TaskOperation = Field(description="Operação que será executada")


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    input_text: str
    operation: TaskOperation
    status: TaskStatus
    result: str | None = None
    created_at: datetime
    updated_at: datetime
