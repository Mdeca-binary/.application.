import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from ..middleware.rate_limiter import FixedWindowRateLimiter, FWRateLimiterEndpoint



@pytest.fixture
def clock(monkeypatch):
    class Clock:
        now = 1000.0
        
        def advance(self, seconds: float):
            self.now += seconds
    c = Clock()
    monkeypatch.setattr("time.monotonic", lambda: c.now)
    return c

def make_limiter(window_size=60, max_request=3):
    return FixedWindowRateLimiter(window_size=window_size, 
                                  max_request=max_request)

def test_allows_up_to_max_then_blocks(clock):
    limiter = make_limiter(max_request=3)
    results = [limiter.allow_requests().allowed for _ in range(5)]
    assert results == [True, True, True, False, False]

def test_limit_value_is_reported(clock):
    limiter = make_limiter(max_request=7)
    assert limiter.allow_requests().limit == 7

def test_remaining_counts_down(clock):
    limiter = make_limiter(max_request=3)
    assert limiter.allow_requests().remaining == 2
    assert limiter.allow_requests().remaining == 1
    assert limiter.allow_requests().remaining == 0

def test_limit_value_is_reported(clock):
    limiter = make_limiter(max_request=7)
    assert limiter.allow_requests().limit == 7


def test_blocked_request_has_retry_after(clock):
    limiter = make_limiter(window_size=60, max_request=1)
    limiter.allow_requests()
    
    clock.advance(20)
    result = limiter.allow_requests()
    
    assert result.allowed is False
    assert result.remaining == 0
    assert result.retry_after == 40

def test_still_blocked_just_before_window_ends(clock):
    limiter = make_limiter(window_size=60, max_request=1)
    limiter.allow_requests()
    
    clock.advance(59.9)
    assert limiter.allow_requests().allowed is False

def test_resets_when_window_ends(clock):
    limiter = make_limiter(window_size=60, max_request=2)
    limiter.allow_requests()
    limiter.allow_requests()
    assert limiter.allow_requests().allowed is False
    
    clock.advance(60)
    assert limiter.allow_requests().allowed is True
    assert limiter.allow_requests().allowed is True
    assert limiter.allow_requests().allowed is False
    
def test_boundary_burst_is_possible(clock):
    limiter = make_limiter(window_size=60, max_request=5)
    
    clock.advance(59)
    first = [limiter.allow_requests().allowed for _ in range(5)]
    
    clock.advance(2)
    second = [limiter.allow_requests().allowed for _ in range(5)]
    
    assert all(first) and all(second)


@pytest.fixture
def app_client(clock):
    api = FastAPI()
    limiter = FWRateLimiterEndpoint(
        lambda: FixedWindowRateLimiter(window_size=60, max_request=3)
    )
    
    @api.get("/limited", dependencies=[Depends(limiter)])
    async def limited():
        return {"ok": True}
    
    @api.get("/free")
    async def free():
        return {"ok": True}
    
    return TestClient(api), limiter

def test_endpoint_blocks_after_max(app_client):
    client, _ = app_client
    codes = [client.get("/limited").status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]
    
def test_endpoint_success_headers(app_client):
    client, _ = app_client
    r = client.get("/limited")
    assert r.status_code == 200
    assert r.headers["X-RateLimit-Limit"] == "3"
    assert r.headers["X-RateLimit-Remaining"] == "2"
    
def test_endpoint_429_headers(app_client):
    client, _ = app_client
    for _ in range(3):
        client.get("/limited")
    
    r = client.get("/limited")
    assert r.status_code == 429
    assert r.headers["X-RateLimit-Remaining"] == "0"
    assert int(r.headers["Retry-After"]) >= 1

def test_endpoint_allows_again_after_window(app_client, clock):
    client, _ = app_client
    for _ in range(3):
        client.get("/limited")
    assert client.get("/limited").status_code == 429
    clock.advance(61)
    assert client.get("/limited").status_code == 200

def test_client_have_separate_limits(clock):
    api = FastAPI()
    limiter = FWRateLimiterEndpoint(
        lambda: FixedWindowRateLimiter(window_size=60, max_request=2)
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
    client, _ = app_client
    codes = {client.get("/free").status_code for _ in range(50)}
    assert codes == {200}