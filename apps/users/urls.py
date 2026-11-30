from rest_framework.routers import SimpleRouter

from apps.users import views

router = SimpleRouter(trailing_slash=False)
router.register("admin/users", views.UserViewSet, basename="admin-users")

urlpatterns = router.urls
