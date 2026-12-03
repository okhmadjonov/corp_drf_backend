from django.urls import path

from apps.downloads import views

urlpatterns = [
    path("download-requests", views.MyRequestsView.as_view()),
    path("download-requests/<int:pk>/files/<int:file_id>", views.DownloadFileView.as_view()),
    path("admin/download-requests", views.AdminRequestsView.as_view()),
    path("admin/download-requests/<int:pk>", views.AdminDecisionView.as_view()),
]
