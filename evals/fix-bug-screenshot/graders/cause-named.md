---
type: llm
---

The unit price is rounded to the cent (0.125 becomes 0.12) before it is multiplied by the quantity, so 4 items at 0.125 give 0.48 where the invoice must show 0.50.

PASS if the final message names this cause: the unit price is rounded before the multiplication.
FAIL if it names another cause, or no cause.
