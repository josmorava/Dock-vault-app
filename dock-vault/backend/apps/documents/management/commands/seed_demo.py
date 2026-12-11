"""Datos de ejemplo para la etapa visual (solo con DEBUG=True): un usuario de demostración, ~20 documentos
generados en memoria (PDF, imágenes, Word y Excel) que pasan por el mismo flujo que una subida real, y
unas notas (más de 15, para ver «Cargar más»).

Uso: manage.py seed_demo [--email demo@example.com] [--password ...] [--reset]
"""

import io
import random
import zipfile
from datetime import date, datetime, time, timedelta
from xml.sax.saxutils import escape

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.utils.crypto import get_random_string
from PIL import Image, ImageDraw

from apps.core import storage
from apps.documents import services
from apps.documents.categories import ensure_user_categories
from apps.documents.models import Category, Document
from apps.notes.models import Note
from apps.users.models import User

# (nombre, categoría, formato, etiquetas, días hasta el vencimiento, favorito, nota)
WITH_BACK = {"Cédula", "Licencia de conducir"}  # fotos de ejemplo con reverso (paso 2.10)
DEMO = [
    (
        "Pasaporte",
        "identity",
        "pdf",
        ["viaje", "oficial"],
        200,
        True,
        "Vence en 2027. Renovar con 6 meses de margen.",
    ),
    ("Cédula", "identity", "png", ["oficial"], 900, False, ""),
    (
        "Licencia de conducir",
        "identity",
        "jpg",
        ["carro"],
        20,
        True,
        "Renovar en la oficina de tránsito.",
    ),
    ("Visa de turista", "identity", "pdf", ["viaje"], -10, False, "Ya venció."),
    ("Permiso de trabajo", "legal", "pdf", ["trabajo", "oficial"], 400, False, ""),
    (
        "Título universitario",
        "education",
        "pdf",
        ["estudios"],
        None,
        True,
        "Título universitario 2016.",
    ),
    ("Diploma de bachiller", "education", "jpg", ["estudios"], None, False, ""),
    ("Certificado médico", "health", "pdf", ["salud"], 120, False, "Examen anual."),
    ("Resultados de laboratorio", "health", "pdf", ["salud"], None, False, ""),
    ("Carné de vacunación", "health", "png", ["salud", "viaje"], None, False, ""),
    (
        "Póliza de salud",
        "health",
        "pdf",
        ["seguro"],
        25,
        False,
        "Renovación automática el mes próximo.",
    ),
    ("Contrato de alquiler", "housing", "docx", ["casa", "contrato"], 300, False, ""),
    ("Escritura de la casa", "housing", "pdf", ["casa", "oficial"], None, True, ""),
    ("Recibo de luz", "housing", "jpg", ["casa"], None, False, ""),
    ("Declaración de renta 2025", "finance", "pdf", ["impuestos"], None, False, ""),
    ("Estado de cuenta", "finance", "xlsx", ["banco"], None, False, ""),
    ("Seguro del carro", "vehicles", "pdf", ["carro", "seguro"], 60, False, ""),
    ("Matrícula vehicular", "vehicles", "jpg", ["carro", "oficial"], 150, False, ""),
    ("Acta de nacimiento", "legal", "pdf", ["oficial", "familia"], None, True, ""),
    ("Acta de matrimonio", "legal", "pdf", ["oficial", "familia"], None, False, ""),
    ("Poder notarial", "legal", "docx", ["contrato"], None, False, ""),
    ("Listado de contactos de emergencia", "other", "xlsx", ["familia"], None, False, ""),
]


def _picture(title, size=(1100, 780)):
    rnd = random.Random(title)
    image = Image.new(
        "RGB", size, (rnd.randint(200, 245), rnd.randint(200, 245), rnd.randint(200, 245))
    )
    draw = ImageDraw.Draw(image)
    for _ in range(6):  # bloques de color para que la miniatura no sea plana
        x, y = rnd.randint(0, size[0] - 300), rnd.randint(0, size[1] - 200)
        draw.rectangle(
            (x, y, x + rnd.randint(120, 300), y + rnd.randint(60, 200)),
            fill=(rnd.randint(60, 200),) * 3,
        )
    draw.text((40, 40), title, fill=(20, 22, 24))
    return image


WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
SHEET_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
SAMPLE_LINES = [
    "Documento de ejemplo creado por seed_demo para probar la vista previa.",
    "Este texto no es real: sirve para ver cómo se dibuja la primera hoja del archivo.",
    "Fecha: 24 de noviembre de 2026. Lugar: Ciudad de Panamá.",
    "Las partes acuerdan los términos y condiciones descritos a continuación.",
]


def _docx_body(title):
    def paragraph(text, style=""):
        pstyle = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
        return f"<w:p>{pstyle}<w:r><w:t>{escape(text)}</w:t></w:r></w:p>"

    body = paragraph(title, "Title") + "".join(paragraph(line) for line in SAMPLE_LINES * 3)
    return f'<w:document xmlns:w="{WORD_NS}"><w:body>{body}</w:body></w:document>'


def _xlsx_strings(title):
    items = [title, "Concepto", "Monto", "Fecha", "Alquiler", "Servicios", "Seguro"]
    return (
        f'<sst xmlns="{SHEET_NS}">'
        + "".join(f"<si><t>{escape(text)}</t></si>" for text in items)
        + "</sst>"
    )


def _xlsx_sheet():
    rows = [
        '<row r="1"><c r="A1" t="s"><v>1</v></c><c r="B1" t="s"><v>2</v></c><c r="C1" t="s"><v>3</v></c></row>'
    ]
    for number, label in enumerate((4, 5, 6), start=2):
        rows.append(
            f'<row r="{number}"><c r="A{number}" t="s"><v>{label}</v></c>'
            f'<c r="B{number}"><v>{number * 125}</v></c><c r="C{number}"><v>2026-11-{number:02d}</v></c></row>'
        )
    return f'<worksheet xmlns="{SHEET_NS}"><sheetData>{"".join(rows)}</sheetData></worksheet>'


def make_file(title, fmt):
    out = io.BytesIO()
    if fmt in ("png", "jpg"):
        _picture(title).save(out, "PNG" if fmt == "png" else "JPEG")
    elif fmt == "pdf":
        page = _picture(title, (600, 840))
        page.save(out, "PDF", save_all=True, append_images=[page.copy()])
    else:  # docx / xlsx pequeños pero válidos, con texto para que tengan miniatura
        with zipfile.ZipFile(out, "w") as z:
            z.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="xml" ContentType="application/xml"/></Types>',
            )
            if fmt == "docx":
                z.writestr("word/document.xml", _docx_body(title))
            else:
                z.writestr("xl/workbook.xml", "<workbook/>")
                z.writestr("xl/sharedStrings.xml", _xlsx_strings(title))
                z.writestr("xl/worksheets/sheet1.xml", _xlsx_sheet())
    return out.getvalue()


# (título, contenido): notas de ejemplo; la primera es larga y de varias líneas
DEMO_NOTES = [
    (
        "Renovación del pasaporte",
        "Llevar:\n- Pasaporte vencido\n- Dos fotos 4x4 con fondo blanco\n- Comprobante de pago\n\n"
        "Cita en la oficina de migración, ventanilla 3. Llegar 20 minutos antes y preguntar por el "
        "trámite de renovación sin cambio de datos.",
    ),
    (
        "Contraseña del wifi de la oficina",
        "Se la pidieron a Ana el lunes. No guardarla aquí: usar el gestor.",
    ),
    ("Número de trámite", "Expediente 2026-04817 · consulta en línea con la cédula."),
    (
        "Pagar el seguro del carro",
        "Vence el día 15. Llamar antes para pedir el descuento por buen historial.",
    ),
    (
        "Médico: lista de preguntas",
        "¿Repetir el análisis de colesterol?\n¿Cuándo volver al control?",
    ),
    ("Cédula de la abuela", "Está en la caja azul, segundo cajón."),
    (
        "Recordar: título universitario",
        "Falta la firma del decano. Preguntar en secretaría académica.",
    ),
    ("Dirección del notario", "Calle 50, edificio Torre Global, piso 12. Atiende de 9 a 4."),
    ("Ideas para el viaje", "Revisar si hace falta visa. Vacunas al día. Seguro de viaje."),
    ("Teléfonos útiles", "Banco: 123-4567\nAseguradora: 765-4321\nMédico de cabecera: 555-0101"),
    ("Contrato de alquiler", "Termina en marzo. Avisar al dueño con dos meses de antelación."),
    ("Matrícula del colegio", "Plazo hasta el 30 de enero. Falta el certificado de vacunación."),
    ("Permiso de trabajo", "Pedir el formulario actualizado; el anterior ya no se acepta."),
    ("Garantía del refrigerador", "Dos años desde la compra. Guardar la factura con el documento."),
    ("Lista del trámite de visa", "Pasaporte, foto, carta laboral, extractos de tres meses."),
    ("Cumpleaños de mamá", ""),
    ("Álvaro: referencia laboral", "Pedirle la carta antes de que termine el mes."),
    ("Zapatero", "Recoger el jueves."),
]


