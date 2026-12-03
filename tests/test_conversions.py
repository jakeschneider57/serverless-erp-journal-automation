import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "function_app"))

import sales_xml  # noqa: E402
from tax_mapping import tax_account  # noqa: E402
from validate_journal import validate  # noqa: E402

SAMPLE = os.path.join(ROOT, "sample_data", "DailySales_20260716.xml")


def load_sample():
    with open(SAMPLE, "rb") as fh:
        return fh.read()


class SalesXmlTests(unittest.TestCase):
    def setUp(self):
        self.text, self.name, self.warnings = sales_xml.convert(load_sample(), "DailySales_20260716.xml")
        self.rows = self.text.rstrip("\n").split("\n")

    def test_output_passes_validation_and_balances(self):
        self.assertEqual(validate(self.text), [])

    def test_date_comes_from_file_name(self):
        self.assertEqual(self.name, "Sales_20260716_journal.txt")
        self.assertTrue(self.rows[0].startswith("H\t07/2026\t"))

    def test_voids_are_not_posted(self):
        self.assertNotIn("void", self.text.lower())
        self.assertNotIn("54.45", self.text)

    def test_unmapped_location_warns_instead_of_catch_all(self):
        self.assertEqual(self.warnings, ["Unmapped location 'S99' skipped."])
        self.assertNotIn("New Location", self.text)

    def test_combined_lines(self):
        self.assertIn("Main Street coupons/discounts\t35.25\t0.00", self.text)
        self.assertIn("Main Street upcharges/enviro\t0.00\t42.75", self.text)

    def test_route_posts_ar_to_route_center_and_strips_day_suffix(self):
        self.assertIn("D\t120100\t2020100\tRoute 10 tendered\t683.66\t0.00", self.text)
        self.assertNotIn("TUE", self.text)

    def test_lf_line_endings(self):
        self.assertNotIn("\r", self.text)

    def test_missing_date_is_a_conversion_error(self):
        with self.assertRaises(sales_xml.ConversionError):
            sales_xml.convert(load_sample(), "DailySales.xml")

    def test_double_counting_voids_would_unbalance(self):
        """Reproduces the original production bug: subtracting voids again unbalances by 2x voids."""
        bad = self.text.replace("Main Street sales\t0.00\t1200.00", "Main Street sales\t0.00\t1145.55")
        errors = validate(bad)
        self.assertTrue(any("Out of balance" in e for e in errors))


class TaxMappingTests(unittest.TestCase):
    def test_extra_whitespace_still_matches(self):
        self.assertEqual(tax_account("105  -  COUNTY NAME")[0], "214140")
        self.assertEqual(tax_account("105 - COUNTY NAME")[0], "214140")

    def test_unknown_code_warns(self):
        account, warning = tax_account("202 - OTHER COUNTY")
        self.assertIsNone(account)
        self.assertIn("No tax account mapped", warning)


class ValidatorTests(unittest.TestCase):
    GOOD = "H\t07/2026\t10.00\t2\nD\t110100\t1\tcash\t10.00\t0.00\nD\t410100\t1\tsales\t0.00\t10.00\n"

    def test_good_file(self):
        self.assertEqual(validate(self.GOOD), [])

    def test_crlf_rejected(self):
        self.assertTrue(any("LF" in e for e in validate(self.GOOD.replace("\n", "\r\n"))))

    def test_statistical_accounts_excluded_from_balance_but_in_control_total(self):
        text = (
            "H\t07/2026\t310.00\t3\n"
            "D\t110100\t1\tcash\t10.00\t0.00\n"
            "D\t410100\t1\tsales\t0.00\t10.00\n"
            "D\t999100\t1\tpieces\t300.00\t0.00\n"
        )
        self.assertEqual(validate(text), [])

    def test_wrong_control_total(self):
        self.assertTrue(any("control total" in e for e in validate(self.GOOD.replace("\t10.00\t2", "\t99.00\t2"))))


if __name__ == "__main__":
    unittest.main()
