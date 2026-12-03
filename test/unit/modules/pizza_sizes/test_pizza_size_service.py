from decimal import Decimal
from unittest.mock import AsyncMock

import pytest

from src.core.exceptions import BadRequestError, ConflictError, NotFoundError
from src.modules.pizza_sizes.pizza_size_repository import PizzaSizeRepositoryProtocol
from src.modules.pizza_sizes.pizza_size_schema import PizzaSizeName, PizzaSizeResponse
from src.modules.pizza_sizes.pizza_size_service import PizzaSizeService
from src.modules.units.unit_repository import UnitRepositoryProtocol
from test.factories import (
    DEFAULT_PIZZA_SIZE_ID,
    DEFAULT_PIZZA_SIZE_UNIT_ID,
    make_create_pizza_size_request,
    make_pizza_size_row,
    make_update_pizza_size_request,
)


@pytest.fixture
def repository() -> AsyncMock:
    return AsyncMock(spec=PizzaSizeRepositoryProtocol)


@pytest.fixture
def unit_repository() -> AsyncMock:
    unit_repository = AsyncMock(spec=UnitRepositoryProtocol)
    unit_repository.get_by_id.return_value = {"id": str(DEFAULT_PIZZA_SIZE_UNIT_ID)}
    return unit_repository


@pytest.fixture
def service(repository: AsyncMock, unit_repository: AsyncMock) -> PizzaSizeService:
    return PizzaSizeService(repository, unit_repository)


