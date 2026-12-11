from django.contrib import admin

from .models import Category, Document, Tag


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "owner", "color", "is_locked")
    list_filter = ("is_locked",)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name", "owner")


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "owner",
        "category",
        "file_type",
        "file_size",
        "is_favorite",
        "created_at",
    )
    list_filter = ("category", "is_favorite")
    search_fields = ("name", "original_filename", "sha256")
    readonly_fields = ("sha256", "file_size", "file_type")
