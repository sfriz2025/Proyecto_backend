from domain.platillos_domain import Platillo
from infrastructure.models import PlatilloModel


# Lleva al dominio los datos del platillo que se usan para calcular ahorro de dinero y tiempo.
def platillo_a_dominio(modelo: PlatilloModel) -> Platillo:
    return Platillo(
        id=modelo.id,
        nombre=modelo.nombre,
        categoria=modelo.categoria,
        precio_restaurante=modelo.precio_restaurante,
        tiempo_restaurante_min=modelo.tiempo_restaurante_min,
        costo_estimado_casa=modelo.costo_estimado_casa,
        tiempo_casa_min=modelo.tiempo_casa_min,
    )


def platillo_a_modelo(platillo: Platillo) -> PlatilloModel:
    return PlatilloModel(
        id=platillo.id if platillo.id > 0 else None,
        nombre=platillo.nombre,
        categoria=platillo.categoria,
        precio_restaurante=platillo.precio_restaurante,
        tiempo_restaurante_min=platillo.tiempo_restaurante_min,
        costo_estimado_casa=platillo.costo_estimado_casa,
        tiempo_casa_min=platillo.tiempo_casa_min,
    )


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Este archivo hace el cambio entre el modelo de SQLAlchemy y el objeto de dominio.
# => Al consultar, el repositorio lleva la fila al dominio. Platillo permite calcular el ahorro que
# muestra el catálogo.
# => Al guardar, el mapper arma un modelo que SQLAlchemy puede persistir.
