from dataclasses import dataclass
from datetime import datetime


@dataclass
class Cuenta:
    # Perfil y presupuesto mensual que usan las consultas de cuentas y los pedidos.
    """Persona que registra sus pedidos y gastos. Una cuenta tiene muchos pedidos (1:N)."""

    id: int
    nombre_titular: str
    correo: str
    presupuesto_mensual: float
    fecha_creacion: datetime


# ----------------------------------------
# ANOTACIONES | para Cata
# ----------------------------------------
# Esta clase representa el perfil que usa el servicio de cuentas.
# => El presupuesto mensual queda disponible para las reglas que se aplican al crear un pedido.
