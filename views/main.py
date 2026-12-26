"""
http://localhost:8080/home
This file contains a homepage view only, and a feature of
pagination.

"""
from typing import Annotated

from fastapi import (Depends, 
                    Security, 
                    UploadFile, 
                    File, 
                    Query)
from fastapi.routing import APIRouter

from middleware.rate_limiter import RateLimiterEndPoint
from repository.user import (UserRepository, 
                             CryptoJWT)

from sqlalchemy.ext.asyncio import AsyncSession

from rdms.schema import (UserInDB, 
                         TargetResponse, 
                         ContentResponse,
                         ImagePostingSchema, 
                         PaginationResponse, 
                         PaginationParams)
from rdms.utils import get_session


# INITIALIZING A RATElIMITER TO ENDPOINT.
# THIS RATE LIMITER IS LEAKY BUCKET
# THIS RATELIMITER WILL BE IMPLEMENTED IN AN HOMEPAGE VIEW.
# rate_limiter = RateLimiterEndPoint(rate=1, capacity=10)

# router for homepage (/home)
view = APIRouter(prefix="", tags=["Home"], 
                # dependencies=Depends(rate_limiter)
                )

repository = UserRepository()

cjwt = CryptoJWT()

# method for homepage code, below
@view.get("/home")
async def homepage(current_user: Annotated[UserInDB, Security(cjwt.get_current_user, scopes=["items:read"])], 
                   page: int = Query(1, ge=1), 
                   page_size:int = Query(20, ge=1, le=100), 
                   session: AsyncSession = Depends(get_session)):
    return await repository.repository(current_user=current_user, session=session, page=page, page_size=page_size)

@view.post("/posts")
async def create_posts(current_user: Annotated[UserInDB, Security(cjwt.get_current_user, scopes=["items:write"])], 
                       file: UploadFile = File(...),
                       session: AsyncSession = Depends(get_session)):
    return await repository.image_posts(current_user, file, session)

@view.post("/avatar")
async def post_avatar(current_user: Annotated[UserInDB, Security(cjwt.get_current_user, scopes=["user:me"])], 
                      file: UploadFile = File(...), 
                      session: AsyncSession = Depends(get_session)):
    return await repository.avatar(current_user=current_user, 
                                   file=file, 
                                   session=session)

@view.post("/search")
async def search(search: Annotated[TargetResponse, str], 
                 session: AsyncSession = Depends(get_session)):
    return await repository.search_repository(search,  session)
