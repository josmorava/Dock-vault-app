from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path(f"{settings.ADMIN_URL_PATH}/", admin.site.urls),  # URL secreta (config/admin_url.py)
    path("", include("apps.core.urls")),
    path("", include("apps.users.urls")),
    path("settings/", include("apps.documents.organization_urls")),
    path("documents/", include("apps.documents.urls")),
    path("s/", include("apps.documents.share_urls")),
    path("notes/", include("apps.notes.urls")),
]

handler400 = "apps.core.views.error_400"
handler403 = "apps.core.views.error_403"
handler404 = "apps.core.views.error_404"
handler500 = "apps.core.views.error_500"
