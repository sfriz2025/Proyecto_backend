from typing import Literal, Optional

from fastapi import APIRouter, Depends, Path, Query, Response, status

from core.errors import ErrorResponse
from core.pagination import Pagina
from domain.productos_domain import Unidad
from presentation.schemas.producto_shemas import ProductoCreate, ProductoResponse
from application.services.dtos.productos_query_dto import ProductoQuery
from application.services.productos_service import ProductoService, get_producto_service
from presentation.dependencies import UsuarioActual, requiere_rol

router = APIRouter(tags=["Productos"])

R404 = {404: {"model": ErrorResponse, "description": "El recurso no existe"}}
R422 = {422: {"model": ErrorResponse, "description": "Datos inválidos"}}
RAUTH = {
    401: {"model": ErrorResponse, "description": "Autenticación requerida"},
    403: {"model": ErrorResponse, "description": "Se requiere rol admin"},
}


@router.get(
    "/platillos/{platillo_id}/productos",
    response_model=Pagina[ProductoResponse],
    summary="Listar productos (ingredientes) de un platillo",
    description="Filtra por unidad, ordena y pagina (en ese orden).",
    responses={**R404, **R422},
)
def listar_productos(
    platillo_id: int = Path(..., ge=1),
    unidad: Optional[Unidad] = Query(None),
    ordenar_por: Literal["id", "nombre", "cantidad", "precio_unitario"] = Query("id"),
    direccion: Literal["asc", "desc"] = Query("asc"),
    pagina: int = Query(1, ge=1),
    limite: int = Query(10, ge=1, le=100),
    service: ProductoService = Depends(get_producto_service),
):
    return service.listar_por_platillo(
        platillo_id, ProductoQuery(unidad, ordenar_por, direccion, pagina, limite)
    )


@router.post(
    "/platillos/{platillo_id}/productos",
    response_model=ProductoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar producto a un platillo",
    responses={**RAUTH, **R404, **R422},
)
def crear_producto(
    datos: ProductoCreate,
    platillo_id: int = Path(..., ge=1),
    service: ProductoService = Depends(get_producto_service),
    _: UsuarioActual = Depends(requiere_rol("admin")),
):
    return service.crear(platillo_id, datos)


@router.delete(
    "/productos/{producto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Eliminar producto",
    responses={**RAUTH, **R404},
)
def eliminar_producto(
    producto_id: int = Path(..., ge=1),
    service: ProductoService = Depends(get_producto_service),
    _: UsuarioActual = Depends(requiere_rol("admin")),
):
    service.eliminar(producto_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
