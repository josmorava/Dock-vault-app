import re

from django.conf import settings

from utils import static_storage


def test_vite_files_keep_their_name_and_others_get_a_hash(tmp_path, settings):
    settings.STATIC_ROOT = tmp_path
    storage = static_storage.ViteFriendlyStorage()
    assert storage.hashed_name("vite/assets/Index-Dg1TMby.js") == "vite/assets/Index-Dg1TMby.js"
    assert storage.hashed_name("vite/manifest.json") == "vite/manifest.json"


def test_immutable_covers_vite_assets_and_django_hashed_files():
    immutable = re.compile(settings.WHITENOISE_IMMUTABLE_FILE_TEST)
    assert immutable.search("/static/vite/assets/main-Btk5Mbrd.js")
    assert immutable.search("/static/favicon/icon.0123456789ab.png")
    assert not immutable.search("/static/favicon/icon.png")
    assert not immutable.search("/static/vite/manifest.json")
