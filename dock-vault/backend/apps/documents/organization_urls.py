from django.urls import path

from . import organization

# Se montan bajo /settings/ (ver config/urls.py)
urlpatterns = [
    path("categories", organization.create_category, name="org_category_create"),
    path("categories/restore", organization.restore_categories, name="org_category_restore"),
    path("categories/<uuid:pk>", organization.category_detail, name="org_category"),
    path("categories/<uuid:pk>/lock", organization.lock_category, name="org_category_lock"),
    path("categories/<uuid:pk>/pin", organization.pin_category, name="org_category_pin"),
    path("tags/unused", organization.delete_unused_tags, name="org_tags_unused"),
    path("tags/<uuid:pk>/pin", organization.pin_tag, name="org_tag_pin"),
    path("tags/<uuid:pk>", organization.tag_detail, name="org_tag"),
]
