from datetime import datetime

import pytest

from infrastructure.models.cuentas_models import CuentaModel
from infrastructure.models.usuarios_models import UsuarioModel
from infrastructure.security.jwt_service import crear_access_token


@pytest.fixture
def autenticar_admin(client, db_session):
    """Autentica el cliente de pruebas con un token JWT de rol admin."""
    cuenta = CuentaModel(
        nombre_titular="Admin Sistema",
        correo="admin.e2e@foodcart.cl",
        presupuesto_mensual=500000.0,
        fecha_creacion=datetime.now(),
    )
    db_session.add(cuenta)
    db_session.flush()

    usuario = UsuarioModel(
        cuenta_id=cuenta.id,
        rol="admin",
        password_hash="sin uso en esta prueba",
    )
    db_session.add(usuario)
    db_session.commit()
    db_session.refresh(usuario)

    token = crear_access_token(usuario.id)
    client.headers["Authorization"] = f"Bearer {token}"


def test_e2e_flujo_completo_cuenta_platillo_y_pedido(client, autenticar_admin):
    """Escenario 1: ciclo completo de negocio, presupuesto mensual y transiciones de estado."""
    # 1. Crear cuenta (el correo debe normalizarse a minúsculas)
    resp_cuenta = client.post(
        "/cuentas",
        json={
            "nombre_titular": "Camila Rojas",
            "correo": "CAMILA@CORREO.CL",
            "presupuesto_mensual": 30000.0,
        },
    )
    assert resp_cuenta.status_code == 201
    cuenta = resp_cuenta.json()
    cuenta_id = cuenta["id"]
    assert cuenta["correo"] == "camila@correo.cl"

    # 2. Consultar la cuenta recién creada
    resp_get_cuenta = client.get(f"/cuentas/{cuenta_id}")
    assert resp_get_cuenta.status_code == 200
    assert resp_get_cuenta.json()["nombre_titular"] == "Camila Rojas"

    # 3. Crear platillo y verificar campos calculados por el dominio
    resp_platillo = client.post(
        "/platillos",
        json={
            "nombre": "Lasaña Casera",
            "categoria": "pastas",
            "precio_restaurante": 12000.0,
            "tiempo_restaurante_min": 15,
            "costo_estimado_casa": 15000.0,
            "tiempo_casa_min": 50,
        },
    )
    assert resp_platillo.status_code == 201
    platillo = resp_platillo.json()
    platillo_id = platillo["id"]
    assert platillo["ahorro_dinero"] == 3000.0
    assert platillo["ahorro_tiempo_min"] == 35
    assert platillo["es_conveniente"] is True

    # 4. Crear pedido (2 x 12000 = 24000 <= 30000)
    resp_pedido = client.post(
        "/pedidos",
        json={
            "cuenta_id": cuenta_id,
            "platillo_id": platillo_id,
            "modalidad": "restaurante",
            "cantidad": 2,
        },
    )
    assert resp_pedido.status_code == 201
    pedido = resp_pedido.json()
    pedido_id = pedido["id"]
    assert pedido["total"] == 24000.0
    assert pedido["estado"] == "pendiente"

    # 5. Verificar resumen mensual reflejando el gasto real
    resp_resumen = client.get(f"/cuentas/{cuenta_id}/resumen")
    assert resp_resumen.status_code == 200
    assert resp_resumen.json() == {
        "cuenta_id": cuenta_id,
        "presupuesto_mensual": 30000.0,
        "gasto_mes": 24000.0,
        "disponible": 6000.0,
    }

    # 6. Intentar otro pedido que supera el presupuesto (24000 + 12000 > 30000) -> 400
    resp_exceso = client.post(
        "/pedidos",
        json={
            "cuenta_id": cuenta_id,
            "platillo_id": platillo_id,
            "modalidad": "restaurante",
            "cantidad": 1,
        },
    )
    assert resp_exceso.status_code == 400
    assert resp_exceso.json()["error"]["code"] == "BUSINESS_RULE_VIOLATION"

    # 7. Intentar bajar presupuesto por debajo del gasto actual -> 400
    resp_bajar = client.patch(
        f"/cuentas/{cuenta_id}",
        json={"presupuesto_mensual": 20000.0},
    )
    assert resp_bajar.status_code == 400
    assert resp_bajar.json()["error"]["code"] == "BUSINESS_RULE_VIOLATION"

    # 8. Aumentar presupuesto -> 200
    resp_subir = client.patch(
        f"/cuentas/{cuenta_id}",
        json={"presupuesto_mensual": 40000.0},
    )
    assert resp_subir.status_code == 200
    assert resp_subir.json()["presupuesto_mensual"] == 40000.0

    # 9. Avanzar flujo de estados: pendiente -> confirmado -> entregado
    resp_conf = client.patch(
        f"/pedidos/{pedido_id}/estado",
        json={"estado": "confirmado"},
    )
    assert resp_conf.status_code == 200
    assert resp_conf.json()["estado"] == "confirmado"

    resp_ent = client.patch(
        f"/pedidos/{pedido_id}/estado",
        json={"estado": "entregado"},
    )
    assert resp_ent.status_code == 200
    assert resp_ent.json()["estado"] == "entregado"

    # 10. Transición inválida desde entregado a cancelado -> 400
    resp_invalido = client.patch(
        f"/pedidos/{pedido_id}/estado",
        json={"estado": "cancelado"},
    )
    assert resp_invalido.status_code == 400
    assert resp_invalido.json()["error"]["code"] == "BUSINESS_RULE_VIOLATION"

    # 11. Consultar pedido individual y listado filtrado
    resp_get_pedido = client.get(f"/pedidos/{pedido_id}")
    assert resp_get_pedido.status_code == 200
    assert resp_get_pedido.json()["estado"] == "entregado"

    resp_listar = client.get(f"/pedidos?cuenta_id={cuenta_id}&estado=entregado")
    assert resp_listar.status_code == 200
    assert resp_listar.json()["total"] == 1
    assert resp_listar.json()["items"][0]["id"] == pedido_id


