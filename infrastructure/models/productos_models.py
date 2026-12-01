from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from infrastructure.database import Base

if TYPE_CHECKING:
    from infrastructure.models.platillos_models import PlatilloModel


# El platillo_id vincula cada ingrediente con el catálogo de /platillos/{platillo_id}/productos.
class ProductoModel(Base):
    __tablename__ = "productos"

    id: Mapped[int] = mapped_column(primary_key=True)
    platillo_id: Mapped[int] = mapped_column(
        ForeignKey("platillos.id"), nullable=False
    )
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    cantidad: Mapped[float] = mapped_column(Float, nullable=False)
    unidad: Mapped[str] = mapped_column(String(10), nullable=False)
    precio_unitario: Mapped[float] = mapped_column(Float, nullable=False)

    platillo: Mapped["PlatilloModel"] = relationship(back_populates="productos")

#----------------------------------------
#       ANOTACIONES | PARA CATA
#----------------------------------------
#Cata aqui esta otra anotacion para que entiendas lo que hice aca.

#Bueno cata, lo que hace esta parte del codigo es definir la clase `ProductoModel`,
# que representa la tabla "productos" en la base de datos.
#aqui lo que esta nedro de la clase son las columnas de la tabla "productos" y sus restricciones.
#por ejemplo, la columna `id` es la clave primaria,
#  `platillo_id` es una clave foranea que hace referencia a la tabla "platillos",
#y las columnas `nombre`, `cantidad`,
#  `unidad` y `precio_unitario` son columnas de datos con sus respectivos tipos
# y restricciones de nulabilidad.

# Cómo se conecta con la API
# En la API se puede seguir esta relación con GET /platillos/{platillo_id}/productos.
# => El repositorio consulta por platillo_id y el servicio arma la respuesta con el costo de cada ingrediente.
