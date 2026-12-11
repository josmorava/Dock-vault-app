from django.urls import path

from . import views

app_name = "notes"

urlpatterns = [
    path("", views.notes, name="index"),
    path("bulk-trash", views.bulk_remove, name="bulk_trash"),
    path("<uuid:pk>/", views.note, name="detail"),
]
