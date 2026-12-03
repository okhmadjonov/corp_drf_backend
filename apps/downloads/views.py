"""Yuklab olish so'rovlari.

Sayt:  GET  /download-requests                      — mening so'rovlarim
       POST /download-requests {pattern_id}         — so'rov yuborish
       GET  /download-requests/{id}/files/{file_id} — fayl (faqat ruxsat berilgan bo'lsa)
Admin: GET  /admin/download-requests?status=&q=     — ro'yxat
       PUT  /admin/download-requests/{id} {status}  — approved | rejected
"""
from django.db.models import Q
from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin
from apps.core.pagination import PageParams, paginate
from apps.core.storage import private_path
from apps.core.utils import validate
from apps.downloads import services
from apps.downloads.serializers import (
    AdminDownloadRequestSerializer, AdminListParams, DecisionSerializer,
    DownloadRequestInSerializer, DownloadRequestSerializer,
)


class MyRequestsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["downloads"], responses=DownloadRequestSerializer(many=True))
    def get(self, request):
        rows = services.my_requests(request.user)
        return Response(DownloadRequestSerializer(rows, many=True).data)

    @extend_schema(tags=["downloads"], request=DownloadRequestInSerializer,
                   responses={200: DownloadRequestSerializer, 201: DownloadRequestSerializer})
    def post(self, request):
        data = validate(DownloadRequestInSerializer, request.data)
        item, created = services.request_download(request.user, data["pattern_id"])
        return Response(
            DownloadRequestSerializer(item).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class DownloadFileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["downloads"],
                   responses={(200, "application/pdf"): OpenApiResponse(OpenApiTypes.BINARY)})
    def get(self, request, pk: int, file_id: int):
        f = services.approved_file(request.user, pk, file_id)
        response = FileResponse(
            private_path(f.url).open("rb"),
            content_type="application/pdf",
            as_attachment=True,
            filename=f"pattern-{f.pattern_id}-{f.id}.pdf",
        )
        response["Cache-Control"] = "no-store"
        return response


class AdminRequestsView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(tags=["admin: downloads"], parameters=[AdminListParams, PageParams],
                   responses=AdminDownloadRequestSerializer(many=True))
    def get(self, request):
        params = validate(AdminListParams, request.query_params)
        qs = services.alive_requests().order_by("-updated_at", "-id")
        if params.get("status"):
            qs = qs.filter(status=params["status"])
        if q := params.get("q"):
            qs = qs.filter(
                Q(user__login__icontains=q) | Q(user__full_name__icontains=q)
                | Q(pattern__name__icontains=q)
            )
        return paginate(self, qs, lambda rows: AdminDownloadRequestSerializer(rows, many=True).data)


class AdminDecisionView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(tags=["admin: downloads"], request=DecisionSerializer,
                   responses=AdminDownloadRequestSerializer)
    def put(self, request, pk: int):
        data = validate(DecisionSerializer, request.data)
        item = services.decide(request.user, pk, data["status"])
        return Response(AdminDownloadRequestSerializer(item).data)