def test_e2e_platillos_productos_filtros_y_borrado(client, autenticar_admin):
    """Escenario 2: CRUD de platillos y productos (1:N), filtros y borrado lógico."""
    # 1. Crear dos platillos de distintas categorías
    resp_p1 = client.post(
        "/platillos",
        json={
            "nombre": "Tallarines",
            "categoria": "pastas",
            "precio_restaurante": 8000.0,
            "tiempo_restaurante_min": 20,
            "costo_estimado_casa": 10000.0,
            "tiempo_casa_min": 35,
        },
    )
    assert resp_p1.status_code == 201
    platillo_id = resp_p1.json()["id"]

    resp_p2 = client.post(
        "/platillos",
        json={
            "nombre": "Ensalada César",
            "categoria": "saludable",
            "precio_restaurante": 7500.0,
            "tiempo_restaurante_min": 10,
            "costo_estimado_casa": 5000.0,
            "tiempo_casa_min": 20,
        },
    )
    assert resp_p2.status_code == 201

    # 2. Rechazar nombre de platillo duplicado -> 409
    resp_dup = client.post(
        "/platillos",
        json={
            "nombre": "Tallarines",
            "categoria": "pastas",
            "precio_restaurante": 9000.0,
            "tiempo_restaurante_min": 20,
            "costo_estimado_casa": 10000.0,
            "tiempo_casa_min": 35,
        },
    )
    assert resp_dup.status_code == 409
    assert resp_dup.json()["error"]["code"] == "CONFLICT"

    # 3. Filtrar platillos por categoría y verificar paginación
    resp_list = client.get(
        "/platillos?categoria=pastas&ordenar_por=nombre&direccion=asc&pagina=1&limite=5"
    )
    assert resp_list.status_code == 200
    assert resp_list.json()["total"] == 1
    assert resp_list.json()["items"][0]["nombre"] == "Tallarines"

    # 4. Actualizar parcialmente el platillo y verificar recálculo
    resp_patch = client.patch(
        f"/platillos/{platillo_id}",
        json={"precio_restaurante": 7000.0},
    )
    assert resp_patch.status_code == 200
    assert resp_patch.json()["ahorro_dinero"] == 3000.0

    # 5. Agregar dos productos al platillo
    resp_prod1 = client.post(
        f"/platillos/{platillo_id}/productos",
        json={"nombre": "Fideos", "cantidad": 500.0, "unidad": "g", "precio_unitario": 3.0},
    )
    assert resp_prod1.status_code == 201
    prod1_id = resp_prod1.json()["id"]
    assert resp_prod1.json()["costo_total"] == 1500.0

    resp_prod2 = client.post(
        f"/platillos/{platillo_id}/productos",
        json={"nombre": "Salsa", "cantidad": 400.0, "unidad": "ml", "precio_unitario": 2.5},
    )
    assert resp_prod2.status_code == 201
    assert resp_prod2.json()["costo_total"] == 1000.0

    # 6. Filtrar productos por unidad
    resp_prods_g = client.get(f"/platillos/{platillo_id}/productos?unidad=g")
    assert resp_prods_g.status_code == 200
    assert resp_prods_g.json()["total"] == 1
    assert resp_prods_g.json()["items"][0]["nombre"] == "Fideos"

    # 7. Eliminar un producto puntual -> 204
    resp_del_prod = client.delete(f"/productos/{prod1_id}")
    assert resp_del_prod.status_code == 204

    resp_prods_restantes = client.get(f"/platillos/{platillo_id}/productos")
    assert resp_prods_restantes.status_code == 200
    assert resp_prods_restantes.json()["total"] == 1

    # 8. Borrado lógico del platillo -> 204 y deja de estar visible
    resp_del_plat = client.delete(f"/platillos/{platillo_id}")
    assert resp_del_plat.status_code == 204

    assert client.get(f"/platillos/{platillo_id}").status_code == 404
    assert client.get(f"/platillos/{platillo_id}/productos").status_code == 404


