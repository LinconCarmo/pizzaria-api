from uuid import UUID

from src.core.exceptions import BadRequestError, NotFoundError
from src.modules.pizza_sizes.pizza_size_repository import PizzaSizeRepositoryProtocol
from src.modules.pizza_sizes.pizza_size_schema import (
    CreatePizzaSizeRequest,
    PizzaSizeResponse,
    UpdatePizzaSizeRequest,
)
from src.modules.units.unit_repository import UnitRepositoryProtocol


class PizzaSizeService:
    def __init__(
        self,
        repository: PizzaSizeRepositoryProtocol,
        unit_repository: UnitRepositoryProtocol,
    ) -> None:
        self._repository = repository
        self._unit_repository = unit_repository

    async def create(
        self,
        data: CreatePizzaSizeRequest,
        *,
        unit_id: UUID,
    ) -> PizzaSizeResponse:
        if await self._unit_repository.get_by_id(unit_id) is None:
            raise NotFoundError(f"Unit {unit_id} not found")

        raw = await self._repository.create(
            name=data.name.value,
            slices=data.slices,
            diameter_cm=data.diameter_cm,
            unit_id=unit_id,
            display_order=data.display_order,
        )
        return self._to_response(raw)

    async def get_all(
        self,
        *,
        unit_id: UUID,
    ) -> list[PizzaSizeResponse]:
        raw_items = await self._repository.get_all(unit_id=unit_id)
        return [self._to_response(item) for item in raw_items]

    async def get_by_id(self, pizza_size_id: UUID, unit_id: UUID) -> PizzaSizeResponse:
        raw = await self._repository.get_by_id(pizza_size_id, unit_id)

        if raw is None:
            raise NotFoundError(f"Pizza size {pizza_size_id} not found")
        return self._to_response(raw)

    async def update(
        self,
        pizza_size_id: UUID,
        unit_id: UUID,
        data: UpdatePizzaSizeRequest,
    ) -> PizzaSizeResponse:

        updates = data.model_dump(exclude_unset=True)

        if not updates:
            raise BadRequestError("At least one field must be provided for update")

        if "name" in updates and updates["name"] is not None:
            updates["name"] = updates["name"].value

        raw = await self._repository.update(
            pizza_size_id=pizza_size_id,
            unit_id=unit_id,
            **updates,
        )

        return self._to_response(raw)

    async def soft_delete(self, pizza_size_id: UUID, unit_id: UUID) -> None:
        await self._repository.soft_delete(
            pizza_size_id=pizza_size_id,
            unit_id=unit_id,
        )

    def _to_response(self, raw: dict[str, object]) -> PizzaSizeResponse:
        return PizzaSizeResponse.model_validate(
            {
                "id": raw["id"],
                "name": raw["name"],
                "slices": raw["slices"],
                "diameter_cm": raw["diameterCm"],
                "display_order": raw["displayOrder"],
                "unit_id": raw["unitId"],
                "is_active": raw["isActive"],
                "created_at": raw["createdAt"],
                "updated_at": raw["updatedAt"],
            }
        )
