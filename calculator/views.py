from django.shortcuts import render
from .cost_tab import build_cost_table
from .benefits import benefits
from decimal import Decimal, ROUND_HALF_UP

from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_GET
from django.core.serializers.json import DjangoJSONEncoder

"""
We now build the Django view for the cost table. Its going to use the HTTP layer
for the cost table, by reading its inputs, calling the calculator
and will then return a JSON
"""

def error_response(message, status = 400):
    return JsonResponse({"error": message}, status = status)

def rounder(value, key = None): # to help us round all the figures
    if isinstance(value, dict):
        rounded = {}
        for k, v in value.items():
            rounded[k] = rounder(v, k)
        return rounded
    if isinstance(value, list):
        empty = []
        for item in value:
            empty.append(rounder(item, key))
        return empty
    if isinstance(value, Decimal):
        if key == "multiple_home_pay":
            dp = Decimal("0.0001")
        else:
            dp = Decimal("0.01")
        return value.quantize(dp, rounding = ROUND_HALF_UP)
    return value

@require_GET
def cost_table(request):
    fields = [
        "base_salary",
        "bonus",
        "rate",
        "years",
        ]

    values = {}
    for f in fields:
        if f not in request.GET or request.GET[f].strip() == "": # a missing/blank check
            return error_response(f"{f} is required")
        values[f] = request.GET[f].strip()

    try:
        years = int(values["years"])
    except ValueError:
        return error_response("years must be a whole number")

    # we call the build_cost_table() function and catch errors
    try:
        func_result = build_cost_table(
            base_salary = values["base_salary"],
            bonus = values["bonus"],
            rate = values["rate"],
            benefits = benefits,
            years = years,
            )
    except ValueError as exc:
        return error_response(str(exc)) # if the function raises a valueerror, str(exc) passes that error message to the 400 JSON payload

    rounded_result = rounder(func_result)
    
    return JsonResponse(rounded_result, status=200, encoder=DjangoJSONEncoder)

          

