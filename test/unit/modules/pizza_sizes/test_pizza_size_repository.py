from datetime import datetime
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID

import pytest
from prisma import Prisma
from prisma.actions import PizzaSizeActions
from prisma.enums import PizzaSizeName as PrismaPizzaSizeName
from prisma.errors import ForeignKeyViolationError, UniqueViolationError
from prisma.models import PizzaSize

from src.core.exceptions import ConflictError, NotFoundError
from src.modules.pizza_sizes.pizza_size_repository import PizzaSizeRepository
from src.modules.pizza_sizes.pizza_size_schema import PizzaSizeName
from test.factories import (
    DEFAULT_PIZZA_SIZE_ID,
    DEFAULT_PIZZA_SIZE_UNIT_ID,
    make_pizza_size_row,
)

PIZZA_SIZE_ID = DEFAULT_PIZZA_SIZE_ID
UNIT_ID = DEFAULT_PIZZA_SIZE_UNIT_ID
NON_EXISTENT_PIZZA_SIZE_ID = UUID("00000000-0000-4000-8000-000000000099")
PRISMA_ERROR_DATA = {"user_facing_error": {"message": "prisma error"}}


def _row(
    pizza_size_id: UUID = PIZZA_SIZE_ID,
    *,
    deleted_at: datetime | None = None,
    is_active: bool = True,
) -> MagicMock:
    row = MagicMock(spec=PizzaSize)
    row.model_dump.return_value = make_pizza_size_row(
        id=pizza_size_id,
        deleted_at=deleted_at,
        is_active=is_active,
    )
    row.id = str(pizza_size_id)
    return row


@pytest.fixture
def pizza_sizes() -> AsyncMock:
    return AsyncMock(spec=PizzaSizeActions)


@pytest.fixture
def repository(pizza_sizes: AsyncMock) -> PizzaSizeRepository:
    db = AsyncMock(spec=Prisma)
    db.pizzasize = pizza_sizes
    return PizzaSizeRepository(db)


async def _create_pizza_size(
    repository: PizzaSizeRepository,
) -> dict[str, object]:
    return await repository.create(
        name=PizzaSizeName.G.value,
        slices=8,
        diameter_cm=Decimal("35.00"),
        unit_id=UNIT_ID,
    )


async def test_create_persists_fields_and_converts_name_enum(
    repository: PizzaSizeRepository,
    pizza_sizes: AsyncMock,
) -> None:
    pizza_sizes.find_first.return_value = None
    pizza_sizes.create.return_value = _row()

    result = await _create_pizza_size(repository)

    pizza_sizes.find_first.assert_awaited_once_with(
        where={
            "name": PrismaPizzaSizeName.G,
            "unitId": str(UNIT_ID),
            "NOT": [{"deletedAt": None}],
        }
    )
    assert pizza_sizes.create.call_args.kwargs["data"] == {
        "name": PrismaPizzaSizeName.G,
        "slices": 8,
        "diameterCm": Decimal("35.00"),
        "unitId": str(UNIT_ID),
        "displayOrder": 0,
    }
    assert result["name"] == PizzaSizeName.G.value


async def test_create_raises_conflict_when_name_exists_in_unit(
    repository: PizzaSizeRepository,
    pizza_sizes: AsyncMock,
) -> None:
    pizza_sizes.find_first.return_value = None
    pizza_sizes.create.side_effect = UniqueViolationError(PRISMA_ERROR_DATA)

    with pytest.raises(ConflictError):
        await _create_pizza_size(repository)

    pizza_sizes.update.assert_not_awaited()


async def test_create_raises_not_found_when_unit_foreign_key_is_missing(
    repository: PizzaSizeRepository,
    pizza_sizes: AsyncMock,
) -> None:
    pizza_sizes.find_first.return_value = None
    pizza_sizes.create.side_effect = ForeignKeyViolationError(PRISMA_ERROR_DATA)

    with pytest.raises(NotFoundError, match=f"Unit {UNIT_ID} not found"):
        await _create_pizza_size(repository)

    pizza_sizes.create.assert_awaited_once()


async def test_create_restores_deleted_pizza_size_and_updates_its_fields(
    repository: PizzaSizeRepository,
    pizza_sizes: AsyncMock,
) -> None:
    deleted_at = datetime(2026, 11, 1)
    pizza_sizes.find_first.return_value = _row(deleted_at=deleted_at, is_active=False)
    pizza_sizes.update.return_value = _row()

    result = await repository.create(
        name=PizzaSizeName.G.value,
        slices=10,
        diameter_cm=Decimal("40.00"),
        unit_id=UNIT_ID,
        display_order=2,
    )

    pizza_sizes.update.assert_awaited_once_with(
        where={"id": str(PIZZA_SIZE_ID)},
        data={
            "name": PrismaPizzaSizeName.G,
            "slices": 10,
            "diameterCm": Decimal("40.00"),
            "displayOrder": 2,
            "isActive": True,
            "deletedAt": None,
        },
    )
    pizza_sizes.create.assert_not_awaited()
    assert result["id"] == str(PIZZA_SIZE_ID)


