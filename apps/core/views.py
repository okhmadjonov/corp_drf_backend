"""Ota-yozuvga tegishli bolalar uchun umumiy CRUD (POST / PUT / DELETE):
kiyim -> variant, kiyim -> rasm, pattern -> fayl."""
from typing import Callable

from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from apps.accounts.permissions import IsAdmin
from apps.core.services import keep_single_main
from apps.core.utils import validate


class ChildViewSet(viewsets.GenericViewSet):
    permission_classes = [IsAdmin]

    model: type                      # ClothingVariant, ClothesImage, PatternFile
    in_serializer: type              # so'rov sxemasi
    parent_field: str                # "clothes" | "pattern"
    get_parent: Callable             # ota-yozuvni oladi yoki 404
    single_main = False              # is_main faqat bittada bo'lsin (rasmlar)
    not_found = "Topilmadi"

    def _parent_id(self) -> int:
        return self.kwargs[f"{self.parent_field}_id"]

    def _siblings(self):
        return self.model.objects.filter(**{f"{self.parent_field}_id": self._parent_id()})

    def _child(self):
        child = self._siblings().filter(id=self.kwargs["pk"]).first()
        if not child:
            raise NotFound(self.not_found)
        return child

    def _respond(self, child, code=status.HTTP_200_OK) -> Response:
        if self.single_main and child.is_main:
            keep_single_main(self._siblings(), child.id)
        return Response(self.get_serializer(child).data, status=code)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        parent = self.get_parent(self._parent_id())  # ota-yozuv bormi (404)
        data = validate(self.in_serializer, request.data)
        child = self.model.objects.create(**{self.parent_field: parent}, **data, created_by=request.user)
        return self._respond(child, status.HTTP_201_CREATED)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        child = self._child()
        for key, value in validate(self.in_serializer, request.data).items():
            setattr(child, key, value)
        child.updated_by = request.user
        child.save()
        return self._respond(child)

    def destroy(self, request, *args, **kwargs):
        self._child().soft_delete(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
