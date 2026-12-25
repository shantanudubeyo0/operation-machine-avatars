"""Gateway: route table, public-route list, auth check, forward to the handlers."""

import math
import ipaddress
import threading
import time

from avatars import chat, leads, usage
from avatars.auth import verify_jwt
from avatars.http import HTTPException

PUBLIC_ROUTES = {"/health", "/v2/get-data-lead", "/v2/add-lead", "/v2/chat"}

# (method, path) -> handler(ctx, params, body, headers)
ROUTES = {
    ("GET", "/health"): lambda ctx, p, b, h: {"status": "ok"},
    ("GET", "/v2/get-data-lead"): lambda ctx, p, b, h: leads.get_data_lead(ctx["db"], p["user_id"], p["project_id"]),
    ("POST", "/v2/save-data-f"): lambda ctx, p, b, h: leads.save_data(ctx["db"], b, h),
    ("POST", "/v2/add-lead"): lambda ctx, p, b, h: leads.add_lead(ctx["db"], b),
    ("GET", "/v2/fetch-lead-data"): lambda ctx, p, b, h: leads.fetch_lead_data(ctx["db"], p["user_id"], p["project_id"]),
    ("GET", "/v2/usage"): lambda ctx, p, b, h: usage.user_usage(ctx["db"], p["user_id"], h),
    ("POST", "/v2/chat"): lambda ctx, p, b, h: chat.send_message(ctx["db"], ctx["counter"], b),
}

RATE_LIMIT_WINDOW_SECONDS = 60
RATE_LIMIT_REQUESTS = 10
RATE_LIMITED_ROUTES = {"/v2/add-lead", "/v2/chat"}
_RATE_LIMITS = {route: {} for route in RATE_LIMITED_ROUTES}
_RATE_LIMIT_LOCK = threading.Lock()


def _client_ip(ctx):
    for name in ("client_ip", "remote_addr"):
        value = ctx.get(name)
        if value:
            try:
                return str(ipaddress.ip_address(str(value).strip()))
            except ValueError:
                continue
    return "unknown"


def _check_rate_limit(route, client_ip):
    with _RATE_LIMIT_LOCK:
        now = time.monotonic()
        for route_counters in _RATE_LIMITS.values():
            expired = [
                ip
                for ip, window in route_counters.items()
                if now - window["started_at"] >= RATE_LIMIT_WINDOW_SECONDS
            ]
            for ip in expired:
                del route_counters[ip]

        counters = _RATE_LIMITS[route]
        window = counters.get(client_ip)
        if window is None:
            counters[client_ip] = {"started_at": now, "count": 1}
            return None

        if window["count"] >= RATE_LIMIT_REQUESTS:
            retry_after = max(
                1,
                math.ceil(
                    RATE_LIMIT_WINDOW_SECONDS - (now - window["started_at"])
                ),
            )
            return retry_after

        window["count"] += 1
        return None


def dispatch(ctx, method, path, params=None, body=None, headers=None):
    headers = headers or {}
    handler = ROUTES.get((method, path))
    if handler is None:
        raise HTTPException(404, "Not found")
    if path not in PUBLIC_ROUTES:
        verify_jwt(headers)
    if method == "POST" and path in RATE_LIMITED_ROUTES:
        retry_after = _check_rate_limit(path, _client_ip(ctx))
        if retry_after is not None:
            raise HTTPException(
                429,
                "Rate limit exceeded",
                headers={"Retry-After": str(retry_after)},
            )
    forwarded = dict(headers)
    forwarded["x-request-id"] = headers.get("x-request-id", "-")
    return handler(ctx, params or {}, body, forwarded)
