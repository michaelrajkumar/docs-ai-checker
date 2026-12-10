---
title: Authentication
description: How to authenticate Kestrel Pay API requests with secret API keys, and how to roll a key.
---

# Authentication

Kestrel Pay authenticates requests with API keys. Find your keys in the
Kestrel Pay dashboard under **Developers > API keys**.

## Key types

| Key | Prefix | Use |
|---|---|---|
| Secret key, live | `kp_live_` | Server-side requests that move real money |
| Secret key, test | `kp_test_` | Server-side requests in [test mode](test-mode.md) |
| Publishable key | `pk_live_` / `pk_test_` | Client-side only, to tokenize card details in the browser or app |

Never put a secret key in client-side code or a public repository.

## Sending the key

Send the secret key as a bearer token in the `Authorization` header:

```
Authorization: Bearer kp_test_51Hx...
```

Requests without a valid key fail with HTTP 401 and error type `authentication_error`.

## Rolling a key

If a secret key may have leaked, roll it in the dashboard. Rolling creates a new
key immediately. The old key keeps working for 24 hours, so you can deploy the
new key without downtime, and then stops working.
