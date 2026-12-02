from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError

from domain.cuentas_domain import Cuenta
from infrastructure.repositories.cuentas_repository import CuentaSQLRepository


def test_crear_buscar_y_actualizar_cuenta_en_bd(db_session):
    repo = CuentaSQLRepository(db_session)

    guardada = repo.add(
        Cuenta(
            id=0,
            nombre_titular="Camila Rojas",
            correo="camila@correo.cl",
            presupuesto_mensual=150000.0,
            fecha_creacion=datetime(2026, 11, 1, 10, 0, 0),
        )
    )

    assert guardada.id > 0

    encontrada = repo.buscar_por_correo("  CAMILA@CORREO.CL  ")
    assert encontrada is not None
    assert encontrada.id == guardada.id
    assert encontrada.nombre_titular == "Camila Rojas"

    actualizada = repo.update(
        guardada.id,
        Cuenta(
            id=guardada.id,
            nombre_titular="Camila Rojas Soto",
            correo="camila@correo.cl",
            presupuesto_mensual=180000.0,
            fecha_creacion=guardada.fecha_creacion,
        ),
    )

    assert actualizada is not None
    assert actualizada.nombre_titular == "Camila Rojas Soto"
    assert actualizada.presupuesto_mensual == 180000.0
    assert repo.get(guardada.id).presupuesto_mensual == 180000.0


def test_correo_duplicado_lanza_integrity_error_y_hace_rollback(db_session):
    repo = CuentaSQLRepository(db_session)
    fecha = datetime(2026, 11, 1, 12, 0, 0)

    repo.add(Cuenta(0, "Ana Pérez", "ana@test.cl", 100000.0, fecha))

    with pytest.raises(IntegrityError):
        repo.add(Cuenta(0, "Otra Ana", "ana@test.cl", 90000.0, fecha))

    # Verifica que el rollback del repositorio dejó la sesión usable
    cuentas = repo.get_all()
    assert len(cuentas) == 1
    assert cuentas[0].nombre_titular == "Ana Pérez"


def test_listar_cuentas_con_filtro_orden_y_paginacion_sql(db_session):
    repo = CuentaSQLRepository(db_session)
    fecha = datetime(2026, 11, 1, 12, 0, 0)

    repo.add(Cuenta(0, "Carlos Ruiz", "carlos@test.cl", 80000.0, fecha))
    repo.add(Cuenta(0, "Ana Morales", "ana.m@test.cl", 120000.0, fecha))
    repo.add(Cuenta(0, "Ana Belén", "ana.b@test.cl", 95000.0, fecha))

    pagina, total = repo.listar(
        nombre="ana",
        ordenar_por="nombre_titular",
        direccion="asc",
        pagina=1,
        limite=1,
    )

    assert total == 2
    assert len(pagina) == 1
    assert pagina[0].nombre_titular == "Ana Belén"

    pagina_2, total_2 = repo.listar(
        nombre="ana",
        ordenar_por="nombre_titular",
        direccion="asc",
        pagina=2,
        limite=1,
    )

    assert total_2 == 2
    assert len(pagina_2) == 1
    assert pagina_2[0].nombre_titular == "Ana Morales"
