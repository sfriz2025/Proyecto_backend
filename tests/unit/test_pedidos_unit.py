import pytest
from unittest.mock import MagicMock
from core.errors import BusinessRuleError
from application.services.pedidos_services import PedidoService
from presentation.schemas.pedidos_shemas import PedidoCreate
from domain.pedidos_domain import Modalidad

from core.errors import NotFoundError

def test_obtener_pedido_inexistente_lanza_error():
    mock_repo = MagicMock()
    mock_repo.get.return_value = None  
    
    servicio = PedidoService(repo=mock_repo, cuentas=MagicMock(), platillos=MagicMock())

    with pytest.raises(NotFoundError):
      servicio.obtener(999)

def test_crear_pedido_supera_presupuesto_lanza_error():
    # 1. Preparar
    mock_repo = MagicMock()
    mock_repo.gasto_del_mes.return_value = 9000.0  
    
    mock_cuentas = MagicMock()
    mock_cuentas.get.return_value.presupuesto_mensual = 10000.0  
    
    mock_platillos = MagicMock()
    mock_platillos.get.return_value.precio_restaurante = 2000.0  
    
    servicio = PedidoService(repo=mock_repo, cuentas=mock_cuentas, platillos=mock_platillos)
    datos = PedidoCreate(cuenta_id=1, platillo_id=1, modalidad=Modalidad.RESTAURANTE, cantidad=1)

    with pytest.raises(BusinessRuleError):
        servicio.crear(datos)

