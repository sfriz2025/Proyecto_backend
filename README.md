# FoodCart API

API para registrar cuentas, comparar el costo de restaurante y casa, gestionar productos de platillos y seguir pedidos. La persistencia usa SQLAlchemy y SQLite por defecto; se puede cambiar a PostgreSQL mediante `DATABASE_URL`.

## Equipo y distribución de trabajo

| Integrante | Área | Responsabilidad |
|---|---|---|
| Scarleth Friz (Líder) | Coordinación y seguimiento, dominio y datos | Servidor y Base de Datos con Docker, requirements, .env .example, toda la carpeta infrastructure/ (modelos ORM, mappers, repositoriosSQL), Alembic y seeders. También gestiona ramas y Pull Requests, junto con revisar la lista de verificación antes de entregar. |
| Catalina Ojeda | API y lógica de negocio, calidad y pruebas, documentación e integración. | Reorganizar las carpetas por capas, adaptar servicios y routers a la sesión de Base de Datos, documentar los 6 casos de prueba, README, diagramas y diapositivas. |

## Requisitos e instalación

- Python 3.10 o superior
- `pip`
- Docker 29.9.2
- posgrest:16-alpine
- Uvicorn 0.53.0

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

La configuración inicial usa `sqlite:///./foodcart.db`. Para PostgreSQL, edita `.env` con una URL como `postgresql+psycopg://usuario:clave@localhost:5432/foodcart` y asegúrate de que la base exista.

## Instrucciones de ejecución:

Primero se deben configurar variables de entorno por lo que hay que copiar los .env .example a .env y configurar credenciales

Y para **ejecutarlo hay 2 opciones:**

    1- Mediante Docker (la opción recomendada):
        - Ejecutar docker compose up --build -d para levantar PostreSQL en el puerto 5433, la API en el 8000 y Adminer en el 8080
        - Comando para levantar la API y la Base de Datos: docker compose up -d
        - Comando para apagar la API y la Base de Datos: docker compose down

    2- Ejecución Local:
        - 2.1: Crear y activar el entorno virtual
        - 2.2: Ejecutar las migraciones para crear las tablas con el comando: alembic upgrade head
        - 2.3: Probar la base de datos con registros iniciales con el comando: python -m seeders.seed
        - 2.4: Iniciar el servidor con el comando: uvicorn app.main:app --reload


## Base de datos, migraciones y datos de ejemplo

```powershell
alembic upgrade head
python -m seeders.seed
uvicorn app.main:app --reload
```

El seeder inserta dos registros de cada entidad y no vuelve a insertar si ya hay cuentas. Para revisar el esquema: `alembic current`; para retroceder: `alembic downgrade base`. La base SQLite se guarda en `foodcart.db` y está excluida de Git.

## Capas

| Capa | Ubicación | Responsabilidad |
|---|---|---|
| Presentación | `/routers`, `/schemas` | HTTP, validación de entrada y contratos OpenAPI |
| Aplicación | `/services`, `/services/dtos` | Casos de uso y sus reglas de negocio y coordinación |
| Dominio | `domain` | Entidades, enums y reglas de negocio propias de cada entidad |
| Infraestructura | `infrastructure`, `infrastructure/repositories` | Sesiones SQLAlchemy, ORM, mapeo y acceso a datos |

## Recorrido de una solicitud

```mermaid
sequenceDiagram
    participant C as Cliente
    participant R as Router
    participant S as Servicio
    participant D as Depends: sesión
    participant Repo as Repositorio SQL
    participant DB as SQLite/PostgreSQL
    C->>R: Solicitud HTTP
    R->>D: Solicita servicio
    D->>DB: Abre sesión por solicitud
    D->>S: Construye servicio y repositorios
    S->>Repo: Ejecuta caso de uso
    Repo->>DB: Consulta o transacción SQL
    DB-->>Repo: Filas / resultado
    Repo-->>S: Entidad de dominio
    S-->>R: DTO de respuesta
    R-->>C: JSON y código HTTP
```

## Modelo de datos

```mermaid
erDiagram
    CUENTAS ||--o{ PEDIDOS : realiza
    PLATILLOS ||--o{ PEDIDOS : solicitado
    PLATILLOS ||--o{ PRODUCTOS : contiene
    CUENTAS { int id PK string correo UK }
    PLATILLOS { int id PK string nombre UK }
    PRODUCTOS { int id PK int platillo_id FK }
    PEDIDOS { int id PK int cuenta_id FK int platillo_id FK }
```

## Clases principales

