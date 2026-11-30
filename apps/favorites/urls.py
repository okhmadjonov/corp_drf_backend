from django.urls import path

from apps.favorites import views

urlpatterns = [
    path("favorites", views.FavoriteIdsView.as_view()),
    path("favorites/clothes", views.FavoriteClothesListView.as_view()),
    path("favorites/clothes/<int:clothes_id>", views.FavoriteClothesView.as_view()),
    path("favorites/patterns", views.FavoritePatternListView.as_view()),
    path("favorites/patterns/<int:pattern_id>", views.FavoritePatternView.as_view()),
]
