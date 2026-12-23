from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.models import TaskStatus


class TaskCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    gpu_count: int = Field(ge=1)
    duration_seconds: int | None = Field(default=None, gt=0)

    @field_validator("name")
    @classmethod
    def strip_name(cls, name: str) -> str:
        name = name.strip()
        if not name:
            raise ValueError("name must not be blank")
        return name


class TaskRead(BaseModel):
    id: int
    name: str
    gpu_count: int
    duration_seconds: int | None
    status: TaskStatus
    node_id: int | None
    node_name: str | None
    gpu_indices: list[int] | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class TaskPage(BaseModel):
    items: list[TaskRead]
    total: int
    page: int
    page_size: int
