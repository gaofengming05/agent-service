from typing import Annotated

from pydantic import Field, SecretStr, StringConstraints

from app.common.schemas import BaseSchema


class LoginRequest(BaseSchema):
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    password: SecretStr = Field(min_length=1, max_length=128)


class RegisterRequest(LoginRequest):
    username: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=80, pattern=r"^[a-zA-Z0-9_]+$")
    ]
    email: Annotated[
        str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=160, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    ]
    password: SecretStr = Field(min_length=8, max_length=128)


class UserResponse(BaseSchema):
    id: int
    username: str
    email: str
    display_name: str | None = Field(serialization_alias="displayName")


class UserSessionResponse(BaseSchema):
    user: UserResponse
