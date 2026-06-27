from pydantic import BaseModel, EmailStr
from typing import Optional, List
import datetime


class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None


class UserCreate(UserBase):
    password: str


class UserOut(UserBase):
    id: int
    created_at: datetime.datetime

    class Config:
        orm_mode = True


class DocumentBase(BaseModel):
    title: str
    content: Optional[str] = None


class DocumentCreate(DocumentBase):
    pass


class DocumentOut(DocumentBase):
    id: int
    owner_id: int
    created_at: datetime.datetime

    class Config:
        orm_mode = True
