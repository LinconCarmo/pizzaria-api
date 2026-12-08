from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from src.shared.types import BaseSchema


class PizzaSizeName(StrEnum):
    P = "P"
    M = "M"
    G = "G"
    FAMILIA = "FAMILIA"


class CreatePizzaSizeRequest(BaseModel):
    name: PizzaSizeName = Field(..., description="Name of Pizza Size", examples=["FAMILIA"])
    slices: int = Field(..., ge=1, description="Number of slices", examples=[8])
    diameter_cm: Decimal = Field(
        ...,
        gt=0,
        max_digits=5,
        decimal_places=2,
        description="Pizza diameter in cm",
        examples=[30],
    )
    display_order: int = Field(
        default=0,
        ge=0,
        description="Display order of the pizza size",
        examples=[1],
    )

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value


class UpdatePizzaSizeRequest(BaseModel):
    name: PizzaSizeName | None = Field(
        default=None, description="Name of Pizza Size", examples=["FAMILIA"]
    )
    slices: int | None = Field(
        default=None,
        ge=1,
        description="Number of slices",
        examples=[8],
    )
    diameter_cm: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=5,
        decimal_places=2,
        description="Pizza diameter in cm",
        examples=[30],
    )

    display_order: int | None = Field(
        default=None,
        ge=0,
        description="Display order of the pizza size",
        examples=[1],
    )
    is_active: bool | None = Field(
        default=None,
        description="Whether pizza size is active",
        examples=[True],
    )

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @model_validator(mode="before")
    @classmethod
    def reject_null_fields(cls, data: object) -> object:
        if isinstance(data, dict):
            for field, value in data.items():
                if value is None:
                    raise ValueError(f"{field} cannot be null")

        return data


class PizzaSizeResponse(BaseSchema):
    id: UUID = Field(
        ..., description="Pizza Size ID (UUID)", examples=["7c9e6679-7425-40de-944b-e07fc1f90ae7"]
    )

    name: PizzaSizeName = Field(..., description="Name of Pizza Size", examples=["FAMILIA"])
    slices: int = Field(..., description="Number of slices", examples=[8])
    diameter_cm: Decimal = Field(
        ...,
        description="Pizza diameter in cm",
        examples=[30],
    )
    display_order: int = Field(
        ...,
        description="Display order of the pizza size",
        examples=[1],
    )
    unit_id: UUID = Field(
        ...,
        description="Business unit ID (UUID)",
        examples=["7c9e6679-7425-40de-944b-e07fc1f90ae7"],
    )
    is_active: bool = Field(..., description="Whether pizza size is active", examples=[True])
    created_at: datetime = Field(
        ..., description="Creation timestamp", examples=["2026-05-20T12:00:00Z"]
    )
    updated_at: datetime = Field(
        ..., description="Last update timestamp", examples=["2026-05-20T12:00:00Z"]
    )
