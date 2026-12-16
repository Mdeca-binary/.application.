import pytest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from ..middleware.rate_limiter import LeakyBucketRateLimiter, RateLimiterEndPoint


@pytest.fixture
def clock(monkeypatch):
    class Clock:
        now = 1000.0
        
        def advance(self, seconds: float):
            self.now += seconds
    c = Clock()
    monkeypatch.setattr("summer.middleware.rate_limiter.time", 
                        SimpleNamespace(monotonic=lambda: c.now), 
                        )
    return c

def make_limiter(rate=1.0, capacity=3):
    return LeakyBucketRateLimiter(leaky_bucket_rate=rate, 
                                  leaky_bucket_capacity=capacity)

def test_allows_up_to_capacity_then_blocks(clock):
    limiter = make_limiter(capacity=3)
    results = [limiter.allow_requests().allowed for _ in range(5)]
    assert results == [True, True, True, False, False]

def test_limit_value_is_reported(clock):
    limiter = make_limiter(capacity=7)
    assert limiter.allow_requests().limit == 7

def test_remaining_counts_down(clock):
    limiter = make_limiter(capacity=3)
    assert limiter.allow_requests().remaining == 2
    assert limiter.allow_requests().remaining == 1
    assert limiter.allow_requests().remaining == 0

def test_limit_value_is_reported(clock):
    limiter = make_limiter(capacity=7)
    assert limiter.allow_requests().limit == 7

def test_bucket_leaks_over_time(clock):
    limiter = make_limiter(rate=1, capacity=2)
    limiter.allow_requests()
    limiter.allow_requests()
    assert limiter.allow_requests().allowed is False
    
    clock.advance(1)
    assert limiter.allow_requests().allowed is True
    assert limiter.allow_requests().allowed is False

def test_fractional_leak_rate(clock):
    limiter = make_limiter(rate=0.5, capacity=2)
    limiter.allow_requests()
    limiter.allow_requests()
    
    clock.advance(1)
    assert limiter.allow_requests().allowed is False
    
    clock.advance(1)
    assert limiter.allow_requests().allowed is True

def test_still_blocked_request_do_not_fill_the_bucket(clock):
    limiter = make_limiter(rate=1, capacity=2)
    limiter.allow_requests()
    limiter.allow_requests()
    
    for _ in range(20):
        assert limiter.allow_requests().allowed is False
    
    clock.advance(1)
    assert limiter.allow_requests().allowed is True
        
def test_bucket_never_goes_negative_after_long_idle(clock):
    limiter = make_limiter(rate=1, capacity=3)
    limiter.allow_requests()
    
    clock.advance(10000)
    result = [limiter.allow_requests().allowed for _ in range(5)]
    assert result == [True, True, True, False, False]
    
def test_steady_rate_is_allowed_forever(clock):
    limiter = make_limiter(rate=1, capacity=1)
    
    for _ in range(20):
        assert limiter.allow_requests().allowed is True
        clock.advance(1)
        
def test_faster_than_leak_rate_gets_blocked(clock):
    limiter = make_limiter(rate=1, capacity=1)
    result = []
    for _ in range(6):
        result.append(limiter.allow_requests().allowed)
        clock.advance(0.5)
    assert result ==[True, False, True, False, True, False]

def test_retry_after_when_full(clock):
    limiter = make_limiter(rate=1, capacity=1)
    limiter.allow_requests()
    result = limiter.allow_requests()
    assert result.allowed is False
    assert result.remaining == 0
    assert result.retry_after == 1
    
def test_retry_after_with_slow_leak(clock):
    limiter = make_limiter(rate=0.5, capacity=1)
    limiter.allow_requests()
    assert limiter.allow_requests().retry_after == 2
    
def test_retry_after_is_honest(clock):
    limiter = make_limiter(rate=0.3, capacity=2)
    limiter.allow_requests()
    limiter.allow_requests()
    
    blocked = limiter.allow_requests()
    assert blocked.allowed is False
    
    clock.advance(blocked.retry_after)
    assert limiter.allow_requests().allowed is True

def test_thread_safety_never_exceeds_capacity(clock):
    limiter = make_limiter(rate=0.0001, capacity=50)
    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: limiter.allow_requests().allowed, range(200)))
    
    assert sum(results) == 50
    

@pytest.fixture
def app_client(clock):
    api = FastAPI()
    limiter = RateLimiterEndPoint(
        lambda: make_limiter(rate=1, capacity=3)
    )
    
    @api.get("/limited", dependencies=[Depends(limiter)])
    async def limited():
        return {"ok": True}
    
    @api.get("/free")
    async def free():
        return {"ok": True}
    
    return TestClient(api)

def test_endpoint_blocks_after_capacity(app_client):
    codes = [app_client.get("/limited").status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]
    
def test_endpoint_success_headers(app_client):
    r = app_client.get("/limited")
    assert r.status_code == 200
    assert r.headers["X-RateLimit-Limit"] == "3"
    assert r.headers["X-RateLimit-Remaining"] == "2"
    
def test_endpoint_429_headers(app_client):
    for _ in range(3):
        app_client.get("/limited")
    
    r = app_client.get("/limited")
    assert r.status_code == 429
    assert r.headers["X-RateLimit-Remaining"] == "0"
    assert int(r.headers["Retry-After"]) == 1

def test_endpoint_recovers_after_leak(app_client, clock):
    for _ in range(3):
        app_client.get("/limited")
    assert app_client.get("/limited").status_code == 429
    
    clock.advance(2)
    codes = [app_client.get("/limited").status_code for _ in range(3)]
    assert codes == [200, 200, 429]

def test_client_have_separate_buckets(clock):
    api = FastAPI()
    limiter = RateLimiterEndPoint(
        lambda: make_limiter(rate=1, capacity=2)
    )
    @api.get("/limited", dependencies=[Depends(limiter)])
    async def limited():
        return {"ok": True}
    
    a = TestClient(api, client=("1.1.1.1", 5000))
    b = TestClient(api, client=("2.2.2.2", 5000))
    a.get("/limited")
    a.get("/limited")
    assert a.get("/limited").status_code == 429
    assert b.get("/limited").status_code == 200

def test_unlimited_endpoint_is_never_blocked(app_client):
    codes = {app_client.get("/free").status_code for _ in range(50)}
    assert codes == {200}