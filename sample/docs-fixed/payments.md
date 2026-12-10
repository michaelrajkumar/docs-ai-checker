---
title: Payments
description: Create a card payment, follow its status, and capture or cancel it with the Kestrel Pay API.
---

# Payments

A payment represents one attempt to charge a card. Payment IDs start with `pay_`.

## Create a payment

`POST /v1/payments`

| Parameter | Required | Description |
|---|---|---|
| `amount` | Yes | Integer in the currency's smallest unit. 1050 means 10.50 USD. |
| `currency` | Yes | Three-letter ISO 4217 code in lowercase. |
| `payment_method` | Yes | A tokenized card (`pm_...`) or a saved customer payment method. |
| `customer` | No | A customer ID (`cus_...`) to link the payment to. |
| `capture_method` | No | `automatic` (default) or `manual`. |

Supported currencies: `usd`, `eur`, `gbp`, `inr`, and `thb`.

## Payment status

A payment moves through these statuses:

- `pending`: created, not yet processed.
- `requires_action`: the customer must complete an extra step, such as 3-D Secure.
- `succeeded`: the money was collected.
- `failed`: the charge was declined or errored. The `failure_code` field says why.
- `canceled`: the payment was canceled before capture.

## Manual capture

With `capture_method: manual`, Kestrel Pay only authorizes the card. Capture
the payment with `POST /v1/payments/{id}/capture` within 7 days. If you don't,
the authorization expires and the payment is canceled automatically.

You can capture less than the authorized amount, but only once.

## Cancel a payment

`POST /v1/payments/{id}/cancel` cancels a payment that has not been captured yet.
To return money from a captured payment, create a [refund](refunds.md) instead.
