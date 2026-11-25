from django.test import TestCase
from decimal import Decimal
from .costs import skills_charge_total, totals_from_lines, immigration_costs
from .data import (
    visa_fee_3yrs,
    visa_fee_over_3yrs,
    health_surcharge_yr,
    savings_requirement,
    sponsor_licence_small,
    sponsor_licence_large,
    cos,
    skills_charge_small_first_12m,
    skills_charge_small_extra_6m,
    skills_charge_large_first_12m,
    skills_charge_large_extra_6m,
)


class SkillsChargeTotalTests(TestCase):
    def test_skills_charge_total(self):
        self.assertEqual(
            skills_charge_total(12, "small"),
            Decimal("480"),
            )
        self.assertEqual(
            skills_charge_total(15, "small"),
            Decimal("720"),
            )
        self.assertEqual(
            skills_charge_total(40, "small"),
            Decimal("1680"),
            )
        self.assertEqual(
            skills_charge_total(12, "large"),
            Decimal("1320"),
            )

class TotalsFromLinesTests(TestCase):
    def test_totals_from_lines(self):
        lines = [
            {"payer": "employee", "amount": Decimal("100")},
            {"payer": "employee", "amount": Decimal("50")},
            {"payer": "employer", "amount": Decimal("200")},
        ]
        result = totals_from_lines(lines)
        self.assertEqual(
            result["employee"],
            Decimal("150"),
            )
        self.assertEqual(
            result["employer"],
            Decimal("200"),
            )
        self.assertEqual(
            result["total"],
            Decimal("350"),
            )
        lines = [] # for empty lists
        result = totals_from_lines(lines)
        self.assertEqual(
            result["employee"],
            Decimal("0"),
            )
        result = totals_from_lines(lines)
        self.assertEqual(
            result["employer"],
            Decimal("0"),
            )
        result = totals_from_lines(lines)
        self.assertEqual(
            result["total"],
            Decimal("0"),
            )
class ImmigrationCostsTests(TestCase):
    def test_immigration_costs(self):
        cost_results = immigration_costs(24, "small",True)
        self.assertEqual(
            cost_results["totals"]["employee"],
            Decimal("2889"),
            )
        self.assertEqual(
            cost_results["totals"]["employer"],
            Decimal("2096"),
            )
        self.assertEqual(
            cost_results["totals"]["total"],
            Decimal("4985"),
            )
    
