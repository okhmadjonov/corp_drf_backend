from rest_framework import serializers
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response


class PageParams(serializers.Serializer):
    """FastAPI'dagidek: limit 1..100 (default 20), offset >= 0. Noto'g'ri qiymat -> 422."""

    limit = serializers.IntegerField(min_value=1, max_value=100, default=20)
    offset = serializers.IntegerField(min_value=0, default=0)


class Page(LimitOffsetPagination):
    """Javob: {"items": [...], "total": N, "limit": 20, "offset": 0}"""

    default_limit = 20
    max_limit = 100

    def paginate_queryset(self, queryset, request, view=None):
        params = PageParams(data=request.query_params)
        params.is_valid(raise_exception=True)
        data: dict = params.validated_data  # type: ignore[assignment]
        self.limit = data["limit"]
        self.offset = data["offset"]
        self.count = self.get_count(queryset)
        self.request = request
        return list(queryset[self.offset:self.offset + self.limit])

    def get_paginated_response(self, data):
        return Response({
            "items": data,
            "total": self.count,
            "limit": self.limit,
            "offset": self.offset,
        })

    def get_paginated_response_schema(self, schema):
        return {
            "type": "object",
            "required": ["items", "total", "limit", "offset"],
            "properties": {
                "items": schema,
                "total": {"type": "integer"},
                "limit": {"type": "integer"},
                "offset": {"type": "integer"},
            },
        }


def paginate(view, queryset, serialize) -> Response:
    """Ro'yxat endpoint'lari uchun: sahifalaydi va har elementni serialize() orqali o'tkazadi."""
    paginator = Page()
    rows = paginator.paginate_queryset(queryset, view.request, view)
    return paginator.get_paginated_response(serialize(rows))
