from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from infrastructure.database import Base

if TYPE_CHECKING:
    from infrastructure.models.cuentas_models import CuentaModel
    from infrastructure.models.platillos_models import PlatilloModel


# La tabla pedidos vincula una cuenta y un platillo para persistir lo que devuelve /pedidos.
class PedidoModel(Base):
    __tablename__ = "pedidos"

    id: Mapped[int] = mapped_column(primary_key=True)
    cuenta_id: Mapped[int] = mapped_column(
        ForeignKey("cuentas.id"), nullable=False
    )
    platillo_id: Mapped[int] = mapped_column(
        ForeignKey("platillos.id"), nullable=False
    )
    modalidad: Mapped[str] = mapped_column(String(20), nullable=False)
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    estado: Mapped[str] = mapped_column(String(20), nullable=False)
    fecha: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    total: Mapped[float] = mapped_column(Float, nullable=False)

    cuenta: Mapped["CuentaModel"] = relationship(back_populates="pedidos")
    platillo: Mapped["PlatilloModel"] = relationship(back_populates="pedidos")

# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Acá se define cómo queda guardado un pedido en la base de datos.
# => cuenta_id y platillo_id conectan el pedido con el perfil y el platillo que aparecen en las consultas de /pedidos.
