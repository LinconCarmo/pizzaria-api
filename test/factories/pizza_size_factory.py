from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from prisma import Prisma, types
from prisma.enums import PizzaSizeName as PrismaPizzaSizeName
from prisma.models import PizzaSize

from src.modules.pizza_sizes.pizza_size_schema import (
    CreatePizzaSizeRequest,
    PizzaSizeName,
    UpdatePizzaSizeRequest,
)

NOW = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
DEFAULT_PIZZA_SIZE_ID = UUID("00000000-0000-4000-8000-000000000001")
DEFAULT_PIZZA_SIZE_UNIT_ID = UUID("00000000-0000-4000-8000-000000000002")


def make_pizza_size_row(
    *,
    id: UUID = DEFAULT_PIZZA_SIZE_ID,
    name: PizzaSizeName = PizzaSizeName.G,
    slices: int = 8,
    diameter_cm: Decimal = Decimal("35.00"),
    display_order: int = 0,
    is_active: bool = True,
    unit_id: UUID = DEFAULT_PIZZA_SIZE_UNIT_ID,
    created_at: datetime = NOW,
    updated_at: datetime = NOW,
    deleted_at: datetime | None = None,
) -> dict[str, object]:
    return {
        "id": str(id),
        "name": name.value,
        "slices": slices,
        "diameterCm": diameter_cm,
        "displayOrder": display_order,
        "isActive": is_active,
        "unitId": str(unit_id),
        "createdAt": created_at,
        "updatedAt": updated_at,
        "deletedAt": deleted_at,
    }


def make_create_pizza_size_request(
    *,
    name: PizzaSizeName = PizzaSizeName.G,
    slices: int = 8,
    diameter_cm: Decimal = Decimal("35.00"),
    display_order: int = 0,
) -> CreatePizzaSizeRequest:
    return CreatePizzaSizeRequest(
        name=name,
        slices=slices,
        diameter_cm=diameter_cm,
        display_order=display_order,
    )


def make_update_pizza_size_request(
    *,
    name: PizzaSizeName | None = None,
    slices: int | None = None,
    diameter_cm: Decimal | None = None,
    display_order: int | None = None,
    is_active: bool | None = None,
) -> UpdatePizzaSizeRequest:
    updates: dict[str, object] = {}
    if name is not None:
        updates["name"] = name
    if slices is not None:
        updates["slices"] = slices
    if diameter_cm is not None:
        updates["diameter_cm"] = diameter_cm
    if display_order is not None:
        updates["display_order"] = display_order
    if is_active is not None:
        updates["is_active"] = is_active

    return UpdatePizzaSizeRequest.model_validate(updates)


async def seed_pizza_size(
    db: Prisma,
    *,
    name: PizzaSizeName = PizzaSizeName.G,
    unit_id: UUID = DEFAULT_PIZZA_SIZE_UNIT_ID,
    slices: int = 8,
    diameter_cm: Decimal = Decimal("35.00"),
    display_order: int = 0,
    is_active: bool = True,
) -> PizzaSize:
    data: types.PizzaSizeCreateInput = {
        "name": PrismaPizzaSizeName(name.value),
        "unitId": str(unit_id),
        "slices": slices,
        "diameterCm": diameter_cm,
        "displayOrder": display_order,
        "isActive": is_active,
    }
    return await db.pizzasize.create(data=data)
