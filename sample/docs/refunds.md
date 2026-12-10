---
title: Refunds
description: Refund all or part of a Kestrel Pay payment, the time limits, and how long refunds take to arrive.
---

# Refunds

A refund returns money from a succeeded payment to the customer's card.
Refund IDs start with `re_`.

## Create a refund

`POST /v1/refunds`

| Parameter | Required | Description |
|---|---|---|
| `payment` | Yes | The ID of the payment to refund (`pay_...`). |
| `amount` | No | Amount to refund, in the smallest currency unit. Defaults to the full remaining amount. |
| `reason` | No | `duplicate`, `fraudulent`, or `requested_by_customer`. |

## Partial refunds

You can issue several partial refunds on the same payment until their total
reaches the original payment amount.

## Limits

- Refunds must be created within 180 days of the original payment.
- Kestrel Pay's processing fee on the original payment is not returned when you refund.

## Refund status and timing

A refund is `pending`, then `succeeded` or `failed`. A succeeded refund usually
appears on the customer's statement within 5 to 10 business days, depending on
their bank.
