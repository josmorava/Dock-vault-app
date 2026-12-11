from django.urls import path

from . import views_share

urlpatterns = [
    path("<str:token>", views_share.share_page, name="share_page"),
    path("<str:token>/unlock", views_share.share_unlock, name="share_unlock"),
    path("<str:token>/view", views_share.share_view, name="share_view"),
    path("<str:token>/back", views_share.share_back, name="share_back"),
    path("<str:token>/file", views_share.share_file, name="share_file"),
]
