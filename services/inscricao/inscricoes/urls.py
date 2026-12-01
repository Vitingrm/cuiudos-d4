from django.urls import path

from . import relatorios, views

urlpatterns = [
    path("eventos/", views.eventos),
    path("eventos/<int:pk>/", views.evento_detalhe),
    path("eventos/<int:pk>/inscricoes/", views.evento_inscricoes),
    path("inscricoes/", views.inscricoes),
    path("inscricoes/<uuid:pk>/", views.inscricao_detalhe),
    path("inscricoes/<uuid:pk>/cancelar/", views.inscricao_cancelar),
    path("inscricoes/<uuid:pk>/presenca/", views.inscricao_presenca),
    path("relatorios/", relatorios.relatorios),
]
