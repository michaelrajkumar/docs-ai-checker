---
title: Kestrel Pay API overview
description: What the Kestrel Pay API does, its base URL, and the conventions every request follows.
---

# Kestrel Pay API overview

Kestrel Pay is a fictional payments platform. Its REST API lets you take card
payments, issue refunds, store customers, and receive webhook notifications.

## Base URL

All requests go to:

```
https://api.kestrelpay.example/v1
```

The API accepts HTTPS only, with TLS 1.2 or later. Plain HTTP requests are rejected.

## Conventions

- Request and response bodies are JSON. Send `Content-Type: application/json`.
- Amounts are integers in the currency's smallest unit (for example, cents). See [Payments](payments.md).
- Timestamps are Unix seconds, in UTC.
- Every object has an `id` with a type prefix, such as `pay_` for payments and `cus_` for customers.

## Where to go next

- [Authentication](authentication.md): API keys and how to send them.
- [Payments](payments.md): create, capture, and cancel payments.
- [Errors](errors.md): the error format and codes.
