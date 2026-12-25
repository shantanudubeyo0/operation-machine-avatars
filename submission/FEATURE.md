# Feature: Rate Limiting and Auth Hardening for Public Routes

## Plan (half a page)

Add an in-memory rate limiter for `POST /v2/add-lead` and `POST /v2/chat`. Each
route will allow 10 requests per 60 seconds per client IP, with separate counters
for the two routes. The 11th request in the window should return 429 with
`Retry-After`.

The limiter will run in process memory and use the request client IP as the
counter key. It will not change existing public/protected route behavior or
protected-route authentication.

## How to demo

1. Send 10 requests to `/v2/add-lead` from one IP.
2. Send one more and confirm 429 with `Retry-After`.
3. Send requests to `/v2/chat` from the same IP and confirm it has an independent
   10-request allowance.
4. Confirm protected routes still require their existing authentication.

## Tests added

- Limit allows 10 requests and rejects the next request with 429.
- Counters are separate for `/v2/add-lead` and `/v2/chat`.
- Different IPs have independent counters.
- Public/protected route behavior remains unchanged.

## Docs updated

Document the 10-request/60-second limit, route coverage, separate counters,
429/`Retry-After` behavior, and in-memory scope.

## Not done

- No distributed or persistent limiter.
- No cross-process coordination.
- No advanced authentication or security features.