async def test_get_by_id_returns_none_when_pizza_size_missing(
    repository: PizzaSizeRepository,
    pizza_sizes: AsyncMock,
) -> None:
    pizza_sizes.find_first.return_value = None

    result = await repository.get_by_id(
        NON_EXISTENT_PIZZA_SIZE_ID,
        UNIT_ID,
    )

    assert result is None
    pizza_sizes.find_first.assert_awaited_once_with(
        where={
            "id": str(NON_EXISTENT_PIZZA_SIZE_ID),
            "unitId": str(UNIT_ID),
            "deletedAt": None,
        }
    )


async def test_get_by_id_returns_pizza_size_when_found(
    repository: PizzaSizeRepository,
    pizza_sizes: AsyncMock,
) -> None:
    pizza_sizes.find_first.return_value = _row()

    result = await repository.get_by_id(PIZZA_SIZE_ID, UNIT_ID)

    assert result is not None
    assert result["id"] == str(PIZZA_SIZE_ID)

    pizza_sizes.find_first.assert_awaited_once_with(
        where={
            "id": str(PIZZA_SIZE_ID),
            "unitId": str(UNIT_ID),
            "deletedAt": None,
        }
    )


async def test_get_all_filters_by_unit_and_orders_by_display_order(
    repository: PizzaSizeRepository,
    pizza_sizes: AsyncMock,
) -> None:
    pizza_sizes.find_many.return_value = [
        _row(),
    ]

    result = await repository.get_all(unit_id=UNIT_ID)

    assert len(result) == 1
    assert result[0]["id"] == str(PIZZA_SIZE_ID)

    pizza_sizes.find_many.assert_awaited_once_with(
        where={
            "unitId": str(UNIT_ID),
            "deletedAt": None,
        },
        order=[{"displayOrder": "asc"}, {"createdAt": "asc"}],
    )


async def test_update_persists_fields(
    repository: PizzaSizeRepository,
    pizza_sizes: AsyncMock,
) -> None:
    pizza_sizes.find_first.return_value = _row()
    pizza_sizes.update.return_value = _row()

    result = await repository.update(
        pizza_size_id=PIZZA_SIZE_ID,
        unit_id=UNIT_ID,
        name=PizzaSizeName.M.value,
        slices=6,
        diameter_cm=Decimal("30.00"),
        display_order=1,
        is_active=False,
    )

    pizza_sizes.update.assert_awaited_once_with(
        where={"id": str(PIZZA_SIZE_ID)},
        data={
            "name": PrismaPizzaSizeName.M,
            "slices": 6,
            "diameterCm": Decimal("30.00"),
            "displayOrder": 1,
            "isActive": False,
        },
    )

    assert result["id"] == str(PIZZA_SIZE_ID)


async def test_update_raises_not_found_when_pizza_size_missing(
    repository: PizzaSizeRepository,
    pizza_sizes: AsyncMock,
) -> None:
    pizza_sizes.find_first.return_value = None

    with pytest.raises(NotFoundError):
        await repository.update(
            pizza_size_id=NON_EXISTENT_PIZZA_SIZE_ID,
            unit_id=UNIT_ID,
            slices=6,
        )

    pizza_sizes.update.assert_not_awaited()


async def test_update_raises_conflict_when_name_exists(
    repository: PizzaSizeRepository,
    pizza_sizes: AsyncMock,
) -> None:
    pizza_sizes.find_first.return_value = _row()
    pizza_sizes.update.side_effect = UniqueViolationError(PRISMA_ERROR_DATA)

    with pytest.raises(ConflictError):
        await repository.update(
            pizza_size_id=PIZZA_SIZE_ID,
            unit_id=UNIT_ID,
            name=PizzaSizeName.M.value,
        )


async def test_soft_delete_sets_deleted_at(
    repository: PizzaSizeRepository,
    pizza_sizes: AsyncMock,
) -> None:
    pizza_sizes.find_first.return_value = _row()

    await repository.soft_delete(
        pizza_size_id=PIZZA_SIZE_ID,
        unit_id=UNIT_ID,
    )

    pizza_sizes.find_first.assert_awaited_once_with(
        where={
            "id": str(PIZZA_SIZE_ID),
            "unitId": str(UNIT_ID),
            "deletedAt": None,
        }
    )

    pizza_sizes.update.assert_awaited_once()

    update_data = pizza_sizes.update.call_args.kwargs["data"]
    assert isinstance(update_data["deletedAt"], datetime)


async def test_soft_delete_raises_not_found_when_pizza_size_missing(
    repository: PizzaSizeRepository,
    pizza_sizes: AsyncMock,
) -> None:
    pizza_sizes.find_first.return_value = None

    with pytest.raises(NotFoundError):
        await repository.soft_delete(
            pizza_size_id=NON_EXISTENT_PIZZA_SIZE_ID,
            unit_id=UNIT_ID,
        )

    pizza_sizes.update.assert_not_awaited()
