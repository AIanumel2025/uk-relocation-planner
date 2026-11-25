from django.urls import path
from . import views

urlpatterns = [ # defining a list with one path
    path("cost-table/", views.cost_table, name="cost_table"),
]
