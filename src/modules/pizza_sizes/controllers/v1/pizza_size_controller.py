from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from src.core.exceptions import ErrorResponse
from src.core.security_dependencies import require_admin
from src.modules.pizza_sizes.pizza_size_dependencies import get_pizza_size_service
from src.modules.pizza_sizes.pizza_size_schema import (
    CreatePizzaSizeRequest,
    PizzaSizeResponse,
    UpdatePizzaSizeRequest,
)
from src.modules.pizza_sizes.pizza_size_service import PizzaSizeService

router = APIRouter(
    prefix="/units/{unit_id}/pizza-sizes",
    tags=["PizzaSizes"],
)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Create pizza size for a unit",
    dependencies=[Depends(require_admin)],
    responses={
        401: {"model": ErrorResponse, "description": "Token ausente ou inválido"},
        403: {"model": ErrorResponse, "description": "Requer role ADMIN"},
        404: {"model": ErrorResponse, "description": "Unidade não encontrada"},
        409: {"model": ErrorResponse, "description": "Tamanho já existe nesta unidade"},
    },
)
async def create_pizza_size(
    unit_id: UUID,
    data: CreatePizzaSizeRequest,
    service: Annotated[PizzaSizeService, Depends(get_pizza_size_service)],
) -> PizzaSizeResponse:
    return await service.create(data, unit_id=unit_id)


@router.get(
    "",
    summary="List pizza sizes for a unit",
    dependencies=[Depends(require_admin)],
    responses={
        401: {"model": ErrorResponse, "description": "Token ausente ou inválido"},
        403: {"model": ErrorResponse, "description": "Requer role ADMIN"},
    },
)
async def get_pizza_sizes(
    unit_id: UUID,
    service: Annotated[PizzaSizeService, Depends(get_pizza_size_service)],
) -> list[PizzaSizeResponse]:
    return await service.get_all(unit_id=unit_id)


@router.get(
    "/{pizza_size_id}",
    summary="Get pizza size by ID",
    dependencies=[Depends(require_admin)],
    responses={
        401: {"model": ErrorResponse, "description": "Token ausente ou inválido"},
        403: {"model": ErrorResponse, "description": "Requer role ADMIN"},
        404: {"model": ErrorResponse, "description": "Tamanho não encontrado"},
    },
)
async def get_pizza_size(
    unit_id: UUID,
    pizza_size_id: UUID,
    service: Annotated[PizzaSizeService, Depends(get_pizza_size_service)],
) -> PizzaSizeResponse:
    return await service.get_by_id(
        pizza_size_id=pizza_size_id,
        unit_id=unit_id,
    )


@router.patch(
    "/{pizza_size_id}",
    summary="Update pizza size",
    dependencies=[Depends(require_admin)],
    responses={
        401: {"model": ErrorResponse, "description": "Token ausente ou inválido"},
        403: {"model": ErrorResponse, "description": "Requer role ADMIN"},
        404: {"model": ErrorResponse, "description": "Tamanho de pizza não encontrado"},
        409: {"model": ErrorResponse, "description": "Conflito ao atualizar tamanho"},
    },
)
async def update_pizza_size(
    pizza_size_id: UUID,
    unit_id: UUID,
    data: UpdatePizzaSizeRequest,
    service: Annotated[PizzaSizeService, Depends(get_pizza_size_service)],
) -> PizzaSizeResponse:
    return await service.update(pizza_size_id=pizza_size_id, unit_id=unit_id, data=data)


@router.delete(
    "/{pizza_size_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft delete pizza size",
    dependencies=[Depends(require_admin)],
    responses={
        401: {"model": ErrorResponse, "description": "Autenticação necessária"},
        403: {"model": ErrorResponse, "description": "Permissão de administrador necessária"},
        404: {"model": ErrorResponse, "description": "Tamanho de pizza não encontrado"},
    },
)
async def delete_pizza_size(
    pizza_size_id: UUID,
    unit_id: UUID,
    service: Annotated[PizzaSizeService, Depends(get_pizza_size_service)],
) -> None:
    await service.soft_delete(pizza_size_id=pizza_size_id, unit_id=unit_id)
