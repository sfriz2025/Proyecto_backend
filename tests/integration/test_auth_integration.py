from infrastructure.models.usuarios_models import UsuarioModel
from presentation.routers import auth as auth_router


def test_registro_login_me_refresh_y_logout(client, db_session):
    """Cubre registro, hash Argon2id, login, /me, rotación de refresh, reutilización y logout."""
    datos_registro = {
        "nombre_titular": "Sofía Vargas",
        "correo": "SOFIA@FOODCART.CL",
        "presupuesto_mensual": 120000.0,
        "contrasena": "ClaveSeguraDePrueba2026!",
    }

    # 1. Registro exitoso -> 201
    resp_reg = client.post("/auth/registro", json=datos_registro)
    assert resp_reg.status_code == 201
    body_reg = resp_reg.json()
    assert body_reg["correo"] == "sofia@foodcart.cl"

    # 2. Correo duplicado -> 409
    resp_dup = client.post("/auth/registro", json=datos_registro)
    assert resp_dup.status_code == 409

    # 3. Verificar que la contraseña se guardó como hash Argon2id (nunca en texto plano)
    usuario = db_session.get(UsuarioModel, body_reg["usuario_id"])
    assert usuario is not None
    assert usuario.rol == "cliente"
    assert usuario.password_hash.startswith("$argon2id$")
    assert usuario.password_hash != datos_registro["contrasena"]

    # 4. Login -> entrega access JWT + cookie HttpOnly foodcart_refresh
    resp_login = client.post(
        "/auth/login",
        json={"correo": "sofia@foodcart.cl", "contrasena": datos_registro["contrasena"]},
    )
    assert resp_login.status_code == 200
    body_login = resp_login.json()
    access_token = body_login["access_token"]
    assert body_login["token_type"] == "bearer"
    assert body_login["usuario"]["rol"] == "cliente"

    set_cookie = resp_login.headers.get("set-cookie", "").lower()
    assert "foodcart_refresh=" in set_cookie
    assert "httponly" in set_cookie
    assert "samesite=strict" in set_cookie
    refresh_1 = resp_login.cookies.get("foodcart_refresh")
    assert refresh_1

    # 5. Consultar /auth/me con el Bearer token
    resp_me = client.get("/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert resp_me.status_code == 200
    assert resp_me.json()["correo"] == "sofia@foodcart.cl"

    # 6. Refresh sin cookie -> 401
    client.cookies.clear()
    assert client.post("/auth/refresh").status_code == 401

    # 7. Rotación de refresh -> entrega un nuevo refresh distinto
    client.cookies.set("foodcart_refresh", refresh_1, path="/auth")
    resp_ref = client.post("/auth/refresh")
    assert resp_ref.status_code == 200
    refresh_2 = resp_ref.cookies.get("foodcart_refresh")
    assert refresh_2 and refresh_2 != refresh_1

    # 8. Reutilizar el refresh anterior -> 401 y revoca toda la familia (refresh_2 también cae)
    client.cookies.clear()
    client.cookies.set("foodcart_refresh", refresh_1, path="/auth")
    assert client.post("/auth/refresh").status_code == 401

    client.cookies.clear()
    client.cookies.set("foodcart_refresh", refresh_2, path="/auth")
    assert client.post("/auth/refresh").status_code == 401

    # 9. Nuevo login y logout -> revoca el refresh y borra la cookie
    resp_login_2 = client.post(
        "/auth/login",
        json={"correo": "sofia@foodcart.cl", "contrasena": datos_registro["contrasena"]},
    )
    assert resp_login_2.status_code == 200
    refresh_3 = resp_login_2.cookies.get("foodcart_refresh")

    client.cookies.clear()
    client.cookies.set("foodcart_refresh", refresh_3, path="/auth")
    resp_logout = client.post("/auth/logout")
    assert resp_logout.status_code == 200

    client.cookies.clear()
    client.cookies.set("foodcart_refresh", refresh_3, path="/auth")
    assert client.post("/auth/refresh").status_code == 401


def test_login_bloquea_cuenta_tras_cinco_intentos_fallidos(client):
    """Cubre correo inexistente, 5 fallos seguidos y bloqueo temporal."""
    clave_valida = "ClaveOriginalSegura2026!"
    resp_reg = client.post(
        "/auth/registro",
        json={
            "nombre_titular": "Mateo Paredes",
            "correo": "mateo@foodcart.cl",
            "presupuesto_mensual": 95000.0,
            "contrasena": clave_valida,
        },
    )
    assert resp_reg.status_code == 201

    # Correo inexistente -> 401 genérico
    resp_inexistente = client.post(
        "/auth/login",
        json={"correo": "nadie@foodcart.cl", "contrasena": "cualquier-clave-123"},
    )
    assert resp_inexistente.status_code == 401

    # 5 intentos fallidos consecutivos
    for _ in range(5):
        resp_fail = client.post(
            "/auth/login",
            json={"correo": "mateo@foodcart.cl", "contrasena": "clave-incorrecta"},
        )
        assert resp_fail.status_code == 401

    # Incluso con la contraseña correcta queda bloqueado -> 401
    resp_bloqueado = client.post(
        "/auth/login",
        json={"correo": "mateo@foodcart.cl", "contrasena": clave_valida},
    )
    assert resp_bloqueado.status_code == 401


def test_recuperacion_contrasena_consumo_unico_e_invalidacion_sesiones(client, monkeypatch):
    """Cubre /auth/recuperar, límite, consumo único e invalidación de tokens previos."""
    enviados: list[tuple[str, str]] = []
    monkeypatch.setattr(
        auth_router,
        "enviar_enlace_recuperacion",
        lambda correo, token: enviados.append((correo, token)),
    )

    clave_vieja = "ClaveInicialSegura2026!"
    clave_nueva = "ClaveNuevaMuySegura2026!"

    # 1. Registrar e iniciar sesión
    assert (
        client.post(
            "/auth/registro",
            json={
                "nombre_titular": "Lucía Méndez",
                "correo": "lucia@foodcart.cl",
                "presupuesto_mensual": 80000.0,
                "contrasena": clave_vieja,
            },
        ).status_code
        == 201
    )

    resp_login = client.post(
        "/auth/login",
        json={"correo": "lucia@foodcart.cl", "contrasena": clave_vieja},
    )
    assert resp_login.status_code == 200
    access_viejo = resp_login.json()["access_token"]
    refresh_viejo = resp_login.cookies.get("foodcart_refresh")

    # 2. Correo inexistente responde 202 genérico sin enviar correo
    resp_no_existe = client.post("/auth/recuperar", json={"correo": "noexiste@foodcart.cl"})
    assert resp_no_existe.status_code == 202
    assert len(enviados) == 0

    # 3. Solicitar recuperación para cuenta real -> 202 y captura token
    resp_rec = client.post("/auth/recuperar", json={"correo": "lucia@foodcart.cl"})
    assert resp_rec.status_code == 202
    assert len(enviados) == 1
    correo_destino, token_recuperacion = enviados[0]
    assert correo_destino == "lucia@foodcart.cl"

    # 4. Solicitud inmediata repetida -> 202 pero limitada (no envía segundo correo)
    resp_rec_2 = client.post("/auth/recuperar", json={"correo": "lucia@foodcart.cl"})
    assert resp_rec_2.status_code == 202
    assert len(enviados) == 1

    # 5. Restablecer con token inválido o con access JWT -> 401
    assert (
        client.post(
            "/auth/restablecer",
            json={
                "token": "token-invalido-manipulado-12345",
                "nueva_contrasena": clave_nueva,
            },
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/auth/restablecer",
            json={"token": access_viejo, "nueva_contrasena": clave_nueva},
        ).status_code
        == 401
    )

    # 6. Restablecer con token válido -> 200
    resp_ok = client.post(
        "/auth/restablecer",
        json={"token": token_recuperacion, "nueva_contrasena": clave_nueva},
    )
    assert resp_ok.status_code == 200

    # 7. Reutilizar el mismo token de recuperación -> 401 (consumo único)
    resp_reuso = client.post(
        "/auth/restablecer",
        json={"token": token_recuperacion, "nueva_contrasena": "OtraClaveNueva2026!"},
    )
    assert resp_reuso.status_code == 401

    # 8. Tanto el access anterior como el refresh anterior quedan invalidados -> 401
    assert (
        client.get("/auth/me", headers={"Authorization": f"Bearer {access_viejo}"}).status_code
        == 401
    )
    client.cookies.clear()
    client.cookies.set("foodcart_refresh", refresh_viejo, path="/auth")
    assert client.post("/auth/refresh").status_code == 401

    # 9. Clave vieja rechazada y clave nueva aceptada
    assert (
        client.post(
            "/auth/login",
            json={"correo": "lucia@foodcart.cl", "contrasena": clave_vieja},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/auth/login",
            json={"correo": "lucia@foodcart.cl", "contrasena": clave_nueva},
        ).status_code
        == 200
    )
