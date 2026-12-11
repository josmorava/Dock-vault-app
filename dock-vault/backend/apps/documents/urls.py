from django.urls import path

from . import views, views_share

app_name = "documents"

urlpatterns = [
    path("", views.documents, name="index"),
    path("bulk-trash", views.bulk_remove, name="bulk_trash"),
    path("bulk-update", views.bulk_update, name="bulk_update"),
    path("<uuid:pk>/", views.document, name="detail"),
    path("<uuid:pk>/replace", views.replace, name="replace"),
    path("<uuid:pk>/favorite", views.favorite, name="favorite"),
    path("<uuid:pk>/download", views.download, name="download"),
    path("<uuid:pk>/file", views.view_file, name="file"),
    path("<uuid:pk>/thumbnail", views.thumbnail, name="thumbnail"),
    path("<uuid:pk>/back", views.back_side, name="back"),
    path("<uuid:pk>/shares", views_share.create_share, name="share_create"),
    path("<uuid:pk>/shares/<uuid:share_id>", views_share.revoke_share, name="share_revoke"),
]
