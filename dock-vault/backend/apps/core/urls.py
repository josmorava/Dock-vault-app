from django.urls import path

from . import dashboard, trash, views

urlpatterns = [
    path("", views.home, name="home"),
    path("home/", dashboard.dashboard, name="dashboard"),
    path("favicon.ico", views.favicon, name="favicon"),
    path("sw.js", views.service_worker, name="service_worker"),
    path("manifest.webmanifest", views.web_manifest, name="web_manifest"),
    path("offline", views.offline, name="offline"),
    path("locked", views.locked, name="locked"),
    path("i18n/language", views.set_language, name="set_language"),
    path("client-errors", views.client_error, name="client_error"),
    path("reminders/", views.reminders_page, name="reminders"),
    path("reminders/notes/<uuid:pk>/seen", views.reminder_seen, name="reminder_seen"),
    path("reminders/seen", views.reminders_seen_all, name="reminders_seen_all"),
    path("trash/", trash.trash_page, name="trash"),
    path("trash/bulk", trash.bulk, name="trash_bulk"),
    path("trash/<str:kind>/<uuid:pk>/restore", trash.restore, name="trash_restore"),
    path("trash/<str:kind>/<uuid:pk>", trash.delete_forever, name="trash_delete"),
]
