"""Journal model and file rendering for the ERP's GL journal import.

Format (fictional, but structured like the real one):

    H<TAB>period(MM/YYYY)<TAB>control_total<TAB>line_count
    D<TAB>account<TAB>center<TAB>description<TAB>debit<TAB>credit
    ...

- Money uses Decimal, never float.
- Statistical accounts (999xxx) carry counts such as garment pieces. They are not money,
  so they are excluded from the debit/credit balance, but they *are* included in the
  header control total, as the ERP import expects.
- LF line endings.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
STATISTICAL_PREFIX = "999"


def money(value) -> Decimal:
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def is_statistical(account: str) -> bool:
    return account.startswith(STATISTICAL_PREFIX)


@dataclass(frozen=True)
class Line:
    account: str
    center: str
    description: str
    debit: Decimal = Decimal("0.00")
    credit: Decimal = Decimal("0.00")

    def render(self) -> str:
        return "\t".join(
            ["D", self.account, self.center, self.description, f"{self.debit:.2f}", f"{self.credit:.2f}"]
        )


def debit(account: str, center: str, description: str, amount) -> Line:
    return Line(account, center, description, debit=money(amount))


def credit(account: str, center: str, description: str, amount) -> Line:
    return Line(account, center, description, credit=money(amount))


def control_total(lines: list[Line]) -> Decimal:
    """Sum of debits on all lines, statistical lines included."""
    return sum((l.debit for l in lines), Decimal("0.00"))


def render(period: str, lines: list[Line]) -> str:
    header = "\t".join(["H", period, f"{control_total(lines):.2f}", str(len(lines))])
    return "\n".join([header] + [l.render() for l in lines]) + "\n"
