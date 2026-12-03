"""Fictional mapping tables. The production tables are client data and are not published.

Rule learned the hard way: there is NO catch-all account or default center here.
Anything unmapped is reported as a warning instead of silently mis-posting.
"""

# location code -> (cost center, kind)
LOCATIONS = {
    "S01": ("1010100", "store"),
    "S02": ("1010200", "store"),
    "S03": ("1010300", "store"),
    "R10": ("2020100", "route"),   # delivery route: AR posts to the route's own center
    "R11": ("2020200", "route"),
}

ACCOUNTS = {
    "cash_clearing": "110100",
    "route_ar": "120100",
    "coupons_discounts": "410900",
    "sales": "410100",
    "merchandise": "410500",
    "upcharges_enviro": "410700",
    "sales_tax": "215000",
    "pieces": "999100",            # statistical: garment piece count, not money
}
