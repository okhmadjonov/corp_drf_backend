from django.urls import path

from apps.catalog import views

urlpatterns = [
    path("clothes", views.ClothesListView.as_view()),
    path("clothes/<str:slug>", views.ClothesDetailView.as_view()),
    path("patterns", views.PatternListView.as_view()),
    path("patterns/<str:slug>", views.PatternDetailView.as_view()),
]
