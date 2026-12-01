from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from core.errors import registrar_manejadores
from presentation.routers import Platillos, Producto, auth, cuentas, pedidos
from infrastructure.security.config import CORS_ORIGINS

app = FastAPI(
    title="FoodCart API",
    description=(
        "API para registrar pedidos y gastos de comida y comparar si conviene comer en un "
        "restaurante o cocinar en casa. Persistencia relacional con SQLAlchemy."
    ),
    version="1.0.0",
    docs_url=None,
)


# Acá servimos la vista de Swagger que habilita los botones según el rol.
# => /openapi.json sigue describiendo el contrato completo de la API.
@app.get("/docs", include_in_schema=False)
def swagger_por_rol():
    return FileResponse(
        Path(__file__).resolve().parent.parent / "presentation" / "swagger.html",
        media_type="text/html",
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

registrar_manejadores(app)

app.include_router(Platillos.router)
app.include_router(Producto.router)
app.include_router(cuentas.router)
app.include_router(pedidos.router)
app.include_router(auth.router)
