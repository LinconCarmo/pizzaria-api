from typing import Annotated

from fastapi import Depends
from prisma import Prisma

from src.infra.database import get_db
from src.modules.pizzas_sizes.pizza_size_repository import (
    PizzaSizeRepository,
    PizzaSizeRepositoryProtocol,
)
from src.modules.pizzas_sizes.pizza_size_service import PizzaSizeService


def get_pizza_size_repository(
    db: Annotated[Prisma, Depends(get_db)],
) -> PizzaSizeRepositoryProtocol:
    return PizzaSizeRepository(db)


def get_pizza_size_service(
    repository: Annotated[
        PizzaSizeRepositoryProtocol,
        Depends(get_pizza_size_repository),
    ],
) -> PizzaSizeService:
    return PizzaSizeService(repository)
