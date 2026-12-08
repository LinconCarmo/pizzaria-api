from datetime import UTC, datetime
from decimal import Decimal
from typing import Protocol, cast
from uuid import UUID

from prisma import Prisma, types
from prisma.enums import PizzaSizeName as PrismaPizzaSizeName
from prisma.errors import ForeignKeyViolationError, UniqueViolationError

from src.core.exceptions import ConflictError, NotFoundError


class PizzaSizeRepositoryProtocol(Protocol):
    async def create(
        self,
        *,
        name: str,
        slices: int,
        diameter_cm: Decimal,
        unit_id: UUID,
        display_order: int = 0,
    ) -> dict[str, object]: ...

    async def get_by_id(self, pizza_size_id: UUID, unit_id: UUID) -> dict[str, object] | None: ...

    async def update(
        self,
        *,
        pizza_size_id: UUID,
        unit_id: UUID,
        name: str | None = None,
        slices: int | None = None,
        diameter_cm: Decimal | None = None,
        display_order: int | None = None,
        is_active: bool | None = None,
    ) -> dict[str, object]: ...

    async def get_all(
        self,
        *,
        unit_id: UUID,
    ) -> list[dict[str, object]]: ...

    async def soft_delete(
        self,
        *,
        pizza_size_id: UUID,
        unit_id: UUID,
    ) -> None: ...


class PizzaSizeRepository:
    def __init__(self, db: Prisma) -> None:
        self._db = db

    async def create(
        self,
        *,
        name: str,
        slices: int,
        diameter_cm: Decimal,
        unit_id: UUID,
        display_order: int = 0,
    ) -> dict[str, object]:

        data: types.PizzaSizeCreateInput = {
            "name": PrismaPizzaSizeName(name),
            "slices": slices,
            "diameterCm": diameter_cm,
            "unitId": str(unit_id),
            "displayOrder": display_order,
        }

        deleted_where: types.PizzaSizeWhereInput = {
            "name": PrismaPizzaSizeName(name),
            "unitId": str(unit_id),
            "NOT": [{"deletedAt": None}],
        }
        deleted = await self._db.pizzasize.find_first(where=deleted_where)

        if deleted is not None:
            restore_data: types.PizzaSizeUpdateInput = {
                "name": PrismaPizzaSizeName(name),
                "slices": slices,
                "diameterCm": diameter_cm,
                "displayOrder": display_order,
                "isActive": True,
                "deletedAt": None,
            }
            restored = await self._db.pizzasize.update(
                where={"id": deleted.id},
                data=restore_data,
            )
            if restored is None:
                raise NotFoundError(f"Pizza size {deleted.id} not found")
            return cast(dict[str, object], restored.model_dump())

        try:
            created = await self._db.pizzasize.create(data=data)
        except ForeignKeyViolationError as exc:
            raise NotFoundError(f"Unit {unit_id} not found") from exc
        except UniqueViolationError as exc:
            raise ConflictError(f"Pizza size {name} already exists in this business unit") from exc
        return cast(dict[str, object], created.model_dump())

    async def get_by_id(self, pizza_size_id: UUID, unit_id: UUID) -> dict[str, object] | None:
        where: types.PizzaSizeWhereInput = {
            "id": str(pizza_size_id),
            "unitId": str(unit_id),
            "deletedAt": None,
        }
        row = await self._db.pizzasize.find_first(where=where)
        if row is None:
            return None
        return cast(dict[str, object], row.model_dump())

    async def update(
        self,
        *,
        pizza_size_id: UUID,
        unit_id: UUID,
        name: str | None = None,
        slices: int | None = None,
        diameter_cm: Decimal | None = None,
        display_order: int | None = None,
        is_active: bool | None = None,
    ) -> dict[str, object]:

        data: types.PizzaSizeUpdateInput = {}

        if name is not None:
            data["name"] = PrismaPizzaSizeName(name)
        if slices is not None:
            data["slices"] = slices
        if diameter_cm is not None:
            data["diameterCm"] = diameter_cm
        if display_order is not None:
            data["displayOrder"] = display_order
        if is_active is not None:
            data["isActive"] = is_active

        where: types.PizzaSizeWhereInput = {
            "id": str(pizza_size_id),
            "deletedAt": None,
            "unitId": str(unit_id),
        }

        existing = await self._db.pizzasize.find_first(where=where)

        if existing is None:
            raise NotFoundError(f"Pizza size {pizza_size_id} not found")

        update_where: types.PizzaSizeWhereUniqueInput = {"id": str(pizza_size_id)}

        try:
            row = await self._db.pizzasize.update(
                where=update_where,
                data=data,
            )
        except UniqueViolationError as exc:
            raise ConflictError("Pizza size with provided unique value already exists") from exc

        if row is None:
            raise NotFoundError(f"Pizza size {pizza_size_id} not found")

        return cast(dict[str, object], row.model_dump())

    async def get_all(
        self,
        *,
        unit_id: UUID,
    ) -> list[dict[str, object]]:
        where: types.PizzaSizeWhereInput = {"unitId": str(unit_id), "deletedAt": None}

        order: list[types.PizzaSizeOrderByInput] = [
            {"displayOrder": "asc"},
            {"createdAt": "asc"},
        ]

        items = await self._db.pizzasize.find_many(
            where=where,
            order=order,
        )

        return [item.model_dump() for item in items]

    async def soft_delete(
        self,
        *,
        pizza_size_id: UUID,
        unit_id: UUID,
    ) -> None:

        where: types.PizzaSizeWhereInput = {
            "id": str(pizza_size_id),
            "unitId": str(unit_id),
            "deletedAt": None,
        }
        existing = await self._db.pizzasize.find_first(where=where)
        if existing is None:
            raise NotFoundError(f"Pizza size {pizza_size_id} not found")

        data: types.PizzaSizeUpdateInput = {"deletedAt": datetime.now(UTC)}
        update_where: types.PizzaSizeWhereUniqueInput = {"id": str(pizza_size_id)}

        await self._db.pizzasize.update(
            where=update_where,
            data=data,
        )
