from domain.cuentas_domain import Cuenta
from infrastructure.models import CuentaModel


# Traduce entre la fila SQLAlchemy y la Cuenta que maneja el servicio de /cuentas.
def cuenta_a_dominio(modelo: CuentaModel) -> Cuenta:
    return Cuenta(
        id=modelo.id,
        nombre_titular=modelo.nombre_titular,
        correo=modelo.correo,
        presupuesto_mensual=modelo.presupuesto_mensual,
        fecha_creacion=modelo.fecha_creacion,
    )


def cuenta_a_modelo(cuenta: Cuenta) -> CuentaModel:
    return CuentaModel(
        id=cuenta.id if cuenta.id > 0 else None,
        nombre_titular=cuenta.nombre_titular,
        correo=cuenta.correo,
        presupuesto_mensual=cuenta.presupuesto_mensual,
        fecha_creacion=cuenta.fecha_creacion,
    )


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Este archivo hace el cambio entre el modelo de SQLAlchemy y el objeto de dominio.
# => Al consultar, el repositorio lleva la fila al dominio. Cuenta se usa en las rutas de perfiles y
# presupuesto.
# => Al guardar, el mapper arma un modelo que SQLAlchemy puede persistir.
