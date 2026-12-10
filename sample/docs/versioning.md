---
title: API versioning
description: How Kestrel Pay versions its API with dated versions and the Kestrel-Version header.
---

# API versioning

Kestrel Pay releases breaking changes only in new, dated API versions, such as
`2026-06-01`. Backward-compatible changes, like new fields or event types, can
appear in any version.

## Your account's version

Your account is pinned to the newest version on the day you made your first
request. Requests without a version header use that pinned version.

## Choosing a version per request

Send the `Kestrel-Version` header to use a different version for one request:

```
Kestrel-Version: 2026-06-01
```

## Support period

Each API version is supported for 24 months after the next version is released.
