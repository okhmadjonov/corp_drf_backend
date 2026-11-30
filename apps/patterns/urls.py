from django.urls import path
from rest_framework.routers import SimpleRouter

from apps.patterns import views

router = SimpleRouter(trailing_slash=False)
router.register("admin/patterns", views.PatternViewSet, basename="admin-patterns")

files = views.FileViewSet.as_view({"post": "create"})
file = views.FileViewSet.as_view({"put": "update", "delete": "destroy"})

urlpatterns = [
    *router.urls,
    path("admin/patterns/<int:pattern_id>/files", files),
    path("admin/patterns/<int:pattern_id>/files/<int:pk>", file),
    path("admin/patterns/<int:pattern_id>/files/<int:file_id>/content", views.FileContentView.as_view()),
]
