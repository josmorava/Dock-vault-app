"""La migración 0006 copia las categorías globales a cada usuario y mueve sus documentos, sin perder ninguno."""

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

BEFORE = [("documents", "0004_seed_default_categories")]
AFTER = [("documents", "0007_category_cleanup")]
BASE = [
    ("identity", "Identity", "#C7CCFF"),
    ("health", "Health", "#FFC2BF"),
    ("other", "Other", "#DADDE0"),
]


def migrate(targets):
    """Migra `documents` a `targets` dejando `users` en su última migración (así el usuario histórico coincide con la tabla)."""
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    targets = targets + [leaf for leaf in executor.loader.graph.leaf_nodes() if leaf[0] == "users"]
    executor.migrate(targets)
    return executor.loader.project_state(targets).apps


@pytest.fixture
def old_schema():
    """Lleva el esquema a antes de «categorías por usuario» y lo devuelve a lo último al terminar."""
    apps = migrate(BEFORE)
    yield apps
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(executor.loader.graph.leaf_nodes())


@pytest.mark.django_db(transaction=True)
def test_each_user_gets_a_locked_copy_and_keeps_their_documents(old_schema):
    category, document = (
        old_schema.get_model("documents", "Category"),
        old_schema.get_model("documents", "Document"),
    )
    user_model = old_schema.get_model("users", "User")
    category.objects.all().delete()
    globals_ = {
        code: category.objects.create(
            code=code, name=name, color=color, is_default=True, owner=None
        )
        for code, name, color in BASE
    }
    ana = user_model.objects.create(username="ana", email="ana@example.com")
    luis = user_model.objects.create(username="luis", email="luis@example.com")
    nobody = user_model.objects.create(username="nadie", email="nadie@example.com")
    own = category.objects.create(
        owner=luis, name="Health", color="#DADDE0"
    )  # choca con el nombre de una base
    doc_ana = document.objects.create(
        owner=ana, name="Pasaporte", category=globals_["identity"], file="a/p.pdf"
    )
    doc_ana2 = document.objects.create(
        owner=ana, name="Seguro", category=globals_["health"], file="a/s.pdf"
    )
    doc_luis = document.objects.create(
        owner=luis, name="Cédula", category=globals_["identity"], file="l/c.pdf"
    )
    doc_luis_own = document.objects.create(
        owner=luis, name="Análisis", category=own, file="l/a.pdf"
    )

    new = migrate(AFTER)
    category, document = (
        new.get_model("documents", "Category"),
        new.get_model("documents", "Document"),
    )

    assert not category.objects.filter(owner__isnull=True).exists()  # ya no quedan globales
    for user in (ana, luis, nobody):
        copies = category.objects.filter(owner_id=user.pk, code__isnull=False)
        assert sorted(copies.values_list("code", flat=True)) == ["health", "identity", "other"]
        assert all(c.is_locked for c in copies)

    def category_of(doc):
        return category.objects.get(pk=document.objects.get(pk=doc.pk).category_id)

    assert (category_of(doc_ana).owner_id, category_of(doc_ana).code) == (ana.pk, "identity")
    assert (category_of(doc_ana2).owner_id, category_of(doc_ana2).code) == (ana.pk, "health")
    assert (category_of(doc_luis).owner_id, category_of(doc_luis).code) == (luis.pk, "identity")
    assert (
        category_of(doc_luis_own).pk == own.pk and category_of(doc_luis_own).code is None
    )  # la propia sigue siendo suya
    # Luis ya tenía «Health»: la copia de la base lleva un sufijo en vez de romper la unicidad del nombre
    assert category.objects.get(owner_id=luis.pk, code="health").name == "Health (health)"
    assert document.objects.count() == 4  # no se perdió ningún documento


@pytest.mark.django_db(transaction=True)
def test_a_fresh_database_without_users_just_loses_the_global_categories(old_schema):
    category = old_schema.get_model("documents", "Category")
    category.objects.create(
        code="identity", name="Identity", color="#C7CCFF", is_default=True, owner=None
    )
    new = migrate(AFTER)
    assert new.get_model("documents", "Category").objects.count() == 0
