import logging
import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import RepairRequest, RequestHistory, Responsible
from app.schemas import (
    AssignResponsible,
    HistoryRead,
    RepairRequestCreate,
    RepairRequestRead,
    ResponsibleCreate,
    ResponsibleRead,
    StatusChange,
)


logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("repair_requests")


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Сервис управления заявками на ремонт запущен")
    yield
    logger.info("Сервис управления заявками на ремонт остановлен")


app = FastAPI(
    title="Система управления заявками на ремонт",
    description="Вариант 25. Регистрация неисправностей, назначение ответственных и контроль выполнения.",
    version="1.0.0",
    lifespan=lifespan,
)


ALLOWED_TRANSITIONS = {
    "Новая": {"В работе", "Отменена"},
    "В работе": {"Выполнена", "Отменена"},
    "Выполнена": set(),
    "Отменена": set(),
}


def add_history(
    db: Session,
    request_id: int,
    action: str,
    old_value: str | None = None,
    new_value: str | None = None,
    comment: str | None = None,
) -> None:
    db.add(
        RequestHistory(
            request_id=request_id,
            action=action,
            old_value=old_value,
            new_value=new_value,
            comment=comment,
        )
    )


@app.get("/", tags=["Общее"])
def root() -> dict[str, str]:
    return {"service": "Система управления заявками на ремонт", "docs": "/docs", "health": "/health"}


@app.get("/health", tags=["Мониторинг"])
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Проверка доступности базы данных завершилась ошибкой")
        raise HTTPException(status_code=503, detail="База данных недоступна")
    return {"status": "ok", "database": "available"}


@app.post(
    "/api/responsibles",
    response_model=ResponsibleRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Ответственные"],
)
def create_responsible(payload: ResponsibleCreate, db: Session = Depends(get_db)):
    person = Responsible(name=payload.name, role=payload.role)
    db.add(person)
    db.commit()
    db.refresh(person)
    logger.info("Добавлен ответственный id=%s name=%s", person.id, person.name)
    return person


@app.get("/api/responsibles", response_model=list[ResponsibleRead], tags=["Ответственные"])
def list_responsibles(db: Session = Depends(get_db)):
    return db.scalars(select(Responsible).order_by(Responsible.name)).all()


@app.post(
    "/api/requests",
    response_model=RepairRequestRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Заявки"],
)
def create_request(payload: RepairRequestCreate, db: Session = Depends(get_db)):
    request = RepairRequest(
        title=payload.title,
        description=payload.description,
        location=payload.location,
        priority=payload.priority,
        status="Новая",
    )
    db.add(request)
    db.flush()
    add_history(db, request.id, "Создание", new_value="Новая", comment="Заявка зарегистрирована")
    db.commit()
    db.refresh(request)
    logger.info("Создана заявка id=%s priority=%s", request.id, request.priority)
    return request


@app.get("/api/requests", response_model=list[RepairRequestRead], tags=["Заявки"])
def list_requests(
    request_status: str | None = Query(default=None, alias="status"),
    responsible_id: int | None = None,
    db: Session = Depends(get_db),
):
    query = select(RepairRequest).order_by(RepairRequest.created_at.desc())
    if request_status:
        query = query.where(RepairRequest.status == request_status)
    if responsible_id is not None:
        query = query.where(RepairRequest.responsible_id == responsible_id)
    return db.scalars(query).all()


@app.get("/api/requests/{request_id}", response_model=RepairRequestRead, tags=["Заявки"])
def get_request(request_id: int, db: Session = Depends(get_db)):
    request = db.get(RepairRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    return request


@app.patch("/api/requests/{request_id}/assign", response_model=RepairRequestRead, tags=["Заявки"])
def assign_responsible(
    request_id: int,
    payload: AssignResponsible,
    db: Session = Depends(get_db),
):
    request = db.get(RepairRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    if request.status in {"Выполнена", "Отменена"}:
        raise HTTPException(status_code=409, detail="Нельзя назначить ответственного для закрытой заявки")

    person = db.get(Responsible, payload.responsible_id)
    if person is None:
        raise HTTPException(status_code=404, detail="Ответственный не найден")

    old_value = str(request.responsible_id) if request.responsible_id is not None else None
    request.responsible_id = person.id
    add_history(
        db,
        request.id,
        "Назначение ответственного",
        old_value=old_value,
        new_value=f"{person.id}: {person.name}",
    )
    db.commit()
    db.refresh(request)
    logger.info("Для заявки id=%s назначен ответственный id=%s", request.id, person.id)
    return request


@app.patch("/api/requests/{request_id}/status", response_model=RepairRequestRead, tags=["Заявки"])
def change_status(
    request_id: int,
    payload: StatusChange,
    db: Session = Depends(get_db),
):
    request = db.get(RepairRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Заявка не найдена")

    if payload.status == request.status:
        raise HTTPException(status_code=409, detail="Заявка уже находится в указанном статусе")
    if payload.status not in ALLOWED_TRANSITIONS[request.status]:
        raise HTTPException(
            status_code=409,
            detail=f"Недопустимый переход статуса: {request.status} -> {payload.status}",
        )

    old_status = request.status
    request.status = payload.status
    add_history(
        db,
        request.id,
        "Изменение статуса",
        old_value=old_status,
        new_value=payload.status,
        comment=payload.comment,
    )
    db.commit()
    db.refresh(request)
    logger.info("Статус заявки id=%s изменен: %s -> %s", request.id, old_status, payload.status)
    return request


@app.get(
    "/api/requests/{request_id}/history",
    response_model=list[HistoryRead],
    tags=["История"],
)
def get_request_history(request_id: int, db: Session = Depends(get_db)):
    if db.get(RepairRequest, request_id) is None:
        raise HTTPException(status_code=404, detail="Заявка не найдена")
    query = select(RequestHistory).where(RequestHistory.request_id == request_id).order_by(RequestHistory.id)
    return db.scalars(query).all()
