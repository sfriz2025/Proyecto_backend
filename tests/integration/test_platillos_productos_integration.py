from datetime import datetime

import pytest

from application.services.platillos_services import PlatilloService
from core.errors import ConflictError
from domain.cuentas_domain import Cuenta
from domain.pedidos_domain import EstadoPedido, Modalidad, Pedido
from domain.platillos_domain import Platillo
from domain.productos_domain import Producto, Unidad
from infrastructure.models import PlatilloModel
from infrastructure.repositories.cuentas_repository import CuentaSQLRepository
from infrastructure.repositories.pedidos_repository import PedidoSQLRepository
from infrastructure.repositories.platillos_repository import PlatilloSQLRepository
from infrastructure.repositories.productos_repository import ProductoSQLRepository


def test_relacion_platillo_productos_crud_y_borrado_masivo(db_session):
    repo_platillos = PlatilloSQLRepository(db_session)
    repo_productos = ProductoSQLRepository(db_session)

    platillo = repo_platillos.add(
        Platillo(
            id=0,
            nombre="Lasaña Boloñesa",
            categoria="pastas",
            precio_restaurante=12000.0,
            tiempo_restaurante_min=20,
            costo_estimado_casa=15000.0,
            tiempo_casa_min=60,
        )
    )

    p1 = repo_productos.add(Producto(0, platillo.id, "Pasta", 500.0, Unidad.GRAMO, 3.0))
    p2 = repo_productos.add(Producto(0, platillo.id, "Salsa", 400.0, Unidad.MILILITRO, 2.5))

    productos = repo_productos.obtener_por_platillo(platillo.id)
    assert len(productos) == 2
    assert {p.nombre for p in productos} == {"Pasta", "Salsa"}

    actualizado = repo_productos.update(
        p1.id,
        Producto(p1.id, platillo.id, "Pasta Integral", 500.0, Unidad.GRAMO, 4.0),
    )
    assert actualizado is not None
    assert actualizado.nombre == "Pasta Integral"
    assert actualizado.costo_total() == 2000.0

    repo_productos.eliminar_por_platillo(platillo.id)
    assert repo_productos.obtener_por_platillo(platillo.id) == []
    assert repo_productos.get(p2.id) is None


def test_borrado_logico_platillo_oculta_en_consultas_y_conserva_fila(db_session):
    repo_platillos = PlatilloSQLRepository(db_session)

    platillo = repo_platillos.add(
        Platillo(
            id=0,
            nombre="Cazuela",
            categoria="sopas",
            precio_restaurante=9000.0,
            tiempo_restaurante_min=15,
            costo_estimado_casa=4500.0,
            tiempo_casa_min=60,
        )
    )

    assert repo_platillos.delete(platillo.id) is True
    assert repo_platillos.delete(platillo.id) is False
    assert repo_platillos.get(platillo.id) is None
    assert repo_platillos.buscar_por_nombre("Cazuela") is None
    assert repo_platillos.get_all() == []

    # Verifica directamente en la tabla que el registro sigue existiendo con activo=False
    fila = db_session.get(PlatilloModel, platillo.id)
    assert fila is not None
    assert fila.activo is False


def test_servicio_eliminar_platillo_bloquea_con_activos_y_limpia_productos(db_session):
    repo_cuentas = CuentaSQLRepository(db_session)
    repo_platillos = PlatilloSQLRepository(db_session)
    repo_productos = ProductoSQLRepository(db_session)
    repo_pedidos = PedidoSQLRepository(db_session)
    servicio = PlatilloService(
        repo=repo_platillos,
        pedidos=repo_pedidos,
        productos=repo_productos,
    )

    cuenta = repo_cuentas.add(Cuenta(0, "Diego Soto", "diego@test.cl", 100000.0, datetime.now()))
    platillo = repo_platillos.add(Platillo(0, "Empanada", "horno", 3500.0, 10, 1800.0, 45))
    repo_productos.add(Producto(0, platillo.id, "Harina", 1.0, Unidad.KILO, 1200.0))

    pedido = repo_pedidos.add(
        Pedido(
            id=0,
            cuenta_id=cuenta.id,
            platillo_id=platillo.id,
            modalidad=Modalidad.RESTAURANTE,
            cantidad=2,
            estado=EstadoPedido.PENDIENTE,
            fecha=datetime.now(),
            total=7000.0,
        )
    )

    # Con pedido activo debe lanzar ConflictError y no borrar nada
    with pytest.raises(ConflictError):
        servicio.eliminar(platillo.id)
    assert len(repo_productos.obtener_por_platillo(platillo.id)) == 1

    # Al entregar el pedido ya no está activo y sí permite eliminar el platillo
    pedido.estado = EstadoPedido.ENTREGADO
    repo_pedidos.update(pedido.id, pedido)

    servicio.eliminar(platillo.id)
    assert repo_platillos.get(platillo.id) is None
    assert repo_productos.obtener_por_platillo(platillo.id) == []
