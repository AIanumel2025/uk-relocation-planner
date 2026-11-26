from django.urls import path
from . import views

urlpatterns = [ # defining a list with one path
    path("immigration-table/", views.immigration_table, name="immigration_table"),
]
