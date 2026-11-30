from django.db import IntegrityError
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import APIException, NotAuthenticated, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler


class BadRequest(APIException):
    """400 + oddiy matn: raise BadRequest("Jins topilmadi")"""
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Noto'g'ri so'rov"


class Conflict(APIException):
    """409: raise Conflict("Bu kategoriya ishlatilmoqda")"""
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Bunday qiymat allaqachon mavjud"


def _flatten(detail, loc: list) -> list[dict]:
    """DRF xatolari {"name": ["..."]} -> FastAPI uslubi [{"loc": [...], "msg": "..."}]"""
    if isinstance(detail, dict):
        errors = []
        for key, value in detail.items():
            errors += _flatten(value, [*loc, key])
        return errors
    if isinstance(detail, list):
        errors = []
        for i, value in enumerate(detail):
            if isinstance(value, (dict, list)):
                errors += _flatten(value, [*loc, i])
            else:
                errors.append({"loc": loc, "msg": str(value),
                               "type": getattr(value, "code", "invalid")})
        return errors
    return [{"loc": loc, "msg": str(detail), "type": getattr(detail, "code", "invalid")}]


def exception_handler(exc, context):
    # unique buzilsa (masalan, bir vaqtda ikki so'rov) -> 409
    if isinstance(exc, IntegrityError):
        return Response({"detail": Conflict.default_detail}, status=status.HTTP_409_CONFLICT)

    if isinstance(exc, Http404):
        return Response({"detail": "Topilmadi"}, status=status.HTTP_404_NOT_FOUND)

    response = drf_exception_handler(exc, context)
    if response is None:
        return None

    # token umuman yuborilmagan -> 401 + o'zbekcha xabar
    if isinstance(exc, NotAuthenticated):
        response.data = {"detail": "Avtorizatsiya talab qilinadi"}

    # validatsiya xatosi: FastAPI kabi 422 va {"detail": [{"loc", "msg"}]}
    if isinstance(exc, ValidationError):
        response.data = {"detail": _flatten(exc.detail, ["body"])}
        response.status_code = status.HTTP_422_UNPROCESSABLE_ENTITY

    return response
