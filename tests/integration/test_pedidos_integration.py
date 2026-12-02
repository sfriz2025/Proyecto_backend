from datetime import datetime

import pytest

from application.services.cuentas_services import CuentaService
from application.services.pedidos_services import PedidoService
from core.errors import BusinessRuleError, ConflictError
from domain.cuentas_domain import Cuenta
from domain.pedidos_domain import EstadoPedido, Modalidad, Pedido
from domain.platillos_domain import Platillo
from infrastructure.repositories.cuentas_repository import CuentaSQLRepository
from infrastructure.repositories.pedidos_repository import PedidoSQLRepository
from infrastructure.repositories.platillos_repository import PlatilloSQLRepository
from presentation.schemas.pedidos_shemas import PedidoCreate


def _crear_cuenta_y_platillo(db_session, presupuesto: float = 50000.0):
    repo_cuentas = CuentaSQLRepository(db_session)
    repo_platillos = PlatilloSQLRepository(db_session)
    cuenta = repo_cuentas.add(Cuenta(0, "Laura Vega", "laura@test.cl", presupuesto, datetime.now()))
    platillo = repo_platillos.add(Platillo(0, "Ramen", "sopas", 12000.0, 20, 6000.0, 45))
    return cuenta, platillo


def test_gasto_del_mes_suma_validos_y_excluye_cancelados_y_otros_meses(db_session):
    cuenta, platillo = _crear_cuenta_y_platillo(db_session, presupuesto=100000.0)
    repo_pedidos = PedidoSQLRepository(db_session)

    # Mismo mes: pendiente (suma) + entregado (suma) + cancelado (NO suma)
    repo_pedidos.add(
        Pedido(
            0,
            cuenta.id,
            platillo.id,
            Modalidad.RESTAURANTE,
            1,
            EstadoPedido.PENDIENTE,
            datetime(2026, 11, 5),
            12000.0,
        )
    )
    repo_pedidos.add(
        Pedido(
            0,
            cuenta.id,
            platillo.id,
            Modalidad.CASA,
            2,
            EstadoPedido.ENTREGADO,
            datetime(2026, 11, 12),
            12000.0,
        )
    )
    repo_pedidos.add(
        Pedido(
            0,
            cuenta.id,
            platillo.id,
            Modalidad.RESTAURANTE,
            1,
            EstadoPedido.CANCELADO,
            datetime(2026, 11, 15),
            12000.0,
        )
    )
    # Mes distinto (NO suma para noviembre)
    repo_pedidos.add(
        Pedido(
            0,
            cuenta.id,
            platillo.id,
            Modalidad.RESTAURANTE,
            1,
            EstadoPedido.ENTREGADO,
            datetime(2026, 10, 20),
            12000.0,
        )
    )

    assert repo_pedidos.gasto_del_mes(cuenta.id, 2026, 11) == 24000.0
    assert repo_pedidos.gasto_del_mes(cuenta.id, 2026, 10) == 12000.0
    assert repo_pedidos.gasto_del_mes(cuenta.id, 2026, 9) == 0.0


def test_tiene_activos_de_cuenta_y_platillo_segun_estado(db_session):
    cuenta, platillo = _crear_cuenta_y_platillo(db_session)
    repo_pedidos = PedidoSQLRepository(db_session)

    pedido = repo_pedidos.add(
        Pedido(
            0,
            cuenta.id,
            platillo.id,
            Modalidad.RESTAURANTE,
            1,
            EstadoPedido.PENDIENTE,
            datetime.now(),
            12000.0,
        )
    )
    assert repo_pedidos.tiene_activos_de_cuenta(cuenta.id) is True
    assert repo_pedidos.tiene_activos_de_platillo(platillo.id) is True

    pedido.estado = EstadoPedido.CONFIRMADO
    repo_pedidos.update(pedido.id, pedido)
    assert repo_pedidos.tiene_activos_de_cuenta(cuenta.id) is True
    assert repo_pedidos.tiene_activos_de_platillo(platillo.id) is True

    pedido.estado = EstadoPedido.CANCELADO
    repo_pedidos.update(pedido.id, pedido)
    assert repo_pedidos.tiene_activos_de_cuenta(cuenta.id) is False
    assert repo_pedidos.tiene_activos_de_platillo(platillo.id) is False


def test_pedido_service_integracion_controla_presupuesto_mensual_en_bd(db_session):
    cuenta, platillo = _crear_cuenta_y_platillo(db_session, presupuesto=20000.0)
    repo_pedidos = PedidoSQLRepository(db_session)
    servicio = PedidoService(
        repo=repo_pedidos,
        cuentas=CuentaSQLRepository(db_session),
        platillos=PlatilloSQLRepository(db_session),
    )

    # Primer pedido: 12000 <= 20000 (debe persistir)
    primero = servicio.crear(
        PedidoCreate(
            cuenta_id=cuenta.id,
            platillo_id=platillo.id,
            modalidad=Modalidad.RESTAURANTE,
            cantidad=1,
        )
    )
    assert primero.total == 12000.0
    assert primero.estado == EstadoPedido.PENDIENTE

    # Segundo pedido: 12000 + 12000 = 24000 > 20000 (debe rechazarse)
    with pytest.raises(BusinessRuleError):
        servicio.crear(
            PedidoCreate(
                cuenta_id=cuenta.id,
                platillo_id=platillo.id,
                modalidad=Modalidad.RESTAURANTE,
                cantidad=1,
            )
        )

    assert len(repo_pedidos.get_all()) == 1


def test_cuenta_service_eliminar_bloquea_con_activos_y_borra_con_cancelados(db_session):
    cuenta, platillo = _crear_cuenta_y_platillo(db_session, presupuesto=50000.0)
    repo_cuentas = CuentaSQLRepository(db_session)
    repo_pedidos = PedidoSQLRepository(db_session)
    servicio_cuentas = CuentaService(repo=repo_cuentas, pedidos=repo_pedidos)

    pedido = repo_pedidos.add(
        Pedido(
            0,
            cuenta.id,
            platillo.id,
            Modalidad.CASA,
            2,
            EstadoPedido.PENDIENTE,
            datetime.now(),
            12000.0,
        )
    )

    with pytest.raises(ConflictError):
        servicio_cuentas.eliminar(cuenta.id)

    pedido.estado = EstadoPedido.CANCELADO
    repo_pedidos.update(pedido.id, pedido)

    servicio_cuentas.eliminar(cuenta.id)
    assert repo_cuentas.get(cuenta.id) is None
    assert repo_pedidos.get_all() == []
