import logging

from app.database import Base, engine
from app import models  # noqa: F401 - registers ORM models in Base.metadata

logging.basicConfig(level=logging.INFO)
Base.metadata.create_all(bind=engine)
logging.info("Структура базы данных создана или уже существует")
