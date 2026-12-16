"""
http://localhost:8080/signin
http://localhost:8080/login
http://localhost:8080/googleoath2.0

This pageview contain security pages that allows users to
create account, login and using google oauth2.0 to login and creating an 
account. 
"""
from typing import Annotated

from fastapi import (Depends, 
                     Request, 
                     Security, 
                     UploadFile, 
                     File)
from fastapi.routing import APIRouter
from fastapi.security import OAuth2PasswordRequestForm

from middleware.rate_limiter import (RateLimiterEndPoint, 
                                     LeakyBucketRateLimiter)

from sqlalchemy.ext.asyncio import AsyncSession

from repository.user import UserRepository, CryptoJWT
from rdms.schema import UserInDB, RateSystem
from rdms.utils import get_session
from rdms.models import UserModel

from configurations.settings import oauth2_scheme


# this ratelimiter is for login users
rate_limiter = RateLimiterEndPoint(lambda: LeakyBucketRateLimiter(leaky_bucket_rate=60, leaky_bucket_capacity=5))

authentication = APIRouter(prefix="/auth", tags=["authentication"])

repository = UserRepository()
_jwt = CryptoJWT()

@authentication.post("/login", dependencies=[Depends(rate_limiter)])
async def loginPageView(form: Annotated[OAuth2PasswordRequestForm, Depends()], session: AsyncSession = Depends(get_session)):
    user = UserInDB(
        username = form.username, 
        email= None, 
        hash_pwd = form.password
    )
    return await repository.authenticate_user(user, session)

@authentication.post("/signup")
async def signinPageView(user: Annotated[UserInDB, Depends()], 
                         session: AsyncSession = Depends(get_session)):
    return await repository.registering_user_to_db(user, session)
    
@authentication.post("/google")
async def google_authentication(request: Request):
    return

@authentication.get("/credentials")
@authentication.patch("/credentials")
async def account(
    scheme: Annotated[UserInDB, str],
    current_user: Annotated[UserInDB, Depends(_jwt.get_current_user)], 
    session: AsyncSession = Depends(get_session)):
    return await repository.change_credentials(scheme, current_user, session)

@authentication.get("/profile")
# @authentication.post("/profile")
async def profile(current_user: Annotated[UserInDB,
                  Security(_jwt.get_current_user, scopes=["user:me"])]):
    return await repository.profile(current_user)

@authentication.post("/profile")
async def update_profile(current_user):
    return

@authentication.post("/logout")
async def logout(token: Annotated[str, Depends(oauth2_scheme)], 
                 user: UserModel = Security(repository._jwt.get_current_user, scopes=["user:me"]), 
                 session: AsyncSession = Depends(get_session)):
    return await repository.logout_user(token, session)

