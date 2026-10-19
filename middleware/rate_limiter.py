import time
import math
from threading import Lock
from typing import Callable

from pydantic import BaseModel
from fastapi import Request, Response
from fastapi.exceptions import HTTPException

"""
USING LEAKY BUCKET BECAUSE OF ITS ACCURATE PROCESSING RATE, 
AND SMOOTHING OUT TRAFFIC PLUS CONSTANT RATE.

"""

class LeakyBucketRateLimiterSchema(BaseModel):
    allowed: bool
    limit: int
    remaining: int
    retry_after: int

class LeakyBucketRateLimiter:
    
    def __init__(self, leaky_bucket_rate:int, leaky_bucket_capacity:int):
        self.leaky_bucket_rate: int = leaky_bucket_rate
        self.leaky_bucket_capacity: int = leaky_bucket_capacity
        self.leaky_bucket: float = 0.0
        self.prior_update: float = time.monotonic()
        self._lock = Lock()
    
    def allow_requests(self) -> LeakyBucketRateLimiterSchema:
        with self._lock:
            current_time = time.monottyponic() # returns monitored time
            elapsed = current_time - self.prior_update
            self.prior_update = current_time
            # leaked 
            self.leaky_bucket = max(
                0.0, 
                self.leaky_bucket - elapsed * self.leaky_bucket_rate
            )
            allowed = self.leaky_bucket + 1 <= self.leaky_bucket_capacity
            if allowed:
                self.leaky_bucket += 1
                retry_after = 0
            else:
                overflow = self.leaky_bucket + 1 - self.leaky_bucket_capacity
                retry_after = math.ceil(overflow / self.leaky_bucket_rate) \
                        if self.leaky_bucket_rate > 0 else 0
            remaining = max(0,  int(self.leaky_bucket_capacity - self.leaky_bucket))
             
        return LeakyBucketRateLimiterSchema(
           allowed=allowed, 
           limit=self.leaky_bucket_capacity, 
           remaining=remaining, 
           retry_after=retry_after,
       )

class RateLimiterEndPoint:
    
    def __init__(self, rate:float, capacity:float):
        self.rate = rate 
        self.capacity = capacity
        self.limiters: dict[str, LeakyBucketRateLimiter] = {} # one bucket per client
    
    def get_limiter(self, client_ip: str):
        if client_ip not in self.limiters:
            self.limiters[client_ip] = LeakyBucketRateLimiter(
                leaky_bucket_rate=self.rate,
                leaky_bucket_capacity=self.capacity
            )
        return self.limiters[client_ip]
    
    def __call__(self, request: Request, response: Response):
        client_ip = request.client.host if request.client else "anonymous"
        result = self.get_limiter(client_ip).allow_requests()
        
        if not result.allowed:
            raise HTTPException(
                status_code=429, 
                details="Rate limiter has exceed the amount.", 
                headers={
                    "X-RateLimit-Limit": str(result.limit), 
                    "X-RateLimit-Remaining": "0", 
                    "Retry-After": str(result.retry_after)
                },
            )
        # FastAPI merges these headers into the final response
        response.headers["X-RateLimit-Limit"] = str(result.limit)
        response.headers["X-RateLimit-Remaining"] = str(result.remaining)
        
        
class FixedWindowRateLimiter:
    
    def __init__(self, window_size:int, max_request:int):
        self.window_size = window_size
        self.max_request = max_request
        self.request = 0
        self.prior_update = time.monotonic()
        self._lock = Lock()
        
    def allow_requests(self):
        with self._lock:
            current_time = time.monotonic()
            
            if current_time - self.prior_update >= self.window_size:
                self.request = 0
                self.prior_update = current_time
                
            allowed = self.request < self.max_request
            if allowed:
                self.request += 1
                retry_after = 0
            else:
                retry_after = max(1, math.ceil(self.window_size - (current_time - self.prior_update)))
            
            remaining = self.max_request - self.request
        
        return LeakyBucketRateLimiterSchema(
            allowed=allowed, 
            limit=self.max_request, 
            remaining=remaining, 
            retry_after=retry_after
        )

class FWRateLimiterEndpoint:
    
    def __init__(self, limit_factory: Callable[[], object]):
        self.limit_factory = limit_factory
        self.limiters: dict[str, object] = {} # one limit per client IP
        
    def __call__(self, request: Request, response: Response):
        client_ip = request.client.host if request.client else "anonymous"
        
        if client_ip not in self.limiters:
            self.limiters[client_ip] = self.limit_factory()
        
        result = self.limiters[client_ip].allow_requests()
        
        if not result.allowed:
            raise HTTPException(
                status_code=429, 
                detail="Rate limiter exceed the amount.", 
                headers={
                    "X-RateLimit-Limit": str(result.limit), 
                    "X-RateLimit-Remaining": "0", 
                    "Retry-After": str(result.retry_after), 
                },
            )
        response.headers["X-RateLimit-Limit"] = str(result.limit)
        response.headers["X-RateLimit-Remaining"] = str(result.remaining)