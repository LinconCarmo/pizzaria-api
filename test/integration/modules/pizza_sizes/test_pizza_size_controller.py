from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

import pytest
import pytest_asyncio
from httpx import AsyncClient
from prisma import Prisma

from src.core.security import create_access_token
from src.infra.seed import DEFAULT_UNIT
from src.modules.pizza_sizes.pizza_size_schema import PizzaSizeName
from test.factories import (
    DEFAULT_PIZZA_SIZE_ID,
    make_create_pizza_size_request,
    make_update_pizza_size_request,
    seed_pizza_size,
)

pytestmark = pytest.mark.integration

AUTH_USER_ID = "00000000-0000-4000-8000-000000000001"
OTHER_UNIT_ID = UUID("00000000-0000-4000-8000-000000000042")
NON_EXISTENT_UNIT_ID = UUID("00000000-0000-4000-8000-000000000099")


@pytest_asyncio.fixture
async def unit_id(db: Prisma) -> UUID:
    unit = await db.unit.find_unique(where={"cnpj": DEFAULT_UNIT["cnpj"]})
    assert unit is not None
    return UUID(unit.id)


@pytest_asyncio.fixture(autouse=True)
async def clean_pizza_sizes(db: Prisma) -> AsyncGenerator[None]:
    yield
    await db.pizzasize.delete_many()


def _auth_headers(role: str) -> dict[str, str]:
    token = create_access_token(
        sub=AUTH_USER_ID,
        role=role,
    )
    return {"Authorization": f"Bearer {token}"}


def _collection_url(unit_id: UUID) -> str:
    return f"/api/v1/units/{unit_id}/pizza-sizes"


