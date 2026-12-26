"""Catalog mutations preserve stable IDs and codes."""
from typing import Annotated

from pydantic import Field

from app.modules.identity.schemas import StateCommand


class CatalogCreate(StateCommand):
    id: Annotated[int, Field(strict=True, gt=0, le=2147483647)]
    code: Annotated[str, Field(pattern=r'^[A-Z][A-Z0-9_]{0,63}$')]
    name: Annotated[str, Field(min_length=1, max_length=255)]
    is_active: bool = False


class CatalogUpdate(StateCommand):
    name: Annotated[str, Field(min_length=1, max_length=255)]
    is_active: bool
