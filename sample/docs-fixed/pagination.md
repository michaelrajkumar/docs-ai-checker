---
title: Pagination
description: Page through Kestrel Pay list endpoints with limit, starting_after and ending_before.
---

# Pagination

List endpoints such as `GET /v1/payments`, `GET /v1/customers`, and
`GET /v1/events` return results in pages, newest first.

## Parameters

| Parameter | Description |
|---|---|
| `limit` | Number of objects to return, from 1 to 100. Default 10. |
| `starting_after` | An object ID. Returns the objects after it (the next page). |
| `ending_before` | An object ID. Returns the objects before it (the previous page). |

## Response

```json
{
  "data": [ ... ],
  "has_more": true
}
```

To fetch every page, pass the `id` of the last object in `data` as
`starting_after` until `has_more` is `false`.
