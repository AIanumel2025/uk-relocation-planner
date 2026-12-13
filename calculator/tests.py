from decimal import Decimal
from django.test import TestCase
from .uk_tax import uk_income_tax # importing the income tax function
from .gross_up import gross_up # importing the gross up function
from .benefits import currency_convert_gbp, benefits_for_year, benefits # currency and benefits functions
from .swiss_tax import (
    social_security,
    prof_expenses,
    zurich_simple_tax,
    zurich_tax,
    federal_tax,
    hypothetical_tax,
    )
from .swiss_rates import (
    AHV_IV_EO_source,
    AHV_IV_EO,
    ALV_rate,
    ALV_cap,
    estv_figures_2026,
    prof_expense_zurc,
    insurance_deductions,
    estv_multipliers,
    prof_expenses_federal,
    prof_expenses_zurich,
    insurance_deduction_federal,
    insurance_deduction_zurich,
    zurich_tax_rates,
    federal_tariff,
    cantonal_multiplier,
    municipal_multiplier,
    )
from .uk_rates import (
    personal_allowance,
    taper_start,
    taper_rate,
    basic_limit,
    higher_limit,
    basic_rate_percentage,
    higher_rate_percentage,
    additional_rate_percentage
)
from .cost_tab import per_year, totals, build_cost_table
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_GET
from django.core.serializers.json import DjangoJSONEncoder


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


class SwissTaxTests(TestCase):
    def test_social_security(self):
        self.assertAlmostEqual(
            social_security(Decimal("148200")), # at the cap itself
            Decimal("9484.80"),
            places=2,
            )
        self.assertAlmostEqual(
            social_security(Decimal("170000")),
            Decimal("10640.20"),
            places=2,
            )
        self.assertAlmostEqual(
            social_security(Decimal("100000")),
            Decimal("6400"),
            places=2,
            )

    def test_prof_expenses(self):
        with self.assertRaises(ValueError):
            self.assertEqual(
                prof_expenses(Decimal("170000"), social_security(Decimal("170000")), prof_expenses_federal),
                Decimal("4000"),
            )

            self.assertEqual(
                prof_expenses(Decimal("170000"), social_security(Decimal("170000")), prof_expenses_zurich),
                Decimal("4000"),

                )

            self.assertEqual(
                prof_expenses(Decimal("100000"), social_security(Decimal("100000")), prof_expenses_federal),
                Decimal("2808"),
            )

            self.assertEqual(
                prof_expenses(Decimal("-100000"), social_security(Decimal("-100000")), prof_expenses_federal),
                "Gross income cannot be negative",
            )

    def test_zurich_simple_tax(self):
        with self.assertRaises(ValueError):
            self.assertEqual(
                zurich_simple_tax(Decimal("0")),
                Decimal("0"),
            )

            self.assertEqual(
                zurich_simple_tax(Decimal("7000")),
                Decimal("0"),
            )

            self.assertEqual(
                zurich_simple_tax(Decimal("150000")),
                Decimal("11125.00"),
            )

            self.assertEqual(
                zurich_simple_tax(Decimal("170000")),
                Decimal("13325.00"),
            )
            self.assertEqual(
                zurich_simple_tax(Decimal("-150000")),
                "taxable amount cannot be negative",
            )

    def test_zurich_tax(self):
        self.assertEqual(
                zurich_tax(Decimal("0")),
                (Decimal("0.0"), Decimal("0.0"), Decimal("0.0"), Decimal("0.0")),
            )
        self.assertEqual(
                zurich_tax(Decimal("150000")),
                (Decimal("23807.50"), Decimal("11125.00"), Decimal("10568.7500"), Decimal("13238.7500")),
            )
        self.assertEqual(
                zurich_tax(Decimal("170000")),
                (Decimal("28515.50"), Decimal("13325.00"), Decimal("12658.75"), Decimal("15856.75")),
            )

    def test_federal_tax(self):
        self.assertAlmostEqual(
                federal_tax(Decimal("0")),
                Decimal("0"),
                places = 2,
            )
        self.assertAlmostEqual(
                federal_tax(Decimal("150000")),
                Decimal("7075.55"),
                places = 2,
            )
        self.assertAlmostEqual(
                federal_tax(Decimal("152000")),
                Decimal("7295.55"),
                places = 2,
            )
        self.assertAlmostEqual(
                federal_tax(Decimal("50000")),
                Decimal("400.80"),
                places = 2,
            )
        self.assertAlmostEqual(
                federal_tax(Decimal("33200")),
                Decimal("138.60"),
                places = 2,
            )

    def test_hypothetical_tax(self):
        hypo = hypothetical_tax(Decimal("150000"), Decimal("20000"))
        self.assertAlmostEqual(
                hypo["gross_pay"],
                Decimal("170000"),
                places = 2,
                )
        self.assertAlmostEqual(
                hypo["social_security"],
                Decimal("10640.20"),
                places = 2,
                )
        self.assertAlmostEqual(
                hypo["prof_federal"],
                Decimal("4000"),
                places = 2,
                )
        self.assertAlmostEqual(
                hypo["prof_zurich"],
                Decimal("4000"),
                places = 2,
                )
        self.assertAlmostEqual(
                hypo["zurich_total"],
                Decimal("24386.54"),
                places = 2,
                )
        self.assertAlmostEqual(
                hypo["federal_total"],
                Decimal("7460.55"),
                places = 2,
                )
        self.assertAlmostEqual(
                hypo["zurich_taxable"],
                Decimal("152459.80"),
                places = 2,
                )
        self.assertAlmostEqual(
                hypo["federal_taxable"],
                Decimal("153559.80"),
                places = 2,
                )
        self.assertAlmostEqual(
                hypo["simple"],
                Decimal("11395.58"),
                places = 2,
                )
        self.assertAlmostEqual(
                hypo["cantonal"],
                Decimal("10825.80"),
                places = 2,
                )
        self.assertAlmostEqual(
                hypo["municipal"],
                Decimal("13560.74"),
                places = 2,
                )
        self.assertAlmostEqual(
                hypo["total"],
                Decimal("42487.29"),
                places = 2,
                )
