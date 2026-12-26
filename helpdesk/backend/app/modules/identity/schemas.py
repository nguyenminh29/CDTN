"""Allowlisted administration commands; credentials are input-only secrets."""
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator

from app.schemas.contracts import Contract

Role = Literal['REQUESTER', 'TECHNICIAN', 'SUPERVISOR', 'IT_MANAGER', 'SYSTEM_ADMINISTRATOR']
StateHash = Annotated[str, Field(pattern=r'^[a-f0-9]{64}$')]
Reason = Annotated[str, Field(min_length=1, max_length=2000)]


class StateCommand(Contract):
    expected_state_hash: StateHash
    reason: Reason


class UserCreate(StateCommand):
    email: Annotated[str, Field(min_length=3, max_length=254)]
    display_name: Annotated[str, Field(min_length=1, max_length=255)]
    roles: tuple[Role, ...]
    password: SecretStr

    @field_validator('email')
    @classmethod
    def valid_email(cls, value: str) -> str:
        value = value.strip().lower()
        if value.count('@') != 1 or any(c.isspace() for c in value) or not all(value.split('@')):
            raise ValueError('Invalid email')
        return value

    @field_validator('password')
    @classmethod
    def valid_password(cls, value: SecretStr) -> SecretStr:
        if value is None:
            return value
        if not 12 <= len(value.get_secret_value()) <= 255:
            raise ValueError('Password must contain 12–255 characters')
        return value

    @field_validator('roles')
    @classmethod
    def unique_roles(cls, value: tuple[Role, ...]) -> tuple[Role, ...]:
        if len(value) != len(set(value)):
            raise ValueError('Duplicate role')
        return tuple(sorted(value))


class UserUpdate(UserCreate):
    is_active: bool
    password: SecretStr | None = None
