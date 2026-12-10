---
title: Errors
description: The Kestrel Pay error object, HTTP status codes, and common error codes.
---

# Errors

Kestrel Pay uses HTTP status codes to show whether a request succeeded. Failed
requests return a JSON body with an `error` object:

```json
{
  "error": {
    "type": "card_error",
    "code": "card_declined",
    "message": "The card was declined.",
    "param": "payment_method"
  }
}
```

## HTTP status codes

| Status | Error type | Meaning |
|---|---|---|
| 400 | `invalid_request_error` | A parameter is missing or invalid. `param` names it. |
| 401 | `authentication_error` | The API key is missing or invalid. |
| 402 | `card_error` | The card was declined or could not be charged. |
| 404 | `invalid_request_error` | The object does not exist. |
| 409 | `idempotency_error` | An idempotency key was reused with different parameters. |
| 429 | `rate_limit_error` | Too many requests. See [Rate limits](rate-limits.md). |
| 500 | `api_error` | Something went wrong on Kestrel Pay's side. Retry later. |

## Common card error codes

- `card_declined`: the bank declined the charge without a specific reason.
- `insufficient_funds`: the card has too little available balance.
- `expired_card`: the card's expiry date has passed.
- `incorrect_cvc`: the security code is wrong.