class CostTabTests(TestCase):
    def test_per_year(self):
        cost_per_year = per_year(Decimal("150000"), Decimal("20000"), Decimal("1.10"), benefits, 1)
        self.assertAlmostEqual(
                cost_per_year["home_pay"],
                Decimal("154545.45"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["benefits"],
                Decimal("50545.45"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["exempt"],
                Decimal("8000"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["taxable_income"],
                Decimal("158466.10"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["net_home_pay"],
                Decimal("115920.65"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["taxable_benefits"],
                Decimal("42545.45"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["hypothetical_deductions"],
                Decimal("38624.81"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["uk_tax"],
                Decimal("104568.62"),
                places = 2,
                )
    def test_per_year2(self):
        cost_per_year = per_year(Decimal("150000"), Decimal("20000"), Decimal("1.10"), benefits, 2)
        self.assertAlmostEqual(
                cost_per_year["home_pay"],
                Decimal("154545.45"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["benefits"],
                Decimal("36000"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["exempt"],
                Decimal("0"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["taxable_income"],
                Decimal("151920.65"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["net_home_pay"],
                Decimal("115920.65"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["taxable_benefits"],
                Decimal("36000"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["hypothetical_deductions"],
                Decimal("38624.81"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["uk_tax"],
                Decimal("99213.25"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["gross_rounds"],
                Decimal("21"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["total_employer_cost"],
                Decimal("251133.90"),
                places = 2,
                )
        self.assertAlmostEqual(
                cost_per_year["multiple_home_pay"],
                Decimal("1.62"),
                places = 2,
                )
    def test_totals(self):
        result = totals([
            per_year(Decimal("150000"), Decimal("20000"), Decimal("1.10"), benefits, 1),
            per_year(Decimal("150000"), Decimal("20000"), Decimal("1.10"), benefits, 2),
            ])
        self.assertAlmostEqual(
                result["home_pay"],
                Decimal("309090.91"),
                places = 2,
                )
        self.assertAlmostEqual(
                result["benefits"],
                Decimal("86545.45"),
                places = 2,
                )
        self.assertAlmostEqual(
                result["exempt"],
                Decimal("8000"),
                places = 2,
                )
        self.assertAlmostEqual(
                result["taxable_income"],
                Decimal("310386.75"),
                places = 2,
                )
        self.assertAlmostEqual(
                result["net_home_pay"],
                Decimal("231841.30"),
                places = 2,
                )
        self.assertAlmostEqual(
                result["taxable_benefits"],
                Decimal("78545.45"),
                places = 2,
                )
        self.assertAlmostEqual(
                result["hypothetical_deductions"],
                Decimal("77249.61"),
                places = 2,
                )
        self.assertAlmostEqual(
                result["uk_tax"],
                Decimal("203781.88"),
                places = 2,
                )
        self.assertAlmostEqual(
                result["employer_charges"],
                Decimal("0"),
                places = 2,
                )
        self.assertAlmostEqual(
                result["total_employer_cost"],
                Decimal("522168.63"),
                places = 2,
                )
        self.assertAlmostEqual(
                result["multiple_home_pay"],
                Decimal("1.69"),
                places = 2,
                )
class CostTableTest(TestCase):
    def test_cost_table(self):
        table = build_cost_table(Decimal("150000"), Decimal("20000"), Decimal("1.10"), benefits, 2)
        self.assertAlmostEqual(
            table["total"]["total_employer_cost"],
            Decimal("522168.63"),
            places = 2
            )
        self.assertAlmostEqual(
            table["total"]["uk_tax"],
            Decimal("203781.88"),
            places = 2
        )
        self.assertAlmostEqual(
            table["total"]["multiple_home_pay"],
            Decimal("1.69"),
            places = 2
        )
        self.assertAlmostEqual(
            table["total"]["hypothetical_deductions"],
            Decimal("77249.61"),
            places = 2
        )
        self.assertEqual(
            len(table["yearly_results"]), # testing if yearly_results has 2 entries
            2,
        )
class CostTableViewTests(TestCase):
    def test_full(self):
        diction = {
            "base_salary": Decimal("150000"),
            "bonus": Decimal("20000"),
            "rate": Decimal("1.10"),
            "years": 2,
            }
        response = self.client.get("/api/cost-table/", diction)
        self.assertEqual(response.status_code, 200)
        body = response.json()

        self.assertAlmostEqual(
            Decimal(body["total"]["uk_tax"]),
            Decimal("203781.88"),
            places = 2
        )
        
        self.assertAlmostEqual(
            Decimal(body["total"]["total_employer_cost"]),
            Decimal("522168.63"),
            places = 2
        )
        self.assertAlmostEqual(
            Decimal(body["total"]["hypothetical_deductions"]),
            Decimal("77249.61"),
            places = 2
        )

    def test_year_higher(self):
        diction = {
            "base_salary": Decimal("150000"),
            "bonus": Decimal("20000"),
            "rate": Decimal("1.10"),
            "years": 3,
            }
        response = self.client.get("/api/cost-table/", diction)
        self.assertEqual(response.status_code, 400)
        body = response.json()["error"]
        
        self.assertIn(
            "cannot be more than 2",
            body,
        )

    def test_not_whole(self):
        diction = {
            "base_salary": Decimal("150000"),
            "bonus": Decimal("20000"),
            "rate": Decimal("1.10"),
            "years": 2.5, # changed
            }
        response = self.client.get("/api/cost-table/", diction)
        self.assertEqual(response.status_code, 400)
        body = response.json()["error"]
        
        self.assertIn(
            "whole number",
            body,
        )
    def test_missing(self):
        diction = { # bonus is removed this time
            "base_salary": Decimal("150000"),
            "rate": Decimal("1.10"),
            "years": 2,
            }
        response = self.client.get("/api/cost-table/", diction)
        self.assertEqual(response.status_code, 400)
        body = response.json()["error"]
        
        self.assertIn(
            "bonus is required",
            body,
        )

    def test_bonus_not_number(self):
        diction = {
            "base_salary": Decimal("150000"),
            "bonus": "anumel",
            "rate": Decimal("1.10"),
            "years": 2,
            }
        response = self.client.get("/api/cost-table/", diction)
        self.assertEqual(response.status_code, 400)
        body = response.json()["error"]
        
        self.assertIn(
            "must be a number",
            body,
        )

    def test_missing(self):
        diction = {}
        response = self.client.get("/api/cost-table/", diction)
        self.assertEqual(response.status_code, 400)
        body = response.json()["error"]
        
        self.assertIn(
            "base_salary is required",
            body,
        )

    def test_status(self):
        diction = {
            "base_salary": Decimal("150000"),
            "bonus": Decimal("20000"),
            "rate": Decimal("1.10"),
            "years": 2,
            }
        response = self.client.post("/api/cost-table/", diction) # sending a post
        self.assertEqual(response.status_code, 405)

    def test_zero_salary_and_bonus(self): # used to crash with DivisionByZero (500)
        diction = {
            "base_salary": "0",
            "bonus": "0",
            "rate": "1.10",
            "years": 1,
            }
        response = self.client.get("/api/cost-table/", diction)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], "base salary and bonus cannot both be 0")
