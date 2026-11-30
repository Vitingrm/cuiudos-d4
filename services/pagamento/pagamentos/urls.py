from django.urls import path

from . import views

urlpatterns = [
    path("pagamentos/", views.pagamentos),
    path("pagamentos/<uuid:pk>/", views.detalhe),
    path("pagamentos/referencia/<str:referencia>/estorno/", views.estornar),
]
