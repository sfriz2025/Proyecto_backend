from typing import Literal, Optional

from fastapi import APIRouter, Depends, Path, Query, status

from core.errors import ErrorResponse, ForbiddenError
from core.pagination import Pagina
from domain.pedidos_domain import EstadoPedido
from presentation.schemas.pedidos_shemas import PedidoCreate, PedidoEstadoUpdate, PedidoResponse
from application.services.dtos.pedidos_query_dto import PedidoQuery
from application.services.pedidos_services import PedidoService, get_pedido_service
from presentation.dependencies import UsuarioActual, get_usuario_actual

router = APIRouter(prefix="/pedidos", tags=["Pedidos"])

R400 = {400: {"model": ErrorResponse, "description": "Viola una regla de negocio"}}
R404 = {404: {"model": ErrorResponse, "description": "El recurso no existe"}}
R422 = {422: {"model": ErrorResponse, "description": "Datos inválidos"}}
R401 = {401: {"model": ErrorResponse, "description": "Autenticación requerida"}}
R403 = {403: {"model": ErrorResponse, "description": "Solo puedes operar sobre tus pedidos"}}


@router.get(
    "",
    response_model=Pagina[PedidoResponse],
    summary="Listar pedidos",
    description="Filtra por estado y/o cuenta, ordena y pagina (en ese orden).",
    responses={**R401, **R403, **R422},
)
def listar_pedidos(
    estado: Optional[EstadoPedido] = Query(None),
    cuenta_id: Optional[int] = Query(None, ge=1),
    ordenar_por: Literal["id", "fecha", "total", "cantidad"] = Query("id"),
    direccion: Literal["asc", "desc"] = Query("asc"),
    pagina: int = Query(1, ge=1),
    limite: int = Query(10, ge=1, le=100),
    service: PedidoService = Depends(get_pedido_service),
    usuario: UsuarioActual = Depends(get_usuario_actual),
):
    if usuario.rol != "admin":
        cuenta_id = usuario.cuenta_id
    return service.listar(PedidoQuery(estado, cuenta_id, ordenar_por, direccion, pagina, limite))


@router.post(
    "",
    response_model=PedidoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear pedido",
    description=(
        "Crea un pedido en estado 'pendiente'. El total lo calcula el servidor según la "
        "modalidad. Falla si la cuenta o el platillo no existen (404) o si el pedido supera "
        "el presupuesto mensual de la cuenta (400)."
    ),
    responses={**R400, **R401, **R403, **R404, **R422},
)
def crear_pedido(
    datos: PedidoCreate,
    service: PedidoService = Depends(get_pedido_service),
    usuario: UsuarioActual = Depends(get_usuario_actual),
):
    if usuario.rol != "admin" and datos.cuenta_id != usuario.cuenta_id:
        raise ForbiddenError("Solo puedes crear pedidos para tu propia cuenta")
    return service.crear(datos)


@router.get(
    "/{pedido_id}",
    response_model=PedidoResponse,
    summary="Obtener pedido por ID",
    responses={**R401, **R403, **R404, **R422},
)
def obtener_pedido(
    pedido_id: int = Path(..., ge=1),
    service: PedidoService = Depends(get_pedido_service),
    usuario: UsuarioActual = Depends(get_usuario_actual),
):
    pedido = service.obtener(pedido_id)
    if usuario.rol != "admin" and pedido.cuenta_id != usuario.cuenta_id:
        raise ForbiddenError("Solo puedes consultar tus propios pedidos")
    return pedido


@router.patch(
    "/{pedido_id}/estado",
    response_model=PedidoResponse,
    summary="Cambiar estado del pedido",
    description="Flujo permitido: pendiente → confirmado → entregado. Se puede cancelar desde pendiente o confirmado.",
    responses={**R400, **R401, **R403, **R404, **R422},
)
def cambiar_estado_pedido(
    datos: PedidoEstadoUpdate,
    pedido_id: int = Path(..., ge=1),
    service: PedidoService = Depends(get_pedido_service),
    usuario: UsuarioActual = Depends(get_usuario_actual),
):
    pedido = service.obtener(pedido_id)
    if usuario.rol != "admin" and pedido.cuenta_id != usuario.cuenta_id:
        raise ForbiddenError("Solo puedes cambiar el estado de tus pedidos")
    return service.cambiar_estado(pedido_id, datos.estado)


@router.delete(
    "/{pedido_id}",
    response_model=PedidoResponse,
    summary="Cancelar pedido",
    description="Cancela el pedido (queda registrado como 'cancelado'). Solo si está pendiente o confirmado.",
    responses={**R400, **R401, **R403, **R404, **R422},
)
def cancelar_pedido(
    pedido_id: int = Path(..., ge=1),
    service: PedidoService = Depends(get_pedido_service),
    usuario: UsuarioActual = Depends(get_usuario_actual),
):
    pedido = service.obtener(pedido_id)
    if usuario.rol != "admin" and pedido.cuenta_id != usuario.cuenta_id:
        raise ForbiddenError("Solo puedes cancelar tus propios pedidos")
    return service.cancelar(pedido_id)
