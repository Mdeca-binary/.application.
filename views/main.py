"""
http://localhost:8080/home
This file contains a homepage view only, and a feature of
pagination.

"""

from fastapi import Depends
from fastapi.routing import APIRouter

from middleware.rate_limiter import RateLimiterEndPoint


# INITIALIZING A RATElIMITER TO ENDPOINT.
# THIS RATE LIMITER IS LEAKY BUCKET
# THIS RATELIMITER WILL BE IMPLEMENTED IN AN HOMEPAGE VIEW.
# rate_limiter = RateLimiterEndPoint(rate=1, capacity=10)

# router for homepage (/home)
view = APIRouter(prefix="", tags=["Home"], 
                # dependencies=Depends(rate_limiter)
                )

# method for homepage code, below
@view.get("/home")
def homepage():
    return {"message": "Hello, world."}
