"""
http://localhost:8080/signin
http://localhost:8080/login
http://localhost:8080/googleoath2.0

This pageview contain security pages that allows users to
create account, login and using google oauth2.0 to login and creating an 
account. 
"""

from fastapi import Depends
from fastapi.routing import APIRouter
from middleware.rate_limiter import (FWRateLimiterEndpoint, 
                                     FixedWindowRateLimiter)


# this ratelimiter is for login users
rate_limiter = FWRateLimiterEndpoint(lambda: FixedWindowRateLimiter(window_size=60, max_request=5))

authentication = APIRouter(prefix="/auth", tags=["authentication"])


@authentication.get("/login", dependencies=Depends(rate_limiter))
def loginPageView():
    return 

@authentication.get("/signup")
def signinPageView():
    return
