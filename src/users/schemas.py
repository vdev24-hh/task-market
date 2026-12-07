from pydantic import BaseModel, EmailStr, Field, field_validator


class UserRegister(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8, max_length=128)
    agreement: bool

    @field_validator("agreement")
    @classmethod
    def agreement_must_be_accepted(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Agreement is required")
        return value
