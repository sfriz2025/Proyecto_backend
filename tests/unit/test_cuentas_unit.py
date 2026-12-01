import pytest
from unittest.mock import MagicMock
from core.errors import ConflictError
from application.services.cuentas_services import CuentaService

def test_eliminar_cuenta_con_pedidos_activos_lanza_error():
    mock_repo_cuentas = MagicMock()
    mock_repo_pedidos = MagicMock()
    mock_repo_pedidos.tiene_activos_de_cuenta.return_value = True  
    
    servicio = CuentaService(repo=mock_repo_cuentas, pedidos=mock_repo_pedidos)

    with pytest.raises(ConflictError):
        servicio.eliminar(1)