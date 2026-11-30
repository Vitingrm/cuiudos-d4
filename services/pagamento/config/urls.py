from django.http import JsonResponse
from django.urls import include, path


def health(request):
    return JsonResponse({"status": "ok", "servico": "pagamento"})


urlpatterns = [
    path("health/", health),
    path("api/", include("pagamentos.urls")),
]
