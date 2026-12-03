from typing import Annotated

from fastapi import Depends
from prisma import Prisma

from src.infra.database import get_db
from src.modules.pizza_sizes.pizza_size_repository import (
    PizzaSizeRepository,
    PizzaSizeRepositoryProtocol,
)
from src.modules.pizza_sizes.pizza_size_service import PizzaSizeService
from src.modules.units.unit_dependencies import get_unit_repository
from src.modules.units.unit_repository import UnitRepositoryProtocol


def get_pizza_size_repository(
    db: Annotated[Prisma, Depends(get_db)],
) -> PizzaSizeRepositoryProtocol:
    return PizzaSizeRepository(db)


def get_pizza_size_service(
    repository: Annotated[
        PizzaSizeRepositoryProtocol,
        Depends(get_pizza_size_repository),
    ],
    unit_repository: Annotated[
        UnitRepositoryProtocol,
        Depends(get_unit_repository),
    ],
) -> PizzaSizeService:
    return PizzaSizeService(repository, unit_repository)
