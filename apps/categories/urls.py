from rest_framework.routers import SimpleRouter

from apps.categories import views

# trailing_slash=False: /genders, /genders/1 (FastAPI'dagidek, oxirida "/" yo'q)
router = SimpleRouter(trailing_slash=False)
router.register("genders", views.GenderViewSet, basename="genders")
router.register("seasons", views.SeasonViewSet, basename="seasons")
router.register("tags", views.TagViewSet, basename="tags")

urlpatterns = router.urls
