from domain.pedidos_domain import EstadoPedido, Modalidad, Pedido
from infrastructure.models import PedidoModel


# Traduce entre el modelo SQL y el Pedido de dominio con sus estados y modalidades.
def pedido_a_dominio(modelo: PedidoModel) -> Pedido:
    return Pedido(
        id=modelo.id,
        cuenta_id=modelo.cuenta_id,
        platillo_id=modelo.platillo_id,
        modalidad=Modalidad(modelo.modalidad),
        cantidad=modelo.cantidad,
        estado=EstadoPedido(modelo.estado),
        fecha=modelo.fecha,
        total=modelo.total,
    )


def pedido_a_modelo(pedido: Pedido) -> PedidoModel:
    return PedidoModel(
        id=pedido.id if pedido.id > 0 else None,
        cuenta_id=pedido.cuenta_id,
        platillo_id=pedido.platillo_id,
        modalidad=pedido.modalidad.value,
        cantidad=pedido.cantidad,
        estado=pedido.estado.value,
        fecha=pedido.fecha,
        total=pedido.total,
    )


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Este archivo hace el cambio entre el modelo de SQLAlchemy y el objeto de dominio.
# => Al consultar, el repositorio lleva la fila al dominio. Pedido agrupa el estado y la modalidad
# que usa el servicio de /pedidos.
# => Al guardar, el mapper arma un modelo que SQLAlchemy puede persistir.
