from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Modalidad(str, Enum):
    RESTAURANTE = "restaurante"
    CASA = "casa"


class EstadoPedido(str, Enum):
    PENDIENTE = "pendiente"
    CONFIRMADO = "confirmado"
    ENTREGADO = "entregado"
    CANCELADO = "cancelado"


# Regla de negocio: flujo permitido de estados.
TRANSICIONES = {
    EstadoPedido.PENDIENTE: {EstadoPedido.CONFIRMADO, EstadoPedido.CANCELADO},
    EstadoPedido.CONFIRMADO: {EstadoPedido.ENTREGADO, EstadoPedido.CANCELADO},
    EstadoPedido.ENTREGADO: set(),
    EstadoPedido.CANCELADO: set(),
}

ESTADOS_ACTIVOS = {EstadoPedido.PENDIENTE, EstadoPedido.CONFIRMADO}


@dataclass
class Pedido:
    """Pedido de una cuenta para un platillo."""

    id: int
    cuenta_id: int
    platillo_id: int
    modalidad: Modalidad
    cantidad: int
    estado: EstadoPedido
    fecha: datetime
    total: float

    def puede_pasar_a(self, nuevo: EstadoPedido) -> bool:
        # El servicio consulta esta regla al procesar PATCH /pedidos/{pedido_id}/estado.
        return nuevo in TRANSICIONES[self.estado]

    def esta_activo(self) -> bool:
        return self.estado in ESTADOS_ACTIVOS


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Acá se define por qué estados puede pasar un pedido, por ejemplo de pendiente a confirmado.
# => Cuando usamos PATCH /pedidos/{pedido_id}/estado, el servicio usa esta regla para decidir si
# acepta el cambio.
