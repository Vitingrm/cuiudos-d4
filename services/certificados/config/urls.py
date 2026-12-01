from django.http import JsonResponse
from django.urls import include, path


def health(request):
    return JsonResponse({"status": "ok", "servico": "certificados"})


urlpatterns = [
    path("health/", health),
    path("api/", include("certificados.urls")),
]
