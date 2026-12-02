from sqlalchemy import func, select
from sqlalchemy.orm import Session

from domain.platillos_domain import Platillo
from infrastructure.mappers.platillo_mapper import (
    platillo_a_dominio,
    platillo_a_modelo,
)
from infrastructure.models import PlatilloModel


# Carga platillos activos y aplica el borrado lógico que afecta su visibilidad en /platillos.
class PlatilloSQLRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, platillo_id: int) -> Platillo | None:
        consulta = select(PlatilloModel).where(
            PlatilloModel.id == platillo_id,
            PlatilloModel.activo.is_(True),
        )
        modelo = self.db.scalar(consulta)
        return platillo_a_dominio(modelo) if modelo is not None else None

    def get_all(self) -> list[Platillo]:
        consulta = select(PlatilloModel).where(PlatilloModel.activo.is_(True))
        modelos = self.db.scalars(consulta).all()
        return [platillo_a_dominio(modelo) for modelo in modelos]

    def add(self, platillo: Platillo) -> Platillo:
        modelo = platillo_a_modelo(platillo)
        self.db.add(modelo)

        try:
            self.db.commit()
            self.db.refresh(modelo)
        except Exception:
            self.db.rollback()
            raise

        return platillo_a_dominio(modelo)

    def update(self, platillo_id: int, platillo: Platillo) -> Platillo | None:
        consulta = select(PlatilloModel).where(
            PlatilloModel.id == platillo_id,
            PlatilloModel.activo.is_(True),
        )
        modelo = self.db.scalar(consulta)

        if modelo is None:
            return None

        modelo.nombre = platillo.nombre
        modelo.categoria = platillo.categoria
        modelo.precio_restaurante = platillo.precio_restaurante
        modelo.tiempo_restaurante_min = platillo.tiempo_restaurante_min
        modelo.costo_estimado_casa = platillo.costo_estimado_casa
        modelo.tiempo_casa_min = platillo.tiempo_casa_min

        try:
            self.db.commit()
            self.db.refresh(modelo)
        except Exception:
            self.db.rollback()
            raise

        return platillo_a_dominio(modelo)

    def buscar_por_nombre(self, nombre: str) -> Platillo | None:
        nombre_normalizado = nombre.strip().lower()
        consulta = select(PlatilloModel).where(
            func.lower(PlatilloModel.nombre) == nombre_normalizado,
            PlatilloModel.activo.is_(True),
        )
        modelo = self.db.scalar(consulta)
        return platillo_a_dominio(modelo) if modelo is not None else None

    def delete(self, platillo_id: int) -> bool:
        consulta = select(PlatilloModel).where(
            PlatilloModel.id == platillo_id,
            PlatilloModel.activo.is_(True),
        )
        modelo = self.db.scalar(consulta)

        if modelo is None:
            return False

        modelo.activo = False

        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return True

    def listar(
        self,
        categoria: str | None,
        ordenar_por: str,
        direccion: str,
        pagina: int,
        limite: int,
    ) -> tuple[list[Platillo], int]:
        stmt = select(PlatilloModel).where(PlatilloModel.activo.is_(True))
        count_stmt = (
            select(func.count()).select_from(PlatilloModel).where(PlatilloModel.activo.is_(True))
        )
        if categoria:
            filtro = func.lower(PlatilloModel.categoria) == categoria.strip().lower()
            stmt = stmt.where(filtro)
            count_stmt = count_stmt.where(filtro)

        total = self.db.scalar(count_stmt) or 0
        columna = getattr(PlatilloModel, ordenar_por)
        if ordenar_por == "nombre":
            columna = func.lower(columna)
        stmt = stmt.order_by(columna.desc() if direccion == "desc" else columna.asc())
        stmt = stmt.offset((pagina - 1) * limite).limit(limite)
        modelos = self.db.scalars(stmt).all()
        return [platillo_a_dominio(modelo) for modelo in modelos], total


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Cuando se pide el catálogo, el repositorio trae los platillos activos de la base de datos.
# => El servicio que atiende GET /platillos aplica filtros, orden y paginación después de
# recibirlos.
