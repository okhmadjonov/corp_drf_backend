from django.urls import path
from rest_framework.routers import SimpleRouter

from apps.clothes import views

router = SimpleRouter(trailing_slash=False)
router.register("admin/clothes", views.ClothesViewSet, basename="admin-clothes")

variants = views.VariantViewSet.as_view({"post": "create"})
variant = views.VariantViewSet.as_view({"put": "update", "delete": "destroy"})
images = views.ImageViewSet.as_view({"post": "create"})
image = views.ImageViewSet.as_view({"put": "update", "delete": "destroy"})

urlpatterns = [
    *router.urls,
    path("admin/clothes/<int:clothes_id>/variants", variants),
    path("admin/clothes/<int:clothes_id>/variants/<int:pk>", variant),
    path("admin/clothes/<int:clothes_id>/images", images),
    path("admin/clothes/<int:clothes_id>/images/<int:pk>", image),
]
