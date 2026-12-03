from django.conf import settings
from django.http import JsonResponse
from django.urls import include, path, re_path
from django.views.static import serve
from drf_spectacular.views import SpectacularJSONAPIView, SpectacularSwaggerView


def health(request):
    return JsonResponse({"status": "ok"})


def media(request, path: str):
    """Rasmlar ochiq (FastAPI'dagi StaticFiles kabi, DEBUG'dan qat'i nazar).
    Faqat MEDIA_ROOT (public/) beriladi; private/ dagi PDF'lar bu yerdan ko'rinmaydi."""
    return serve(request, path, document_root=settings.MEDIA_ROOT)


urlpatterns = [
    path("health", health),
    path("openapi.json", SpectacularJSONAPIView.as_view(), name="schema"),
    path("docs", SpectacularSwaggerView.as_view(url_name="schema")),

    path("auth/", include("apps.accounts.urls")),
    path("", include("apps.categories.urls")),     # /genders, /seasons, /tags
    path("", include("apps.catalog.urls")),        # /clothes, /patterns (sayt)
    path("", include("apps.favorites.urls")),      # /favorites
    path("", include("apps.downloads.urls")),      # /download-requests, /admin/download-requests
    path("", include("apps.clothes.urls")),        # /admin/clothes
    path("", include("apps.patterns.urls")),       # /admin/patterns
    path("", include("apps.uploads.urls")),        # /admin/uploads
    path("", include("apps.users.urls")),          # /admin/users

    re_path(r"^media/(?P<path>.*)$", media),
]
