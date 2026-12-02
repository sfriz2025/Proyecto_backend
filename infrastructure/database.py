import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# DATABASE_URL conecta tanto la API como Alembic a la base configurada para el entorno.
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("Falta DATABASE_URL en el archivo .env")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


# FastAPI obtiene una sesión por solicitud mediante Depends y la cierra al terminar.
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Acá se prepara la conexión de SQLAlchemy con DATABASE_URL y se define Base para los modelos.
# => FastAPI pide una sesión por medio de Depends(get_db).
# => Los repositorios usan esa sesión para consultar o guardar datos y get_db la cierra al terminar.
