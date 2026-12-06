from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


Priority = Literal["Низкий", "Средний", "Высокий"]
Status = Literal["Новая", "В работе", "Выполнена", "Отменена"]


class ResponsibleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    role: str = Field(min_length=2, max_length=120)


class ResponsibleRead(ResponsibleCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class RepairRequestCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5)
    location: str = Field(min_length=2, max_length=200)
    priority: Priority = "Средний"


class RepairRequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    location: str
    priority: str
    status: str
    responsible_id: int | None
    created_at: datetime
    updated_at: datetime


class AssignResponsible(BaseModel):
    responsible_id: int


class StatusChange(BaseModel):
    status: Status
    comment: str | None = Field(default=None, max_length=1000)


class HistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    request_id: int
    action: str
    old_value: str | None
    new_value: str | None
    comment: str | None
    created_at: datetime
