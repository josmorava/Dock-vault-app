import pytest
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.db.models import RestrictedError
from django.utils import translation

from apps.core.storage import validate_upload
from apps.core.tests import files as f
from apps.documents import services
from apps.documents.categories import DEFAULT_CATEGORIES, STICKER_COLORS
from apps.documents.models import Category, Tag

pytestmark = pytest.mark.django_db

BASE_CODES = {code for code, _name, _color in DEFAULT_CATEGORIES}


def mine(user):
    return Category.objects.filter(owner=user)


# --- cada cuenta tiene sus categorías ----------------------------------------


def test_a_new_account_gets_the_8_base_categories_locked(user):
    categories = mine(user)
    assert {c.code for c in categories} == BASE_CODES and categories.count() == 8
    assert all(c.is_locked for c in categories)  # candado cerrado: no se borran por descuido
    assert all(c.color in STICKER_COLORS for c in categories)


def test_every_way_of_creating_a_user_gives_categories(create_user):
    from apps.users.models import User

    created = User.objects.create_superuser("root", "root@example.com", "una-clave-larga-123")
    assert mine(created).count() == 8
    assert mine(create_user("otra@example.com")).count() == 8


def test_categories_are_independent_per_user(create_user):
    ana, luis = create_user("ana@example.com"), create_user("luis@example.com")
    assert set(mine(ana)).isdisjoint(set(mine(luis)))
    mine(ana).get(code="legal").delete()
    assert mine(luis).filter(code="legal").exists()  # lo que borra una persona no toca a las demás


def test_a_user_cannot_have_two_categories_with_the_same_code_but_two_users_can(user, create_user):
    with pytest.raises(IntegrityError), transaction.atomic():
        Category.objects.create(owner=user, code="identity", name="Otra")
    assert mine(create_user("otra@example.com")).filter(code="identity").exists()


def test_seed_categories_is_idempotent_and_repairs_old_accounts(user, capsys):
    before = Category.objects.count()
    call_command("seed_categories")
    call_command("seed_categories")
    assert Category.objects.count() == before
    mine(user).get(code="vehicles").delete()  # cuenta a la que le faltaba una
    call_command("seed_categories")
    assert mine(user).filter(code="vehicles").exists()
    assert "categorías creadas" in capsys.readouterr().out


# --- nombres -----------------------------------------------------------------


def test_base_names_are_translated_until_the_person_renames_them(user):
    identity = mine(user).get(code="identity")
    own = Category.objects.create(name="Viajes", owner=user)  # propia, sin code
    with translation.override("es"):
        assert identity.display_name == "Identidad"
        assert own.display_name == "Viajes"
    with translation.override("en-us"):
        assert identity.display_name == "Identity"
    identity.name = "Mis papeles"
    with translation.override("es"):
        assert identity.display_name == "Mis papeles"  # renombrada: se muestra tal cual


def test_category_names_are_unique_per_user_ignoring_case(create_user):
    ana, luis = create_user("ana@example.com"), create_user("luis@example.com")
    Category.objects.create(name="Viajes", owner=ana)
    Category.objects.create(name="Viajes", owner=luis)  # otro usuario: permitido
    with pytest.raises(IntegrityError), transaction.atomic():
        Category.objects.create(name="viajes", owner=ana)


def test_tag_names_are_unique_per_user_ignoring_case(create_user):
    ana, luis = create_user("ana@example.com"), create_user("luis@example.com")
    Tag.objects.create(name="Pasaporte", owner=ana)
    Tag.objects.create(name="pasaporte", owner=luis)
    with pytest.raises(IntegrityError), transaction.atomic():
        Tag.objects.create(name="PASAPORTE", owner=ana)


# --- categorías y documentos -------------------------------------------------


def add_doc(owner, category):
    uploaded = f.upload("a.pdf", f.pdf_bytes())
    return services.build_document(
        owner, uploaded, validate_upload(uploaded), name="Doc", category=category, tags=[]
    )


def test_a_category_with_documents_cannot_be_deleted_directly(user):
    category = mine(user).get(code="identity")
    add_doc(user, category)
    with pytest.raises(RestrictedError):
        category.delete()


def test_deleting_a_person_removes_their_categories_and_documents_together(user, create_user):
    from apps.documents.models import Document

    other = create_user("otra@example.com")
    add_doc(user, mine(user).get(code="identity"))
    add_doc(other, mine(other).get(code="identity"))
    user_id = user.pk
    user.delete()  # antes (PROTECT) esto fallaba; con RESTRICT se llevan todo a la vez
    assert not Category.objects.filter(owner_id=user_id).exists() and Document.objects.count() == 1
    assert mine(other).count() == 8  # la otra persona no se toca
