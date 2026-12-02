from datetime import datetime

import pytest

from infrastructure.models.cuentas_models import CuentaModel
from infrastructure.models.usuarios_models import UsuarioModel
from infrastructure.security.jwt_service import crear_access_token, crear_token_recuperacion


@pytest.fixture
def tokens(db_session):
    for usuario_id, rol in enumerate(("cliente", "admin"), start=1):
        db_session.add(
            CuentaModel(
                id=usuario_id,
                nombre_titular="Persona de prueba",
                correo=f"{rol}@ejemplo.cl",
                presupuesto_mensual=10000,
                fecha_creacion=datetime.now(),
            )
        )
        db_session.add(
            UsuarioModel(
                id=usuario_id,
                cuenta_id=usuario_id,
                rol=rol,
                password_hash="sin uso en esta prueba",
            )
        )
    db_session.commit()
    return (crear_access_token(1), crear_access_token(2))


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [
        ("POST", "/platillos"),
        ("PATCH", "/platillos/{platillo_id}"),
        ("DELETE", "/platillos/{platillo_id}"),
        ("POST", "/platillos/{platillo_id}/productos"),
        ("DELETE", "/productos/{producto_id}"),
        ("GET", "/cuentas"),
        ("POST", "/cuentas"),
        ("PATCH", "/cuentas/{cuenta_id}"),
        ("DELETE", "/cuentas/{cuenta_id}"),
        ("POST", "/pedidos"),
        ("PATCH", "/pedidos/{pedido_id}/estado"),
        ("DELETE", "/pedidos/{pedido_id}"),
    ],
)
def test_crud_administrativo(client, tokens, metodo, ruta):
    # La API debe bloquear la operación sin token (401) y con rol cliente (403).
    cliente, _ = tokens
    url = ruta.format(platillo_id=1, producto_id=1, cuenta_id=1, pedido_id=1)
    assert client.request(metodo, url).status_code == 401
    assert (
        client.request(metodo, url, headers={"Authorization": f"Bearer {cliente}"}).status_code
        == 403
    )

    openapi = client.get("/openapi.json").json()
    esquema = openapi["components"]["securitySchemes"]["HTTPBearer"]
    assert esquema["type"] == "http"
    assert esquema["scheme"] == "bearer"
    assert esquema["bearerFormat"] == "JWT"
    assert openapi["paths"][ruta][metodo.lower()]["security"] == [{"HTTPBearer": []}]


def test_acceso_admin_y_acceso_a_cuenta_propia(client, tokens):
    cliente, admin = tokens
    assert client.get("/cuentas", headers={"Authorization": f"Bearer {admin}"}).status_code == 200
    headers = {"Authorization": f"Bearer {cliente}"}
    assert client.get("/cuentas/1", headers=headers).status_code == 200
    assert client.get("/cuentas/2", headers=headers).status_code == 403

    recuperacion, _, _ = crear_token_recuperacion(1, 10)
    assert (
        client.get("/cuentas", headers={"Authorization": f"Bearer {recuperacion}"}).status_code
        == 401
    )


def test_registro_rechaza_rol_y_asigna_cliente(client, db_session):
    datos = {
        "nombre_titular": "Persona de prueba",
        "correo": "nueva@ejemplo.cl",
        "presupuesto_mensual": 10000,
        "contrasena": "Clave de prueba local 45",
    }
    assert client.post("/auth/registro", json={**datos, "rol": "admin"}).status_code == 422
    respuesta = client.post("/auth/registro", json=datos)
    assert respuesta.status_code == 201
    assert db_session.get(UsuarioModel, respuesta.json()["usuario_id"]).rol == "cliente"
