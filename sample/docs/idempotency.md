---
title: Idempotent requests
description: Use the Idempotency-Key header to retry Kestrel Pay POST requests safely without double charging.
---

# Idempotent requests

Network errors can leave you unsure whether a request went through. An
idempotency key lets you retry a `POST` request safely: Kestrel Pay performs it
at most once.

## Sending a key

Add an `Idempotency-Key` header to any `POST` request. Use a unique value of up
to 255 characters, such as a UUID.

```
Idempotency-Key: 6f1c2b4e-8d3a-4f5e-9b7c-2a1d0e9f8c7b
```

`GET` requests are idempotent by nature and ignore the header.

## How keys behave

Kestrel Pay stores each key with the first response for 24 hours. A retry with
the same key in that time returns the stored response instead of running the
request again.

If you reuse a key with different parameters than the first request, as
described above, the request fails with HTTP 409 and error type `idempotency_error`.