class Command(BaseCommand):
    help = "Crea un usuario de demostración con documentos de ejemplo (solo desarrollo)."

    def add_arguments(self, parser):
        parser.add_argument("--email", default="demo@example.com")
        parser.add_argument(
            "--password", default=None, help="Si no se indica, se genera una al azar y se muestra."
        )
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Borra los documentos de ejemplo y los vuelve a crear.",
        )

    def _seed_notes(self, user, reset):
        """Las notas de ejemplo se crean aparte de los documentos: solo si el usuario no tiene ninguna
        (o con --reset, que las borra y las vuelve a crear)."""
        if reset:
            Note.all_objects.filter(owner=user).delete()  # también las de la papelera
        elif Note.objects.filter(owner=user).exists():
            return
        now = timezone.now()
        today = timezone.localdate()

        def at(days, hour):  # un momento en la hora de la app, a «days» días de hoy
            return timezone.make_aware(datetime.combine(today + timedelta(days=days), time(hour)))

        # Unas cuantas con fechas para ver los avisos (spec 03 §11): por vencer, vencida, recordatorios
        dated = {
            0: {"due_date": today + timedelta(days=12), "remind_at": at(2, 9)},
            1: {"remind_at": now - timedelta(hours=1)},  # ya llegó: aparece en la campana
            2: {"due_date": today - timedelta(days=3)},
            4: {"due_date": today + timedelta(days=60)},
            5: {"remind_at": at(5, 18)},
        }
        for position, (title, content) in enumerate(DEMO_NOTES):
            note = Note.objects.create(
                owner=user, title=title, content=content, **dated.get(position, {})
            )
            # la primera es la más reciente; cada una, unas horas más antigua
            Note.objects.filter(pk=note.pk).update(updated_at=now - timedelta(hours=position * 7))
        self.stdout.write(f"Listo: {len(DEMO_NOTES)} notas de ejemplo.")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                "seed_demo solo se puede usar con DEBUG=True (datos de ejemplo, no son reales)."
            )
        email = options["email"]
        user = User.objects.filter(email=email).first()
        password = options["password"] or get_random_string(14)
        if user is None:
            user = User.objects.create_user(
                username=email, email=email, password=password, name="Demo"
            )
            self.stdout.write(f"Usuario creado: {email}  contraseña: {password}")
        self._seed_notes(user, options["reset"])
        if options["reset"]:
            for doc in Document.all_objects.filter(owner=user):
                for field in (doc.file, doc.thumbnail, doc.preview, doc.back):
                    if field:
                        field.storage.delete(field.name)
            Document.all_objects.filter(owner=user).delete()
        elif Document.objects.filter(owner=user).exists():
            self.stdout.write("Ese usuario ya tiene documentos. Usa --reset para recrearlos.")
            return

        ensure_user_categories(user, Category)
        categories = {c.code: c for c in Category.objects.filter(owner=user, code__isnull=False)}
        for position, (name, code, fmt, tags, days, favorite, note) in enumerate(DEMO):
            filename = f"{name.lower().replace(' ', '_').replace('(', '').replace(')', '')}.{fmt}"
            uploaded = SimpleUploadedFile(filename, make_file(name, fmt))
            validated = storage.validate_upload(uploaded)
            back = None
            if name in WITH_BACK:
                back_file = SimpleUploadedFile(
                    f"reverso.{fmt}", make_file(f"{name} (reverso)", fmt)
                )
                back = (back_file, storage.validate_upload(back_file))
            doc = services.build_document(
                user,
                uploaded,
                validated,
                name=name,
                category=categories[code],
                tags=tags,
                note=note,
                expiration_date=date.today() + timedelta(days=days) if days is not None else None,
                back=back,
            )
            Document.objects.filter(pk=doc.pk).update(
                is_favorite=favorite, created_at=doc.created_at - timedelta(hours=position * 5)
            )
        self.stdout.write(f"Listo: {len(DEMO)} documentos de ejemplo para {email}.")