async def test_create_pizza_size_requires_authentication(
    client: AsyncClient,
    unit_id: UUID,
) -> None:
    response = await client.post(
        _collection_url(unit_id),
        json=make_create_pizza_size_request().model_dump(mode="json"),
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


async def test_create_pizza_size_rejects_non_admin(
    client: AsyncClient,
    unit_id: UUID,
) -> None:
    response = await client.post(
        _collection_url(unit_id),
        headers=_auth_headers("STAFF"),
        json=make_create_pizza_size_request().model_dump(mode="json"),
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


async def test_admin_creates_pizza_size_and_persists_it(
    client: AsyncClient,
    db: Prisma,
    unit_id: UUID,
) -> None:
    payload = make_create_pizza_size_request(display_order=4).model_dump(mode="json")

    response = await client.post(
        _collection_url(unit_id),
        headers=_auth_headers("ADMIN"),
        json=payload,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == PizzaSizeName.G.value
    assert body["unit_id"] == str(unit_id)
    assert body["display_order"] == 4

    persisted = await db.pizzasize.find_unique(where={"id": body["id"]})
    assert persisted is not None
    assert persisted.unitId == str(unit_id)
    assert persisted.slices == payload["slices"]
    assert persisted.displayOrder == payload["display_order"]


async def test_create_returns_conflict_for_duplicate_name_in_same_unit(
    client: AsyncClient,
    db: Prisma,
    unit_id: UUID,
) -> None:
    await seed_pizza_size(db, unit_id=unit_id)

    response = await client.post(
        _collection_url(unit_id),
        headers=_auth_headers("ADMIN"),
        json=make_create_pizza_size_request().model_dump(mode="json"),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"


async def test_create_returns_not_found_for_unknown_unit(
    client: AsyncClient,
) -> None:
    response = await client.post(
        _collection_url(NON_EXISTENT_UNIT_ID),
        headers=_auth_headers("ADMIN"),
        json=make_create_pizza_size_request().model_dump(mode="json"),
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


async def test_create_returns_not_found_for_soft_deleted_unit(
    client: AsyncClient,
    db: Prisma,
    unit_id: UUID,
) -> None:
    await db.unit.update(
        where={"id": str(unit_id)},
        data={"deletedAt": datetime.now(UTC)},
    )
    try:
        response = await client.post(
            _collection_url(unit_id),
            headers=_auth_headers("ADMIN"),
            json=make_create_pizza_size_request().model_dump(mode="json"),
        )
    finally:
        await db.unit.update(
            where={"id": str(unit_id)},
            data={"deletedAt": None},
        )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
    assert await db.pizzasize.find_many(where={"unitId": str(unit_id)}) == []


async def test_create_restores_deleted_size_and_updates_its_fields(
    client: AsyncClient,
    db: Prisma,
    unit_id: UUID,
) -> None:
    deleted_size = await seed_pizza_size(
        db,
        unit_id=unit_id,
        name=PizzaSizeName.G,
        slices=8,
        is_active=False,
    )
    await db.pizzasize.update(
        where={"id": deleted_size.id},
        data={"deletedAt": datetime.now(UTC)},
    )
    payload = make_create_pizza_size_request(
        name=PizzaSizeName.G,
        slices=10,
        diameter_cm=Decimal("40.00"),
    ).model_dump(mode="json")

    response = await client.post(
        _collection_url(unit_id),
        headers=_auth_headers("ADMIN"),
        json=payload,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["id"] == deleted_size.id
    assert body["slices"] == 10
    assert Decimal(body["diameter_cm"]) == Decimal("40.00")
    assert body["is_active"] is True
    assert body["unit_id"] == str(unit_id)

    persisted = await db.pizzasize.find_unique(where={"id": deleted_size.id})
    assert persisted is not None
    assert persisted.deletedAt is None
    assert persisted.slices == 10
    assert persisted.diameterCm == Decimal("40.00")
    assert persisted.isActive is True


async def test_list_returns_unit_sizes_ordered_by_display_order(
    client: AsyncClient,
    db: Prisma,
    unit_id: UUID,
) -> None:
    await seed_pizza_size(db, unit_id=unit_id, name=PizzaSizeName.G, display_order=3)
    await seed_pizza_size(db, unit_id=unit_id, name=PizzaSizeName.M, display_order=1)

    response = await client.get(_collection_url(unit_id), headers=_auth_headers("ADMIN"))

    assert response.status_code == 200
    assert [item["name"] for item in response.json()] == ["M", "G"]
    assert [item["display_order"] for item in response.json()] == [1, 3]


async def test_get_returns_pizza_size_from_selected_unit(
    client: AsyncClient,
    db: Prisma,
    unit_id: UUID,
) -> None:
    pizza_size = await seed_pizza_size(db, unit_id=unit_id)

    response = await client.get(
        f"{_collection_url(unit_id)}/{pizza_size.id}",
        headers=_auth_headers("ADMIN"),
    )

    assert response.status_code == 200
    assert response.json()["id"] == pizza_size.id
    assert response.json()["unit_id"] == str(unit_id)


async def test_get_returns_not_found_for_missing_or_other_unit_size(
    client: AsyncClient,
    db: Prisma,
    unit_id: UUID,
) -> None:
    pizza_size = await seed_pizza_size(db, unit_id=unit_id)

    response = await client.get(
        f"{_collection_url(OTHER_UNIT_ID)}/{pizza_size.id}",
        headers=_auth_headers("ADMIN"),
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


async def test_update_changes_and_persists_pizza_size(
    client: AsyncClient,
    db: Prisma,
    unit_id: UUID,
) -> None:
    pizza_size = await seed_pizza_size(db, unit_id=unit_id)
    payload = make_update_pizza_size_request(
        name=PizzaSizeName.M,
        slices=10,
        display_order=2,
        is_active=False,
    ).model_dump(mode="json", exclude_unset=True)

    response = await client.patch(
        f"{_collection_url(unit_id)}/{pizza_size.id}",
        headers=_auth_headers("ADMIN"),
        json=payload,
    )

    assert response.status_code == 200
    assert response.json()["name"] == PizzaSizeName.M.value
    persisted = await db.pizzasize.find_unique(where={"id": pizza_size.id})
    assert persisted is not None
    assert persisted.slices == 10
    assert persisted.displayOrder == 2
    assert persisted.isActive is False


async def test_update_returns_bad_request_for_empty_patch(
    client: AsyncClient,
    unit_id: UUID,
) -> None:
    response = await client.patch(
        f"{_collection_url(unit_id)}/{DEFAULT_PIZZA_SIZE_ID}",
        headers=_auth_headers("ADMIN"),
        json=make_update_pizza_size_request().model_dump(mode="json", exclude_unset=True),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "BAD_REQUEST"


async def test_update_returns_conflict_for_duplicate_name(
    client: AsyncClient,
    db: Prisma,
    unit_id: UUID,
) -> None:
    await seed_pizza_size(db, unit_id=unit_id, name=PizzaSizeName.G)
    pizza_size = await seed_pizza_size(db, unit_id=unit_id, name=PizzaSizeName.M)

    response = await client.patch(
        f"{_collection_url(unit_id)}/{pizza_size.id}",
        headers=_auth_headers("ADMIN"),
        json=make_update_pizza_size_request(name=PizzaSizeName.G).model_dump(
            mode="json",
            exclude_unset=True,
        ),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"


async def test_delete_soft_deletes_pizza_size(
    client: AsyncClient,
    db: Prisma,
    unit_id: UUID,
) -> None:
    pizza_size = await seed_pizza_size(db, unit_id=unit_id)

    response = await client.delete(
        f"{_collection_url(unit_id)}/{pizza_size.id}",
        headers=_auth_headers("ADMIN"),
    )

    assert response.status_code == 204
    persisted = await db.pizzasize.find_unique(where={"id": pizza_size.id})
    assert persisted is not None
    assert persisted.deletedAt is not None
    hidden = await client.get(
        f"{_collection_url(unit_id)}/{pizza_size.id}",
        headers=_auth_headers("ADMIN"),
    )
    assert hidden.status_code == 404


async def test_delete_returns_not_found_for_unknown_pizza_size(
    client: AsyncClient,
    unit_id: UUID,
) -> None:
    response = await client.delete(
        f"{_collection_url(unit_id)}/{DEFAULT_PIZZA_SIZE_ID}",
        headers=_auth_headers("ADMIN"),
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
