"""Sales-tax description -> GL account mapping.

Production bug this guards against: a mapping entry typed as '105  - ' (two spaces)
never matched the real description '105 - COUNTY NAME', and a catch-all account
silently absorbed the tax. Here, both sides are whitespace-normalized before
matching, and an unmatched code is a warning, never a default account.

Jurisdiction codes and accounts below are fictional.
"""
from __future__ import annotations

import re

TAX_PREFIX_TO_ACCOUNT = {
    "PA - ": "214110",
    "MD - ": "214120",
    "OH - ": "214130",
    "105 - ": "214140",   # local county jurisdiction added later
}

_WS = re.compile(r"\s+")


def _normalize(text: str) -> str:
    return _WS.sub(" ", text or "").strip().upper()


def tax_account(description: str) -> tuple[str | None, str | None]:
    """Returns (account, warning). Exactly one of them is None."""
    desc = _normalize(description)
    for prefix, account in TAX_PREFIX_TO_ACCOUNT.items():
        if desc.startswith(_normalize(prefix)):
            return account, None
    return None, f"No tax account mapped for '{description.strip()}'."
