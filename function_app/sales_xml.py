"""Point-of-sale daily sales XML -> GL sales journal.

Input (fictional sample in sample_data/DailySales_20260716.xml):

    <DailySales>
      <Location code="S01" name="Main St" >
        <Sales>…</Sales> <Merchandise>…</Merchandise> <Coupons>…</Coupons> <Discounts>…</Discounts>
        <Upcharges>…</Upcharges> <EnviroFee>…</EnviroFee> <Tax>…</Tax> <Voids>…</Voids>
        <Pieces>…</Pieces> <Tendered>…</Tendered>
      </Location>
      …
    </DailySales>

The posting date exists only in the file name (DailySales_YYYYMMDD.xml).

Key rules (each one fixed a production bug, see docs/troubleshooting-log.md):
- Voids are exported as positive numbers that are ALREADY netted out of Sales.
  They are informational and must not be posted (posting them double-counts and
  unbalances the journal by exactly 2x voids).
- Coupons + Discounts post as one line, and Upcharges + EnviroFee post as one line.
- Route locations post receivables to their own route center.
- Unmapped locations are skipped with a warning; there is no catch-all.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from decimal import Decimal

from journal import Line, credit, debit, money, render
from mappings import ACCOUNTS, LOCATIONS

DATE_IN_NAME = re.compile(r"(\d{8})")
ROUTE_DAY_SUFFIX = re.compile(r"\s*-\s*(MON|TUE|WED|THU|FRI|SAT)$", re.IGNORECASE)


class ConversionError(ValueError):
    """Input that cannot be converted at all (returned to the flow as HTTP 400)."""


def date_from_filename(file_name: str) -> str:
    m = DATE_IN_NAME.search(file_name or "")
    if not m:
        raise ConversionError(f"No YYYYMMDD date found in file name '{file_name}'.")
    return m.group(1)


def _amount(node: ET.Element, tag: str) -> Decimal:
    el = node.find(tag)
    return money(el.text.strip()) if el is not None and el.text and el.text.strip() else Decimal("0.00")


def convert(xml_bytes: bytes, file_name: str) -> tuple[str, str, list[str]]:
    """Returns (journal_text, output_file_name, warnings)."""
    ymd = date_from_filename(file_name)
    period = f"{ymd[4:6]}/{ymd[0:4]}"

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise ConversionError(f"File is not valid XML: {exc}") from exc

    lines: list[Line] = []
    warnings: list[str] = []
    a = ACCOUNTS

    for loc in root.findall("Location"):
        code = (loc.get("code") or "").strip()
        if code not in LOCATIONS:
            warnings.append(f"Unmapped location '{code}' skipped.")
            continue
        center, kind = LOCATIONS[code]
        name = ROUTE_DAY_SUFFIX.sub("", (loc.get("name") or code).strip())

        sales = _amount(loc, "Sales")               # already net of voids
        merch = _amount(loc, "Merchandise")
        coup_disc = _amount(loc, "Coupons") + _amount(loc, "Discounts")
        up_env = _amount(loc, "Upcharges") + _amount(loc, "EnviroFee")
        tax = _amount(loc, "Tax")
        tendered = _amount(loc, "Tendered")
        pieces = _amount(loc, "Pieces")
        # Voids intentionally NOT posted: see module docstring.

        receivable_account = a["route_ar"] if kind == "route" else a["cash_clearing"]
        candidates = [
            debit(receivable_account, center, f"{name} tendered", tendered),
            debit(a["coupons_discounts"], center, f"{name} coupons/discounts", coup_disc),
            credit(a["sales"], center, f"{name} sales", sales),
            credit(a["merchandise"], center, f"{name} merchandise", merch),
            credit(a["upcharges_enviro"], center, f"{name} upcharges/enviro", up_env),
            credit(a["sales_tax"], center, f"{name} sales tax", tax),
            debit(a["pieces"], center, f"{name} pieces", pieces),
        ]
        lines.extend(l for l in candidates if l.debit or l.credit)

    if not lines:
        warnings.append("No lines converted. Check the file format.")

    return render(period, lines), f"Sales_{ymd}_journal.txt", warnings
