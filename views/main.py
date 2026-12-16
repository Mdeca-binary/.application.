"""
http://localhost:8080/home
This file contains a homepage view only, and a feature of
pagination.

"""
from typing import Annotated

from fastapi import Depends, Security
from fastapi.routing import APIRouter

from middleware.rate_limiter import RateLimiterEndPoint
from repository.user import UserRepository, CryptoJWT
from rdms.schema import UserInDB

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
async def homepage(current_user: Annotated[UserInDB, Security(cjwt.get_current_user, scopes=["items:read"])]):
    return await repository.repository(current_user)

@view.post("/search")
async def search():
    return
