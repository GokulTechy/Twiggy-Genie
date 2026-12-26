"""User and evaluation token schemas."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

SupportedDiet = Literal["veg", "jain", "eggetarian", "nonveg"]


class EvalTokenRequest(BaseModel):
    diet: SupportedDiet = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str | None = Field(default=None, max_length=100)
    budget: float | None = Field(default=None, gt=0)
    name: str | None = Field(default="Guest User", max_length=120)

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, v: list[str]) -> list[str]:
        return sorted({a.strip().lower() for a in v if isinstance(a, str) and a.strip()})


class EvalTokenResponse(BaseModel):
    token: str


class SignupRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    address: str | None = Field(default=None, max_length=500)
    diet: SupportedDiet = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str | None = Field(default=None, max_length=100)
    budget: float | None = Field(default=None, gt=0)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        email = v.strip().lower()
        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValueError("Please provide a valid email address.")
        return email

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, v: list[str]) -> list[str]:
        return sorted({a.strip().lower() for a in v if isinstance(a, str) and a.strip()})


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class ProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    address: str | None = Field(default=None, max_length=500)
    diet: SupportedDiet | None = None
    allergens: list[str] | None = None
    city: str | None = Field(default=None, max_length=100)
    budget: float | None = Field(default=None, gt=0)


class AuthResponse(BaseModel):
    token: str
    user: "UserProfileResponse"


class UserProfileResponse(BaseModel):
    id: int
    name: str
    email: str | None = None
    address: str | None = None
    diet: str
    allergens: list[str]
    city: str | None
    budget: float | None

    model_config = {"from_attributes": True}


AuthResponse.model_rebuild()
