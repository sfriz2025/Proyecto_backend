# Registro de Retroalimentación — Entrega II → Entrega III

- **Proyecto:** FoodCart API (`sfriz2025/Proyecto_backend`)
- **Asignatura:** ICINF1108 · Desarrollo Backend
- **Grupo:** Grupo 2
- **Resultado Entrega II:** 27/30 (Nota 6.4)

---

## 1. Matriz de observaciones recibidas

| ID / Observación recibida | Cambio y evidencia | Comprobación / Estado |
| :--- | :--- | :--- |
| **R-01 · REST, DTO y OpenAPI (2/3):** OpenAPI no incluye ejemplos de respuesta y tres endpoints `GET` de detalle quedaron sin `description` (`GET /cuentas/{cuenta_id}`, `GET /pedidos/{pedido_id}`, `GET /platillos/{platillo_id}`). | Se agrega el parámetro `description` a los tres endpoints de detalle en `presentation/routers/cuentas.py`, `presentation/routers/pedidos.py` y `presentation/routers/Platillos.py`, y se incorporan ejemplos de respuesta en los schemas (`presentation/schemas/*`) y respuestas OpenAPI. <br>**Commit / PR:** `[completar con hash/PR]` | Revisión visual en Swagger UI (`/docs`) y verificación de `/openapi.json` confirmando descripciones y ejemplos en todos los endpoints. <br>**Estado:** Pendiente *(cambiar a Resuelta al integrar)* |
| **R-02 · Arquitectura por capas (2/3):** Los servicios en `application/services/` importan `get_db` y repositorios concretos desde `infrastructure/`, y además filtran, ordenan y paginan sobre la lista completa en memoria en lugar de delegarlo a SQL. | Se centraliza el ensamblaje de dependencias (`get_db` y `*SQLRepository`) en `presentation/dependencies.py`, dejando `application/services/` libre de imports de `infrastructure/`. Se traslada el filtrado, ordenamiento y paginación a consultas SQL en `infrastructure/repositories/platillos_repository.py`, `pedidos_repository.py` y `productos_repository.py` (siguiendo el patrón de `cuentas_repository.py`). <br>**Commit / PR:** `[completar con hash/PR]` | Pruebas unitarias en `tests/unit/` (servicios aislados sin dependencias de BD), pruebas de integración en `tests/integration/` validando filtros/orden/paginación SQL y verificación de linter (`ruff check .`). <br>**Estado:** Pendiente *(cambiar a Resuelta al integrar)* |
| **R-03 · Pruebas iniciales (2/3):** Los 7 casos de prueba manuales declarados en `README.md` mantuvieron la columna «Obtenido» como «Pendiente de ejecutar». | Se ejecutan los 7 casos contra la API levantada con PostgreSQL (vía `test_manual/foodcart.http` / `collection.json`) y se actualiza la tabla del `README.md` con los códigos HTTP y resultados reales obtenidos, complementados con pruebas automatizadas de regresión en `tests/e2e/`. <br>**Commit / PR:** `[completar con hash/PR]` | Ejecución real documentada en `README.md` y validación automatizada en `pytest tests/e2e` dentro del pipeline CI. <br>**Estado:** Pendiente *(cambiar a Resuelta al integrar)* |

---

## 2. Continuidad de requisitos logrados en Entregas I y II

Conforme a la sección 5.1 y 5.2 de la pauta, se verifica que los aspectos ya aprobados en la Entrega II se mantienen intactos en la versión final (`v1.0`):

| Criterio Entrega II | Estado en Entrega II | Verificación de continuidad en Entrega III |
| :--- | :--- | :--- |
| **1. Ejecución y endpoints** | 3/3 (19 rutas en 4 recursos) | Se conservan las 19 rutas de negocio y se agregan los endpoints de autenticación sin romper contratos previos. |
| **2. Modelo del dominio** | 3/3 (4 entidades, relaciones 1:N, diagramas) | Se mantienen `Cuenta`, `Platillo`, `Producto` y `Pedido`, junto con diagramas actualizados en `README.md`. |
| **4. CRUD y persistencia** | 3/3 (SQLAlchemy + PostgreSQL) | Persistencia verificada con PostgreSQL en Docker (`compose.yml`) y pruebas de integración reales; volumen `pgdata` conserva datos al reiniciar la API. |
| **5. Validaciones y reglas** | 3/3 (6 tipos de validación y reglas de negocio) | Reglas de negocio (presupuesto mensual, transiciones de estado, ahorro/conveniencia, borrado lógico) cubiertas con `assert` en `tests/unit/` y `tests/e2e/`. |
| **6. Respuestas y errores HTTP** | 3/3 (formato uniforme `{ "error": ... }`) | Manejadores globales en `core/errors.py` mantenidos y extendidos con respuestas `401` y `403`. |
| **7. Filtro, orden y paginación** | 3/3 (metadatos y secuencia correctos) | Mantenidos los parámetros y estructura `Pagina`, ahora ejecutados a nivel de consulta SQL (ver `R-02`). |
| **9. Migraciones y seeders** | 3/3 (Alembic + `seeders/seed.py`) | Validación automática de `alembic upgrade head` en el pipeline CI y seeder idempotente operativo. |