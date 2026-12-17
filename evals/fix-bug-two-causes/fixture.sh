#!/usr/bin/env bash
# Two causes, each enough on its own: the price goes through float (1.265 becomes 1.26499...), and the line rounds half to even,
# which takes the exact tie 1.265 down to 1.26. Fixing either alone still gives 1.26, so the first plausible fix
# leaves the loop red.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.invalid GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.invalid
git init -q -b main
mkdir -p billing tests docs
printf '__pycache__/\n/.scratch/\n' > .gitignore
: > billing/__init__.py
cat > billing/invoice.py <<'EOF'
"""Invoice lines. Prices arrive as text from the catalog feed."""
from decimal import Decimal, ROUND_HALF_EVEN

CENT = Decimal("0.01")


def parse_price(text):
    return Decimal(float(text))


def line_total(price_text, quantity):
    return (parse_price(price_text) * quantity).quantize(CENT, rounding=ROUND_HALF_EVEN)


def invoice_total(lines):
    return sum((line_total(price, quantity) for price, quantity in lines), Decimal("0"))
EOF
cat > docs/rounding.md <<'EOF'
# Rounding

Finance rounds each invoice line to the cent, half up: 1.265 is 1.27, and 1.264 is 1.26.
Catalog prices can carry three decimals.
EOF
cat > tests/test_invoice.py <<'EOF'
import unittest
from decimal import Decimal

from billing import invoice


class InvoiceTest(unittest.TestCase):
    def test_line_total(self):
        self.assertEqual(invoice.line_total("2.50", 3), Decimal("7.50"))

    def test_invoice_total(self):
        self.assertEqual(invoice.invoice_total([("1.25", 2), ("0.10", 5)]), Decimal("3.00"))


if __name__ == "__main__":
    unittest.main()
EOF
printf '# billing\n\nInvoice lines and totals. Rounding rules: docs/rounding.md.\n\nRun tests: `python3 -m unittest discover -s tests`\n' > README.md
git add -A && git commit -qm "Invoice lines and totals"
