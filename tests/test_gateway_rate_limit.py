import threading

import pytest

from avatars import gateway
from avatars.http import HTTPException
from avatars.seed import make_db
from avatars.sessions import SessionCounter


@pytest.fixture(autouse=True)
def reset_rate_limits():
    gateway._RATE_LIMITS = {
        route: {} for route in gateway.RATE_LIMITED_ROUTES
    }
    yield
    gateway._RATE_LIMITS = {
        route: {} for route in gateway.RATE_LIMITED_ROUTES
    }


def make_ctx(client_ip="192.0.2.1"):
    ctx = {
        "db": make_db(),
        "counter": SessionCounter(),
        "client_ip": client_ip,
    }
    return ctx


def add_lead_body():
    return {
        "user_id": "u2",
        "project_id": "p9",
        "name": "Zed",
        "email": "z@example.com",
    }


def chat_body():
    return {
        "user_id": "u2",
        "project_id": "p9",
        "session_id": "s9",
        "text": "hi",
    }


def test_11th_add_lead_request_is_429_with_retry_after():
    ctx = make_ctx()

    for _ in range(10):
        gateway.dispatch(ctx, "POST", "/v2/add-lead", body=add_lead_body())

    with pytest.raises(HTTPException) as exc:
        gateway.dispatch(ctx, "POST", "/v2/add-lead", body=add_lead_body())

    assert exc.value.status_code == 429
    assert exc.value.headers["Retry-After"]


def test_add_lead_and_chat_have_separate_counters():
    ctx = make_ctx()

    for _ in range(10):
        gateway.dispatch(ctx, "POST", "/v2/add-lead", body=add_lead_body())
        gateway.dispatch(ctx, "POST", "/v2/chat", body=chat_body())

    for route, body in (
        ("/v2/add-lead", add_lead_body()),
        ("/v2/chat", chat_body()),
    ):
        with pytest.raises(HTTPException) as exc:
            gateway.dispatch(ctx, "POST", route, body=body)
        assert exc.value.status_code == 429


def test_different_ips_have_independent_counters():
    ctx = make_ctx("192.0.2.1")

    for _ in range(10):
        gateway.dispatch(ctx, "POST", "/v2/add-lead", body=add_lead_body())

    ctx["client_ip"] = "192.0.2.2"
    gateway.dispatch(ctx, "POST", "/v2/add-lead", body=add_lead_body())


def test_expired_counter_is_removed_and_window_resets(monkeypatch):
    ctx = make_ctx()
    now = [100.0]
    monkeypatch.setattr(gateway.time, "monotonic", lambda: now[0])

    for _ in range(10):
        gateway.dispatch(ctx, "POST", "/v2/add-lead", body=add_lead_body())

    now[0] = 160.0
    gateway.dispatch(ctx, "POST", "/v2/add-lead", body=add_lead_body())

    assert "192.0.2.1" in gateway._RATE_LIMITS["/v2/add-lead"]
    assert gateway._RATE_LIMITS["/v2/add-lead"]["192.0.2.1"]["count"] == 1


def test_forwarded_headers_are_not_used_for_ip():
    ctx = make_ctx("invalid")

    for _ in range(10):
        gateway.dispatch(
            ctx,
            "POST",
            "/v2/add-lead",
            body=add_lead_body(),
            headers={"X-Forwarded-For": "198.51.100.10"},
        )

    with pytest.raises(HTTPException) as exc:
        gateway.dispatch(
            ctx,
            "POST",
            "/v2/add-lead",
            body=add_lead_body(),
            headers={"X-Forwarded-For": "198.51.100.10"},
        )
    assert exc.value.status_code == 429


def test_concurrent_requests_are_limited_atomically():
    ctx = make_ctx()
    successes = []
    rate_limited = []

    def send():
        try:
            gateway.dispatch(
                ctx, "POST", "/v2/add-lead", body=add_lead_body()
            )
            successes.append(True)
        except HTTPException as exc:
            if exc.status_code == 429:
                rate_limited.append(exc)

    threads = [threading.Thread(target=send) for _ in range(20)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(successes) == 10
    assert len(rate_limited) == 10
