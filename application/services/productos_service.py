from dataclasses import asdict

from application.services.dtos.productos_query_dto import ProductoQuery
from core.errors import NotFoundError
from core.pagination import construir_pagina
from domain.productos_domain import Producto
from presentation.schemas.producto_shemas import ProductoCreate, ProductoResponse


class ProductoService:
    def __init__(
        self,
        repo,
        platillos,
    ):
        self.repo = repo
        self.platillos = platillos

    def _a_response(self, p: Producto) -> ProductoResponse:
        return ProductoResponse(**asdict(p), costo_total=p.costo_total())

    def _validar_platillo(self, platillo_id: int) -> None:
        if self.platillos.get(platillo_id) is None:
            raise NotFoundError("No existe un platillo con el ID solicitado")

    def listar_por_platillo(self, platillo_id: int, q: ProductoQuery) -> dict:
        self._validar_platillo(platillo_id)
        pagina, total = self.repo.listar_por_platillo(
            platillo_id, q.unidad, q.ordenar_por, q.direccion, q.pagina, q.limite
        )
        return construir_pagina([self._a_response(p) for p in pagina], total, q.pagina, q.limite)

    def crear(self, platillo_id: int, datos: ProductoCreate) -> ProductoResponse:
        self._validar_platillo(platillo_id)
        producto = self.repo.add(Producto(id=0, platillo_id=platillo_id, **datos.model_dump()))
        return self._a_response(producto)

    def eliminar(self, producto_id: int) -> None:
        if not self.repo.delete(producto_id):
            raise NotFoundError("No existe un producto con el ID solicitado")
