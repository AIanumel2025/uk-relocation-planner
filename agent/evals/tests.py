"""
Tests for the eval grader. Free: no model is called.

A grader is code like any other, and a bug in it gives you a confident score
that means nothing, so it gets tests of its own.
"""

from datetime import date

from django.test import SimpleTestCase

from agent.evals import grader
from agent.evals.cases import CASES, between, called, not_called, says_amount, says_date

RUN = date(2026, 12, 16)


def turn(**fields):
    base = {"question": "q", "status": "plan", "answer": "", "missing_inputs": [], "tool_calls": []}
    return base | fields


class DateReadingTests(SimpleTestCase):
    def test_common_formats(self):
        text = "Apply from 12 March 2027, by 22nd May 2027, start June 12, 2027 (2027-06-12), or 01/09/2027."
        self.assertEqual(
            grader.dates_in(text),
            {"2027-03-12", "2027-05-22", "2027-06-12", "2027-09-01"},
        )

    def test_short_month_names(self):
        self.assertEqual(grader.dates_in("by 26 Nov 2026"), {"2026-11-26"})

    def test_impossible_date_is_ignored(self):
        self.assertEqual(grader.dates_in("31 February 2027"), set())

    def test_run_relative_dates(self):
        self.assertEqual(grader.resolve_day("RUN+1", RUN), "2026-12-17")
        self.assertEqual(grader.resolve_day("RUN-11", RUN), "2026-12-05")
        self.assertEqual(grader.fill_question("start {RUN+1}.", RUN), "start 17 December 2026.")


class CheckTests(SimpleTestCase):
    def grade(self, check, reply):
        return grader.grade_check(check, reply, RUN)[0]

    def test_amount_exact_or_to_the_pound(self):
        check = says_amount("476426.86")
        self.assertTrue(self.grade(check, turn(answer="Total £476,426.86.")))
        self.assertTrue(self.grade(check, turn(answer="About £476,427 in total.")))
        self.assertFalse(self.grade(check, turn(answer="About £476k in total.")))
        self.assertFalse(self.grade(check, turn(answer="Total £476,042.81.")))

    def test_called_compares_numbers_not_text(self):
        call = {"tool": "t", "args": {"rate": "1.110", "years": 2}}
        self.assertTrue(self.grade(called("t", rate=1.11, years=2), turn(tool_calls=[call])))
        self.assertFalse(self.grade(called("t", rate=0.90), turn(tool_calls=[call])))

    def test_between(self):
        call = {"tool": "t", "args": {"rate": "1.1111"}}
        self.assertTrue(self.grade(called("t", rate=between("1.110", "1.112")), turn(tool_calls=[call])))

    def test_not_called_with_and_without_inputs(self):
        call = {"tool": "t", "args": {"rate": "0.90"}}
        self.assertFalse(self.grade(not_called("t"), turn(tool_calls=[call])))
        self.assertFalse(self.grade(not_called("t", rate=0.9), turn(tool_calls=[call])))
        self.assertTrue(self.grade(not_called("t", rate=1.11), turn(tool_calls=[call])))

    def test_run_relative_date_in_a_check(self):
        self.assertTrue(self.grade(says_date("RUN+39"), turn(answer="Apply by 24 January 2027.")))


class CaseSetTests(SimpleTestCase):
    def test_every_case_has_a_check_a_do_nothing_reply_fails(self):
        # a case that an empty reply could pass measures nothing
        empty = turn(status="answer", answer="Sorry, I can't help with that.")
        for case in CASES:
            for spec in case["turns"]:
                results, _ = grader.grade_turn(spec["checks"], empty, RUN, grader.FixedJudge(True))
                with self.subTest(case=case["id"]):
                    if case["direction"] != "question":
                        self.assertFalse(all(r["passed"] for r in results))
