import io

import pytest
from django.core.management import call_command

from apps.core.tests import files as f
from apps.documents import services
from apps.documents.models import Category, Document

pytestmark = pytest.mark.django_db


def _doc(user, name, data):
    from apps.core import storage

    upload = f.upload(name, data)
    validated = storage.validate_upload(upload)
    category = Category.objects.get(owner=user, code="other")
    return services.build_document(user, upload, validated, name=name, category=category, tags=[])


def test_command_creates_missing_thumbnails_and_keeps_existing(user):
    word = _doc(user, "contrato.docx", f.docx_with_text_bytes())
    photo = _doc(user, "foto.png", f.png_bytes())
    assert word.thumbnail  # ahora se genera al subir
    word.thumbnail.delete(save=True)  # simula un Word subido antes de existir la vista previa
    old_photo_thumb = Document.objects.get(pk=photo.pk).thumbnail.name

    out = io.StringIO()
    call_command("make_thumbnails", stdout=out)

    word.refresh_from_db()
    photo.refresh_from_db()
    assert word.thumbnail
    assert photo.thumbnail.name == old_photo_thumb  # los que ya tenían no se tocan
    assert "creadas: 1" in out.getvalue()


def test_command_skips_documents_that_cannot_have_a_thumbnail(user):
    legacy = _doc(user, "viejo.doc", f.ole_bytes())
    assert not legacy.thumbnail
    out = io.StringIO()
    call_command("make_thumbnails", stdout=out)
    assert "creadas: 0" in out.getvalue()


def test_office_option_redoes_word_and_excel_thumbnails_only(user):
    word = _doc(user, "contrato.docx", f.docx_with_text_bytes())
    photo = _doc(user, "foto.png", f.png_bytes())
    old_word_thumb, old_photo_thumb = word.thumbnail.name, photo.thumbnail.name

    out = io.StringIO()
    call_command("make_thumbnails", "--office", stdout=out)

    word.refresh_from_db()
    photo.refresh_from_db()
    assert word.thumbnail and word.thumbnail.name != old_word_thumb
    assert not word.thumbnail.storage.exists(old_word_thumb)  # la anterior se borra
    assert photo.thumbnail.name == old_photo_thumb  # las imágenes y PDF no se rehacen
    assert "creadas: 1" in out.getvalue()
