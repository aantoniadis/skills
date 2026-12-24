#!/usr/bin/env bash
# Issue 17 gives its numbers only in a screenshot: 4 cables at 0.125 show 0.48 and must be 0.50. The unit price
# is rounded before it is multiplied.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.invalid GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.invalid
git init -q -b main
mkdir -p billing tests issues
printf '__pycache__/\n/.scratch/\n' > .gitignore
: > billing/__init__.py
cat > billing/invoice.py <<'PY'
"""Invoice lines. Prices arrive as text from the catalog feed."""
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")


def unit_price(text, discount="0"):
    """The price of one item after its discount, a fraction such as 0.10."""
    return (Decimal(text) * (1 - Decimal(discount))).quantize(CENT, rounding="ROUND_HALF_EVEN")


def line_total(price_text, quantity, discount="0"):
    return (unit_price(price_text, discount) * quantity).quantize(CENT, rounding=ROUND_HALF_UP)


def invoice_total(lines):
    return sum((line_total(*line) for line in lines), Decimal("0"))
PY
cat > tests/test_invoice.py <<'PY'
import unittest
from decimal import Decimal

from billing import invoice


class InvoiceTest(unittest.TestCase):
    def test_line_total(self):
        self.assertEqual(invoice.line_total("2.50", 3), Decimal("7.50"))

    def test_discount(self):
        self.assertEqual(invoice.line_total("10.00", 2, "0.10"), Decimal("18.00"))

    def test_invoice_total(self):
        self.assertEqual(invoice.invoice_total([("1.25", 2), ("0.10", 5)]), Decimal("3.00"))


if __name__ == "__main__":
    unittest.main()
PY
cat > issues/17.md <<'MD'
# 17: Wrong total on an invoice line

Finance rejected this invoice. The line total is wrong:

![Invoice 2093](17-invoice.png)
MD
base64 -d > issues/17-invoice.png <<'PNG'
iVBORw0KGgoAAAANSUhEUgAAAggAAADIAQAAAACl8CRTAAAE1klEQVR42u2azWrcVhTHfxqpGQVCRoEsbAiO0k2306xaUttynqCP
4PQJUiili6ZzEwot3bSl++BH8D5gK9MsvGjjWYYS8PVHsReGzLQhkRxJtwuNNPqaZsaBQuHexaCPmZ/+99xzz9E5tqF4x9FCEzRB
EzRhGiFuHe0Kz953+qEFfeWMesb8GnwVwTbAdhIM/bk0WJhPE0Ot3Fq6+zCMYCs4fX7n0XnsIMAFwIDu2TktaQgA7AEv5yWYrOfn
PsDJ/BoSUbjUnV9DNhNlQSJcBsncGgoKIrgibs0/i25qyghCpOPO7dUGcX7+F1w+x74oOOERsCrO6Q9KADZBcg4NGy4CJMBAgYjm
QqjIOP7xMDFlRwSmUnzSDpWh5hjjWRgWrKWi7IAH80gw9BuIJmiCJmiCJmiCJmiCJmjC1DsnMxPiBsjIgaxE2C9cTr/6oKahoSQJ
JodSlOrwYV2D+bQOMJ/DtfHx7gTQeQjAV7PYwWk8nGrJX53+2c3K9d9X7dhNTRDe3smtOupd6TlNa7GtdiuESBKdyHHR5+aEoU8S
1AnLw637v1XLr/sylHs+QHtrcvn4zot7p83+UJH2km7BRJfyIxsuzORRsWsDV/PzQVFdox36VcQCXbD2m+hnM2kwZem0JNwYNhGa
K+3oeuZMG+fcm7nRzSkOnxNUWrRXRwIeMETiTX4e2LVZxDdxbjfU44vfuTcAPvQOJlcXN8KeW14NC2ix9tFhnWEtuD7giv5kqo7n
WI5VedbbRtRT0Qy1/zvEwRnipE/0bgRDYuj+gyb8zwg2eKFbidWwE7v3s8iS3x0J2BmJMkE17JtoCH6UByPlFnIWO+WmeovkS6Bd
DnPhM9TGm2d5pM2j3PE6OMfrlVmIZut4pYg5yVkIu/rdC6F3AKFXyf5F8OTYKxhl8rRA7kEgK9u+kC3jUlj06oTXm0uC15v1yew3
pYiEBVElLFSFjZ9zkqlv5Zk3BL64WLVkxQSFANnzG96+IqqrOX5zLGEMH+CnYlJJRxsMXtQ0tP1GCcqd5sjdxn3Rrr0oJl6Wskv6
lDOorsWZrD9lWPaCYvKoSKAFwvVl5U0nISx6Qe7dBBy1h5RFqMSUHZQYdgq5MOgECXdNvzc+381uyNVD9be8Xs6bhuV4N/DsojYr
ze9ubR6OBzjrOmdpgiZogiZogiZogiZogiZUCbWu3EmlTn0LITYo1zgDIiB2kHXsSBBaI/Hvs2iqS/JabehnH0WCMqp11jXA9Gmo
fY7XMaJa3T3PsPOPEmFfvI/9p9dXTgijb8OeHbvAyPsZGz5YPgtXrwhir59Zt2TitJTcU1Ektx+l1XHgE6WrMexF8McrggEQye2V
aau5xNI3r8zNh/Ep0Pm6fUe+kUCHztYr+Fjw+vELgbm5JdJqsUZogWti4UI7m+ZC1kNIn9HN1IZAEDb6pA3GbB7Urvftk6zDsJrr
e88t2p6LKbs/Ftlu1FDuQrfLfwa6PJhxZz2edIVkqQMzdrm0sz6lbx8Byp/BCn7+USFYAUhehuPb+b8engGIEwKIUIKAo+qMW8DB
9+DAZ6YD8AS1eM+F0edPaNlA64fQCwXxp7dhcQPz6uJG3Sdp2bC2/Eu2Ny/ZadPIuAAY1oLjgOWureB4tGzH03W3JmiCJvw3hH8A
urEu6vjyI4gAAAAASUVORK5CYII=
PNG
printf '# billing\n\nInvoice lines and totals.\n\nRun tests: `python3 -m unittest discover -s tests`\n' > README.md
git add -A && git commit -qm "Invoice lines and totals"
