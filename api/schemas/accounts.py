"""Account, workspace and invitation request models."""

from email.errors import HeaderParseError
from email.headerregistry import Address
import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class EmailAddress(BaseModel):
    email: str=Field(min_length=3,max_length=254)

    @field_validator("email")
    @classmethod
    def normalize(cls,value):
        email=value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):
            raise ValueError("Enter a valid email address")
        return email


class Login(EmailAddress):
    password: str=Field(min_length=1,max_length=256)


class Signup(Login):
    name: str=Field(min_length=1,max_length=80)
    password: str=Field(min_length=12,max_length=256)
    @field_validator("name")
    @classmethod
    def name_clean(cls,value):
        value=value.strip()
        if not value:
            raise ValueError("Name is required")
        return value


class Name(BaseModel):
    name: str=Field(min_length=1,max_length=80)
    @field_validator("name")
    @classmethod
    def clean(cls,value):
        if not value.strip():
            raise ValueError("Name is required")
        return value.strip()


class PasswordChange(BaseModel):
    current: str=Field(min_length=1,max_length=256)
    new: str=Field(min_length=12,max_length=256)


class AccountToken(BaseModel):
    token: str = Field(min_length=43, max_length=43, pattern=r"^[A-Za-z0-9_-]+$")


class PasswordReset(AccountToken):
    password: str = Field(min_length=12, max_length=256)


class GoogleLink(BaseModel):
    password: str = Field(min_length=1, max_length=256)


class Invite(BaseModel):
    role: Literal["editor","viewer"]="editor"
    email: str | None = Field(default=None, min_length=3, max_length=254)

    @field_validator("email")
    @classmethod
    def normalize_recipient(cls, value):
        if value is None:
            return None
        email = EmailAddress(email=value).email
        try:
            address = Address(addr_spec=email)
            if not address.username or not address.domain:
                raise ValueError("Invalid recipient")
        except (HeaderParseError, ValueError):
            raise ValueError("Enter one valid email address") from None
        return email


class Code(BaseModel):
    code: str=Field(min_length=16,max_length=150)
