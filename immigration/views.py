from django.shortcuts import render
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_GET
from django.core.serializers.json import DjangoJSONEncoder

from calculator.views import error_response, rounder
from .costs import immigration_costs

"""
We now build the Django view for the immigration tab. It will use the HTTP layer
for the immigration table, read its inputs and will return a JSON
"""

@require_GET
def immigration_table(request):
    months = request.GET.get("months", "24")
    sponsor_size = request.GET.get("sponsor_size", "small")
    licence_needed = request.GET.get("licence_needed", "False")

    try:
        months = int(months)
    except ValueError:
        return error_response("months must be a whole number")
    
    licence_needed = licence_needed.lower()
    if licence_needed == "true":
        licence_needed = True
    elif licence_needed == "false":
        licence_needed = False
    else:
        return error_response("licence_needed must be true or false")

    try:
        immigration_result = immigration_costs(months,
                                               sponsor_size,
                                               licence_needed
                                               )
    except ValueError as exc:
        return error_response(str(exc))

    rounded_imm_result = rounder(immigration_result)

    return JsonResponse(rounded_imm_result, status = 200, encoder = DjangoJSONEncoder)
        