class TestPizzaSizeService:
    class TestCreate:
        async def test_returns_created_pizza_size(
            self,
            service: PizzaSizeService,
            repository: AsyncMock,
            unit_repository: AsyncMock,
        ) -> None:
            repository.create.return_value = make_pizza_size_row()

            result = await service.create(
                make_create_pizza_size_request(display_order=3),
                unit_id=DEFAULT_PIZZA_SIZE_UNIT_ID,
            )

            assert isinstance(result, PizzaSizeResponse)
            assert result.id == DEFAULT_PIZZA_SIZE_ID
            repository.create.assert_awaited_once_with(
                name=PizzaSizeName.G.value,
                slices=8,
                diameter_cm=make_pizza_size_row()["diameterCm"],
                unit_id=DEFAULT_PIZZA_SIZE_UNIT_ID,
                display_order=3,
            )
            unit_repository.get_by_id.assert_awaited_once_with(DEFAULT_PIZZA_SIZE_UNIT_ID)

        async def test_propagates_conflict_when_name_already_exists(
            self,
            service: PizzaSizeService,
            repository: AsyncMock,
        ) -> None:
            repository.create.side_effect = ConflictError()

            with pytest.raises(ConflictError):
                await service.create(
                    make_create_pizza_size_request(),
                    unit_id=DEFAULT_PIZZA_SIZE_UNIT_ID,
                )

        async def test_raises_not_found_when_unit_is_missing_or_deleted(
            self,
            service: PizzaSizeService,
            repository: AsyncMock,
            unit_repository: AsyncMock,
        ) -> None:
            unit_repository.get_by_id.return_value = None

            with pytest.raises(NotFoundError, match="Unit"):
                await service.create(
                    make_create_pizza_size_request(),
                    unit_id=DEFAULT_PIZZA_SIZE_UNIT_ID,
                )

            repository.create.assert_not_awaited()

    class TestGetAll:
        async def test_returns_responses_for_unit(
            self,
            service: PizzaSizeService,
            repository: AsyncMock,
        ) -> None:
            repository.get_all.return_value = [make_pizza_size_row()]

            result = await service.get_all(unit_id=DEFAULT_PIZZA_SIZE_UNIT_ID)

            assert [item.id for item in result] == [DEFAULT_PIZZA_SIZE_ID]
            repository.get_all.assert_awaited_once_with(unit_id=DEFAULT_PIZZA_SIZE_UNIT_ID)

    class TestGetById:
        async def test_returns_response_when_pizza_size_exists(
            self,
            service: PizzaSizeService,
            repository: AsyncMock,
        ) -> None:
            repository.get_by_id.return_value = make_pizza_size_row()

            result = await service.get_by_id(DEFAULT_PIZZA_SIZE_ID, DEFAULT_PIZZA_SIZE_UNIT_ID)

            assert result.id == DEFAULT_PIZZA_SIZE_ID
            repository.get_by_id.assert_awaited_once_with(
                DEFAULT_PIZZA_SIZE_ID,
                DEFAULT_PIZZA_SIZE_UNIT_ID,
            )

        async def test_raises_not_found_when_pizza_size_is_missing(
            self,
            service: PizzaSizeService,
            repository: AsyncMock,
        ) -> None:
            repository.get_by_id.return_value = None

            with pytest.raises(NotFoundError):
                await service.get_by_id(DEFAULT_PIZZA_SIZE_ID, DEFAULT_PIZZA_SIZE_UNIT_ID)

        async def test_returns_stored_diameter_outside_create_constraints(
            self,
            service: PizzaSizeService,
            repository: AsyncMock,
        ) -> None:
            repository.get_by_id.return_value = make_pizza_size_row(diameter_cm=Decimal("0.00"))

            result = await service.get_by_id(DEFAULT_PIZZA_SIZE_ID, DEFAULT_PIZZA_SIZE_UNIT_ID)

            assert result.diameter_cm == Decimal("0.00")

    class TestUpdate:
        async def test_returns_updated_response_and_forwards_patch(
            self,
            service: PizzaSizeService,
            repository: AsyncMock,
        ) -> None:
            repository.update.return_value = make_pizza_size_row(name=PizzaSizeName.M)
            data = make_update_pizza_size_request(name=PizzaSizeName.M, display_order=2)

            result = await service.update(
                DEFAULT_PIZZA_SIZE_ID,
                DEFAULT_PIZZA_SIZE_UNIT_ID,
                data,
            )

            assert result.name == PizzaSizeName.M
            repository.update.assert_awaited_once_with(
                pizza_size_id=DEFAULT_PIZZA_SIZE_ID,
                unit_id=DEFAULT_PIZZA_SIZE_UNIT_ID,
                name=PizzaSizeName.M.value,
                display_order=2,
            )

        async def test_raises_bad_request_when_patch_is_empty(
            self,
            service: PizzaSizeService,
            repository: AsyncMock,
        ) -> None:
            with pytest.raises(BadRequestError):
                await service.update(
                    DEFAULT_PIZZA_SIZE_ID,
                    DEFAULT_PIZZA_SIZE_UNIT_ID,
                    make_update_pizza_size_request(),
                )

            repository.update.assert_not_awaited()

        async def test_propagates_not_found_when_repository_cannot_find_record(
            self,
            service: PizzaSizeService,
            repository: AsyncMock,
        ) -> None:
            repository.update.side_effect = NotFoundError()

            with pytest.raises(NotFoundError):
                await service.update(
                    DEFAULT_PIZZA_SIZE_ID,
                    DEFAULT_PIZZA_SIZE_UNIT_ID,
                    make_update_pizza_size_request(slices=10),
                )

        async def test_propagates_conflict_when_updated_name_is_duplicate(
            self,
            service: PizzaSizeService,
            repository: AsyncMock,
        ) -> None:
            repository.update.side_effect = ConflictError()

            with pytest.raises(ConflictError):
                await service.update(
                    DEFAULT_PIZZA_SIZE_ID,
                    DEFAULT_PIZZA_SIZE_UNIT_ID,
                    make_update_pizza_size_request(name=PizzaSizeName.M),
                )

    class TestSoftDelete:
        async def test_deletes_pizza_size_for_unit(
            self,
            service: PizzaSizeService,
            repository: AsyncMock,
        ) -> None:
            await service.soft_delete(DEFAULT_PIZZA_SIZE_ID, DEFAULT_PIZZA_SIZE_UNIT_ID)

            repository.soft_delete.assert_awaited_once_with(
                pizza_size_id=DEFAULT_PIZZA_SIZE_ID,
                unit_id=DEFAULT_PIZZA_SIZE_UNIT_ID,
            )

        async def test_propagates_not_found_when_record_is_missing(
            self,
            service: PizzaSizeService,
            repository: AsyncMock,
        ) -> None:
            repository.soft_delete.side_effect = NotFoundError()

            with pytest.raises(NotFoundError):
                await service.soft_delete(DEFAULT_PIZZA_SIZE_ID, DEFAULT_PIZZA_SIZE_UNIT_ID)
