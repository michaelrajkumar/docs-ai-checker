---
title: Webhook event types
description: The Kestrel Pay event types sent to webhook endpoints, and how long events are kept.
---

# Webhook event types

Each webhook request body is an event object with a `type` and the related object in `data`.

| Event type | Sent when |
|---|---|
| `payment.succeeded` | A payment's status becomes `succeeded`. |
| `payment.failed` | A payment's status becomes `failed`. |
| `payment.requires_action` | A payment needs a customer step such as 3-D Secure. |
| `refund.succeeded` | A refund completes. |
| `refund.failed` | A refund fails. |
| `customer.created` | A customer is created. |
| `customer.deleted` | A customer is deleted. |

## Event retention

Kestrel Pay keeps events for 30 days. List recent events with `GET /v1/events`,
for example to recover from webhook downtime longer than the 3-day retry window.
