import datetime

from typing import List, Generic, TypeVar

from fastapi import Query

from pydantic import BaseModel, ConfigDict, Field


from enum import Enum

T = TypeVar("T")

class Token(BaseModel):
    access_token: str
    token_type: str
    
class TokenData(BaseModel):
    username: str | None  = None
    scopes: list[str] = []
    
class User(BaseModel):
    username: str 
    email: str | None = None
    is_active: bool | None = None
    is_superuser: bool | None = None
    is_anonymous: bool | None = None

class AvatarSchema(BaseModel):
    id: int
    image_url: str
    content_type: str | None = None
    uploaded_at: datetime.datetime
    
    model_config = ConfigDict(from_attributes=True)

class UserInDB(User):
    hash_pwd: str # Hashed Password
    profile_picture: AvatarSchema | None = None
    model_config = ConfigDict(from_attributes=True)

class ImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    image_url: str
    content_type: str | None = None
    uploaded_at: datetime.datetime

class AvatarOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    image_url: str
    content_type: str | None = None
    uploaded_at: datetime.datetime

class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    username: str
    email: str
    images: list[ImageOut]
    avatar: AvatarOut

class ImagePostingSchema(BaseModel):
    id: int
    image_url: str
    content_type: str | None = None
    uploaded_at: datetime.datetime
        
    model_config = ConfigDict(from_attributes=True)

class SortOrder(str, Enum):
    asc = "asc"
    desc = "desc"
    
class SortField(str, Enum):
    uploaded_at = "uploaded_at"
    
class PaginationParams(BaseModel):
    page: int = Query(1, ge=1)
    page_size: int = Query(20, ge=1, le=100)

class PaginationResponse(BaseModel):
    items: list
    page: int 
    page_size: int
    total: int
    
    
class ContentResponse(BaseModel):
    username: str
    post: str
    image_url: str
    content_type: str
    uploaded_at: str
    
    class Config:
        from_attributes = True

class TargetResponse(BaseModel):
    target: str

class Post(BaseModel):
    pass

class RateSystem(BaseModel):
    followers: int | None = 0
    following: int | None = 0
