import mimetypes

from django.apps import AppConfig


class CoreConfig(AppConfig):
    name = "apps.core"
    label = "core"

    def ready(self) -> None:
        # Windows reestrida .webp bo'lmasligi mumkin -> application/octet-stream qaytib qoladi
        mimetypes.add_type("image/webp", ".webp")

        from apps.core.storage import ensure_dirs

        ensure_dirs()