def test_e2e_cancelar_pedido_libera_presupuesto_y_permite_borrar_cuenta(client, autenticar_admin):
    """Escenario 3: protección ante borrado con pedidos activos y cancelación vía DELETE."""
    # 1. Preparar cuenta y platillo
    cuenta_id = client.post(
        "/cuentas",
        json={
            "nombre_titular": "Diego Soto",
            "correo": "diego@correo.cl",
            "presupuesto_mensual": 15000.0,
        },
    ).json()["id"]

    platillo_id = client.post(
        "/platillos",
        json={
            "nombre": "Cazuela",
            "categoria": "sopas",
            "precio_restaurante": 9000.0,
            "tiempo_restaurante_min": 15,
            "costo_estimado_casa": 6000.0,
            "tiempo_casa_min": 60,
        },
    ).json()["id"]

    # 2. Crear pedido en modalidad casa (2 x 6000 = 12000)
    resp_pedido = client.post(
        "/pedidos",
        json={
            "cuenta_id": cuenta_id,
            "platillo_id": platillo_id,
            "modalidad": "casa",
            "cantidad": 2,
        },
    )
    assert resp_pedido.status_code == 201
    pedido_id = resp_pedido.json()["id"]
    assert resp_pedido.json()["total"] == 12000.0

    # 3. Ni la cuenta ni el platillo pueden eliminarse mientras el pedido siga activo -> 409
    assert client.delete(f"/cuentas/{cuenta_id}").status_code == 409
    assert client.delete(f"/platillos/{platillo_id}").status_code == 409

    # 4. Cancelar el pedido mediante DELETE /pedidos/{id} -> 200 con estado 'cancelado'
    resp_cancel = client.delete(f"/pedidos/{pedido_id}")
    assert resp_cancel.status_code == 200
    assert resp_cancel.json()["estado"] == "cancelado"

    # 5. Al cancelarse, el gasto del mes vuelve a 0 y libera el presupuesto
    resp_resumen = client.get(f"/cuentas/{cuenta_id}/resumen")
    assert resp_resumen.status_code == 200
    assert resp_resumen.json()["gasto_mes"] == 0.0
    assert resp_resumen.json()["disponible"] == 15000.0

    # 6. Ahora sí se permite eliminar la cuenta -> 204
    resp_del_cuenta = client.delete(f"/cuentas/{cuenta_id}")
    assert resp_del_cuenta.status_code == 204
    assert client.get(f"/cuentas/{cuenta_id}").status_code == 404


def test_e2e_contrato_errores_y_paginacion_cuentas(client, autenticar_admin):
    """Escenario 4: paginación de cuentas y contrato uniforme de errores (404, 409, 422)."""
    # 1. Crear dos cuentas y probar filtro + orden + paginación
    client.post(
        "/cuentas",
        json={
            "nombre_titular": "Ana Morales",
            "correo": "ana@test.cl",
            "presupuesto_mensual": 90000.0,
        },
    )
    client.post(
        "/cuentas",
        json={
            "nombre_titular": "Bruno Díaz",
            "correo": "bruno@test.cl",
            "presupuesto_mensual": 120000.0,
        },
    )

    resp_list = client.get(
        "/cuentas?nombre=ana&ordenar_por=nombre_titular&direccion=asc&pagina=1&limite=10"
    )
    assert resp_list.status_code == 200
    body = resp_list.json()
    assert body["total"] == 1
    assert body["total_paginas"] == 1
    assert body["items"][0]["correo"] == "ana@test.cl"

    # 2. Correo duplicado -> 409 CONFLICT
    resp_409 = client.post(
        "/cuentas",
        json={
            "nombre_titular": "Ana Duplicada",
            "correo": "ANA@TEST.CL",
            "presupuesto_mensual": 50000.0,
        },
    )
    assert resp_409.status_code == 409
    assert resp_409.json()["error"]["code"] == "CONFLICT"

    # 3. Validación de esquema fallida -> 422 VALIDATION_ERROR
    resp_422 = client.post(
        "/pedidos",
        json={"cuenta_id": 0, "platillo_id": 1, "modalidad": "presencial", "cantidad": 0},
    )
    assert resp_422.status_code == 422
    error_422 = resp_422.json()["error"]
    assert error_422["code"] == "VALIDATION_ERROR"
    assert len(error_422["details"]) >= 1

    # 4. Recursos inexistentes -> 404 RESOURCE_NOT_FOUND
    for ruta in ("/cuentas/99999", "/platillos/99999", "/pedidos/99999"):
        resp_404 = client.get(ruta)
        assert resp_404.status_code == 404
        assert resp_404.json()["error"]["code"] == "RESOURCE_NOT_FOUND"

    resp_del_404 = client.delete("/productos/99999")
    assert resp_del_404.status_code == 404
    assert resp_del_404.json()["error"]["code"] == "RESOURCE_NOT_FOUND"