```mermaid
classDiagram
    class Cuenta
    class Platillo
    class Producto
    class Pedido
    Cuenta "1" --> "0..*" Pedido
    Platillo "1" --> "0..*" Producto
    Platillo "1" --> "0..*" Pedido
    class CuentaRepository
    class PlatilloRepository
    class ProductoRepository
    class PedidoRepository
    class CuentaService
    class PlatilloService
    class ProductoService
    class PedidoService
    CuentaService --> CuentaRepository
    PlatilloService --> PlatilloRepository
    ProductoService --> ProductoRepository
    PedidoService --> PedidoRepository
```

## API y documentación

Con la aplicación activa, Swagger UI está en `/docs`, ReDoc en `/redoc` y el esquema OpenAPI en `/openapi.json`. Los routers documentan parámetros, modelos, códigos de error y ejemplos de datos en los schemas.

### Autenticación y permisos

La autenticación está disponible en `/auth/registro`, `/auth/login`, `/auth/me`, `/auth/refresh`, `/auth/logout`, `/auth/recuperar` y `/auth/restablecer`. El access JWT se envía como `Authorization: Bearer <token>`; el refresh es opaco, se guarda como hash en PostgreSQL y se entrega en una cookie `HttpOnly`, `SameSite=Strict`. Cada renovación rota el token; reutilizar uno anterior revoca su familia. Al cerrar sesión se revoca el refresh y el access ya emitido vence como máximo en 15 minutos.

Las cuentas nuevas reciben el rol `cliente`; nunca pueden elegir su rol desde el registro. Para promover una cuenta existente a administradora, tras aplicar las migraciones y registrarla, ejecuta `python -m seeders.promover_admin correo@ejemplo.cl`. El rol `admin` puede modificar cuentas, platillos y productos. Un cliente solo puede consultar/modificar su propia cuenta y sus pedidos.

La recuperación responde con el mismo mensaje aunque el correo no exista. En desarrollo, Mailpit recibe los correos en `http://localhost:8025`; el enlace lleva un JWT de propósito exclusivo, vence a los 20 minutos y se consume una sola vez. El restablecimiento invalida refresh activos y access JWT anteriores. El servicio limita a una solicitud de recuperación por correo cada minuto.

Configura `JWT_SECRET` en `.env` con un secreto aleatorio de al menos 32 caracteres; no uses el valor de ejemplo en un despliegue. En desarrollo `REFRESH_COOKIE_SECURE=false` permite probar sobre HTTP local; en HTTPS debe ser `true`. `CORS_ORIGINS` debe enumerar explícitamente los orígenes que usarán cookies.

La API en Compose aplica `alembic upgrade head` al iniciar. Para levantar el entorno: `docker compose up --build -d`; los datos de PostgreSQL persisten en el volumen `pgdata` y Mailpit solo expone sus puertos en localhost.

## Pruebas manuales

Abre `tests_manual/foodcart.http` en REST Client de VS Code y ejecuta las solicitudes en orden; la colección Postman está en `tests_manual/collection.json`. Registra el resultado real tras ejecutar cada caso; la columna “Obtenido” queda pendiente de ejecución y no se completa con resultados supuestos.

| Caso | Solicitud | Esperado | Obtenido |
|---|---|---|---|
| Crear platillo | `POST /platillos` con datos válidos | 201 y platillo con ID | Pendiente de ejecutar |
| Listar filtrando | `GET /platillos?categoria=pastas&pagina=1&limite=1` | 200, resultado filtrado y total correcto | Pendiente de ejecutar |
| Correo duplicado | Crear cuenta con correo ya registrado | 409 con formato uniforme de error | Pendiente de ejecutar |
| Regla de negocio | Crear pedido que excede el presupuesto | 400 con detalle de la regla | Pendiente de ejecutar |
| Recurso inexistente | `GET /cuentas/999999` | 404 con formato uniforme de error | Pendiente de ejecutar |
| Validación de entrada | Crear platillo con precio cero | 422 con formato uniforme de error | Pendiente de ejecutar |
| Persistencia tras reinicio | Crear cuenta, detener y levantar Uvicorn, volver a consultar su ID | 200 y mismos datos después del reinicio | Pendiente de ejecutar |

## Errores HTTP

Las respuestas de error mantienen `{ "error": { "code", "message", "details" } }`.

| Código | Uso |
|---|---|
| 200 | Consulta o actualización correcta |
| 201 | Recurso creado correctamente |
| 204 | Eliminación exitosa |
| 400 | Regla de negocio incumplida |
| 404 | Recurso inexistente |
| 409 | Conflicto con el estado o dato duplicado |
| 422 | Entidad improcesable |
