---
title: Test mode
description: Try the Kestrel Pay API without moving real money, using test keys and test card numbers.
---

# Test mode

As mentioned in the previous section, you use the other key here. Everything you
create with it lives in a separate sandbox and never touches real money, and the
dashboard shows test data when the **Viewing test data** toggle is on.

## Test card numbers

Use any future expiry date and any 3-digit CVC with these numbers:

| Card number | Result |
|---|---|
| 4242 4242 4242 4242 | Payment succeeds. |
| 4000 0000 0000 0002 | Payment fails with `card_declined`. |
| 4000 0000 0000 9995 | Payment fails with `insufficient_funds`. |
| 4000 0000 0000 3220 | Payment needs 3-D Secure (`requires_action`). |

Test mode has a lower rate limit than live mode.
