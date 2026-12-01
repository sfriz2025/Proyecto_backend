from unittest.mock import MagicMock
import pytest
from core.errors import NotFoundError
from domain.productos_domain import Producto, Unidad
from application.services.productos_service import ProductoService
from presentation.schemas.producto_shemas import ProductoCreate

# Prueba 1: Lógica pura de dominio
def test_costo_total_producto():
    producto = Producto(
        id=1, platillo_id=1, nombre="Queso",
        cantidad=2, unidad=Unidad.GRAMO, precio_unitario=500.0
    )
    assert producto.costo_total() == 1000.0

# Prueba 2: Lógica de aplicación (Servicio) manejando errores
def test_crear_producto_falla_si_platillo_no_existe():
    # 1. Preparación de los Mocks
    mock_repo_prod = MagicMock()
    mock_repo_plat = MagicMock()
    mock_repo_plat.get.return_value = None  

    servicio = ProductoService(repo=mock_repo_prod, platillos=mock_repo_plat)
    datos = ProductoCreate(nombre="Sal", cantidad=10, unidad=Unidad.GRAMO, precio_unitario=100.0)

    with pytest.raises(NotFoundError):
        servicio.crear(platillo_id=999, datos=datos)