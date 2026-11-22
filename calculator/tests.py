from decimal import Decimal
from django.test import TestCase
from .uk_tax import uk_income_tax # importing the income tax function
from .gross_up import gross_up # importing the gross up function

class UKIncomeTaxTests(TestCase):
    def test_basic_rate(self):
        self.assertEqual(uk_income_tax(Decimal("20000")), Decimal("1486"))

    def test_on_allowance(self):
        self.assertEqual(uk_income_tax(Decimal("12570")), Decimal("0"))

    def test_60k(self):
        self.assertEqual(uk_income_tax(Decimal("60000")), Decimal("11432"))

    def test_higher_rate(self):
        self.assertEqual(uk_income_tax(Decimal("50000")), Decimal("7486"))

    def test_allowance_eroded(self):
        self.assertEqual(uk_income_tax(Decimal("125140")), Decimal("42516"))

    def test_additional_rate(self):
        self.assertEqual(uk_income_tax(Decimal("150000")), Decimal("53703"))

    def test_invalid(self):
        self.assertEqual(uk_income_tax(Decimal("-200000")), Decimal("0"))

    def test_gross_up(self):
        tax, rounds = gross_up(Decimal("20000"))
        self.assertAlmostEqual(tax, Decimal("1857.50"), places = 2)
        
