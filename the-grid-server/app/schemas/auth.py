from typing import Literal
from pydantic import BaseModel, ConfigDict, Field 
from app.models.enums import Gender 


class GoogleSignInRequest(BaseModel):
    id_token: str = Field(min_length=1)


class StudentRegisterRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    
    id_token: str = Field(min_length=1)
    name: str = Field(min_length=1, max_length=100)
    gender: Gender 
    student_id: str = Field(pattern=r"^\d{2}[1-3]\d*$")
    phone_number: str | None = Field(None, max_length=20)
    codeforces_handle: str | None = Field(None, min_length=1, max_length=100)
    vjudge_handle: str | None = Field(None, min_length=1, max_length=100)


class TokenOut(BaseModel):
    access_token: str 
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


class TokenPayload(BaseModel):
    sub: str 
    exp: int 