from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from infrastructure.database import Base

if TYPE_CHECKING:
    from infrastructure.models.pedidos_models import PedidoModel


# La tabla cuentas guarda el perfil y presupuesto que se consultan en /cuentas.
class CuentaModel(Base):
    __tablename__ = "cuentas"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre_titular: Mapped[str] = mapped_column(String(100), nullable=False)
    correo: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    presupuesto_mensual: Mapped[float] = mapped_column(Float, nullable=False)
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    pedidos: Mapped[list["PedidoModel"]] = relationship(back_populates="cuenta")


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Acá se define la tabla que guarda el nombre, el correo y el presupuesto de cada cuenta.
# => El correo es único y la relación pedidos permite asociar los pedidos que pertenecen a la
# cuenta.
