---
title: Rate limits
description: How many Kestrel Pay API requests you can send per second, and how to handle HTTP 429.
---

# Rate limits

Kestrel Pay limits how many requests each account can send:

- Live mode: 100 requests per second.
- Test mode: 25 requests per second.

## Rate limit headers

Every response includes:

- `X-RateLimit-Limit`: your limit per second.
- `X-RateLimit-Remaining`: requests left in the current second.
- `X-RateLimit-Reset`: Unix time when the window resets.

## When you hit the limit

Requests over the limit fail with HTTP 429 and error type `rate_limit_error`.
The response has a `Retry-After` header with the number of seconds to wait.
Retry after that delay, ideally with exponential backoff and jitter.
