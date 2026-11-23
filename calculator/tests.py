from decimal import Decimal
from django.test import TestCase
from .uk_tax import uk_income_tax # importing the income tax function
from .gross_up import gross_up # importing the gross up function
from .benefits import currency_convert_gbp, benefits_for_year, benefits # currency and benefits functions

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

class CurrencyConvertTests(TestCase):
    def test_to_gbp(self):
        self.assertAlmostEqual(
            currency_convert_gbp(Decimal("5000"), "CHF", Decimal("1.10")),
            Decimal("4545.45"),
            places = 2,
            )
    def test_maintain_gbp(self):
        self.assertEqual(
            currency_convert_gbp(Decimal("8000"), "GBP", Decimal("1.10")),
            Decimal("8000"),
            )
    def test_check_currency(self):
        with self.assertRaises(ValueError):
            self.assertEqual(
            currency_convert_gbp(Decimal("8000"), "EUR", Decimal("1.10")),
            "EUR not supported",
            )
    def test_benefits_yearly(self):
        total_cost, total_benefits_taxable, exempt = benefits_for_year(benefits, 1, Decimal("1.10"))
        self.assertAlmostEqual(total_cost, Decimal("50545.45"), places = 2)
        self.assertAlmostEqual(total_benefits_taxable, Decimal("42545.45"), places = 2)
        self.assertAlmostEqual(exempt, Decimal("8000"), places = 2)

    def test_benefits_2year(self):
        total_cost, total_benefits_taxable, exempt = benefits_for_year(benefits, 2, Decimal("1.10"))
        self.assertAlmostEqual(total_cost, Decimal("36000"), places = 2)
        self.assertAlmostEqual(total_benefits_taxable, Decimal("36000"), places = 2)
        self.assertAlmostEqual(exempt, Decimal("0"), places = 2)

                                    
