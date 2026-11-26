from django.test import TestCase
from decimal import Decimal
from .costs import skills_charge_total, totals_from_lines, immigration_costs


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
    def test_totals_empty_list(self):
        lines = [] # for empty lists
        result = totals_from_lines(lines)

        self.assertEqual(
            result["employee"],
            Decimal("0"),
            )
    def test_invalid_unknown_payer(self):
        lines = [{"payer": "someone else",
                  "amount": Decimal("100")
                  }
            ]
        with self.assertRaises(ValueError):
            totals_from_lines(lines)
            
class ImmigrationCostsTests(TestCase):
    def test_24_months_licence(self):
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
    def test_24_months_nolicence(self):
        cost_results = immigration_costs(24, "large",False)
        self.assertEqual(
            cost_results["totals"]["employee"],
            Decimal("2889"),
            )
        self.assertEqual(
            cost_results["totals"]["employer"],
            Decimal("3165"),
            )
        self.assertEqual(
            cost_results["totals"]["total"],
            Decimal("6054"),
            )
    def test_boundary(self):
        result_36 = immigration_costs(36, "small",True)
        result_37 = immigration_costs(37, "small",True)

        self.assertEqual(
            result_36["lines"][0]["amount"],
            Decimal("819"),
            )
        self.assertEqual(
            result_37["lines"][0]["amount"],
            Decimal("1618"),
            )
        self.assertEqual(
            result_36["lines"][1]["amount"],
            Decimal("3105"), # surcharge for 3 years
            )
        self.assertEqual(
            result_37["lines"][1]["amount"],
            Decimal("4140"), # surcharge for 4 years
            )
    def test_invalid_months(self):
        with self.assertRaises(ValueError):
            immigration_costs(0, "small", True)

    def test_invalid_mnths_over60(self):
        with self.assertRaises(ValueError):
            immigration_costs(61, "small", True)

    def test_invalid_sponsor_size(self):
        with self.assertRaises(ValueError):
            immigration_costs(24, "other",True)

class ImmigrationViewTests(TestCase):
    def test_full(self):
        diction = {
            "months": 24,
            "sponsor_size": "small",
            "licence_needed": "false",
            }
        response_imm = self.client.get("/api/immigration-table/", diction)
        self.assertEqual(response_imm.status_code, 200)
        body = response_imm.json()

        self.assertEqual(
            Decimal(body["totals"]["employee"]),
            Decimal("2889"),
        )
        self.assertEqual(
            Decimal(body["totals"]["employer"]),
            Decimal("1485"),
        )
        self.assertEqual(
            Decimal(body["totals"]["total"]),
            Decimal("4374"),
        )
        self.assertEqual( # check the line count
            len(body["lines"]),
            4,
        )
        
    def test_error_months_not_number(self):
        response_imm = self.client.get("/api/immigration-table/",
                                           {"months": "abc"},
                                           )
        self.assertEqual(response_imm.status_code, 400)
        self.assertIn("whole number", response_imm.json()["error"])

    def test_post_not_allowed(self):
        response = self.client.post("/api/immigration-table/")
        self.assertEqual(response.status_code, 405)
        
    
