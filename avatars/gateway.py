"""Gateway: route table, public-route list, auth check, forward to the handlers."""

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


def dispatch(ctx, method, path, params=None, body=None, headers=None):
    headers = headers or {}
    handler = ROUTES.get((method, path))
    if handler is None:
        raise HTTPException(404, "Not found")
    if path not in PUBLIC_ROUTES:
        verify_jwt(headers)
    forwarded = dict(headers)
    forwarded["x-request-id"] = headers.get("x-request-id", "-")
    return handler(ctx, params or {}, body, forwarded)
