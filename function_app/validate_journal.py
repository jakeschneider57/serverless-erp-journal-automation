"""Validate a GL journal file before it goes to the ERP import.

Checks:
  1. Structure: one header line, then detail lines with exactly 6 tab-separated fields
  2. Line endings: LF only, file ends with a newline
  3. Balance: money debits == money credits (statistical 999xxx accounts excluded)
  4. Header control total and line count match the detail lines
  5. Amount fields are valid two-decimal numbers

Usage:  python validate_journal.py journal.txt   (exit code 0 = valid)
"""
from __future__ import annotations

import sys
from decimal import Decimal, InvalidOperation

from journal import is_statistical


def validate(text: str) -> list[str]:
    errors: list[str] = []
    if "\r" in text:
        errors.append("File contains CR characters; the import expects LF line endings.")
    if not text.endswith("\n"):
        errors.append("File does not end with a newline.")

    rows = text.replace("\r", "").rstrip("\n").split("\n")
    if not rows or not rows[0].startswith("H\t"):
        return errors + ["First line is not a header (H) line."]

    header = rows[0].split("\t")
    if len(header) != 4:
        return errors + [f"Header has {len(header)} fields, expected 4."]

    money_dr = money_cr = all_dr = Decimal("0.00")
    details = rows[1:]
    for n, row in enumerate(details, start=2):
        f = row.split("\t")
        if len(f) != 6 or f[0] != "D":
            errors.append(f"Line {n}: expected 6 fields starting with D, got {len(f)}.")
            continue
        try:
            dr, cr = Decimal(f[4]), Decimal(f[5])
        except InvalidOperation:
            errors.append(f"Line {n}: amount is not a number.")
            continue
        if dr.as_tuple().exponent != -2 or cr.as_tuple().exponent != -2:
            errors.append(f"Line {n}: amounts must have exactly two decimals.")
        all_dr += dr
        if not is_statistical(f[1]):
            money_dr += dr
            money_cr += cr

    if money_dr != money_cr:
        errors.append(f"Out of balance: debits {money_dr} != credits {money_cr} (diff {money_dr - money_cr}).")
    try:
        if Decimal(header[2]) != all_dr:
            errors.append(f"Header control total {header[2]} != sum of debits {all_dr}.")
    except InvalidOperation:
        errors.append("Header control total is not a number.")
    if header[3] != str(len(details)):
        errors.append(f"Header line count {header[3]} != {len(details)} detail lines.")
    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    with open(argv[1], "r", encoding="utf-8", newline="") as fh:
        errors = validate(fh.read())
    for e in errors:
        print("ERROR:", e)
    print("VALID" if not errors else f"{len(errors)} problem(s) found")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
