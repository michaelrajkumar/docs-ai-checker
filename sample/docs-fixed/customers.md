---
title: Customers
description: Store customers and their saved payment methods in Kestrel Pay for repeat payments.
---

# Customers

A customer object stores contact details and saved payment methods, so returning
buyers don't have to re-enter their card. Customer IDs start with `cus_`.

## Create a customer

`POST /v1/customers`

| Parameter | Required | Description |
|---|---|---|
| `email` | Yes | The customer's email address. |
| `name` | No | Full name. |
| `metadata` | No | Up to 20 key-value pairs for your own use. |

## Save a payment method

Attach a tokenized card to a customer with
`POST /v1/customers/{id}/payment_methods`. Pass the saved method's ID as
`payment_method` when you [create a payment](payments.md).

## Delete a customer

`DELETE /v1/customers/{id}` deletes the customer and detaches all of their saved
payment methods. Past payments linked to the customer are kept.
