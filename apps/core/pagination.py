from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response


class Page(LimitOffsetPagination):
    """Javob: {"items": [...], "total": N, "limit": 20, "offset": 0}
    Query: ?limit=20&offset=0 (FastAPI'dagidek)."""

    default_limit = 20
    max_limit = 100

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
