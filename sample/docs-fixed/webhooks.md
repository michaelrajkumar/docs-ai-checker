---
title: Webhooks
description: Receive Kestrel Pay event notifications at your endpoint and verify their signatures.
---

# Webhooks

Kestrel Pay sends an HTTPS `POST` to your webhook endpoint when something
happens in your account, such as a payment succeeding.

## Register an endpoint

Add an endpoint in the dashboard under **Developers > Webhooks**, or with
`POST /v1/webhook_endpoints`. Each endpoint gets its own signing secret,
which starts with `whsec_`.

## Respond quickly

Your endpoint must return a 2xx status within 10 seconds. Do slow work after
responding. If Kestrel Pay gets no 2xx response, it retries with exponential
backoff for up to 3 days.

## Verify the signature

Every request carries a `Kestrel-Signature` header, for example:

```
Kestrel-Signature: t=1767225600,v1=5257a869e7ecebeda32affa62cdca3fa51cad7e77a0e56ff536d0ce8e108d8bd
```

To verify it:

1. Split the header into the timestamp `t` and the signature `v1`.
2. Build the string `{t}.{raw request body}`.
3. Compute an HMAC-SHA256 of that string with your endpoint's signing secret.
4. Compare your result with `v1` using a constant-time comparison.
5. Reject the request if `t` is more than 5 minutes old, to block replay attacks.

For the list of event types you can receive, see [Webhook event types](webhook-events.md).
