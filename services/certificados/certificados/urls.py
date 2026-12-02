from django.urls import path

from . import views

urlpatterns = [
    path("certificados/", views.emitir),
    path("certificados/<str:codigo>/", views.validar),
    path("certificados/<str:codigo>/imprimir/", views.imprimir),
]
