#!/usr/bin/env python3
"""Genera flows.json del tablero «Funcionalidades básicas de DocVault».

Se edita ESTE archivo (datos) y se reconstruye con _tools/build.sh; así el tablero se actualiza
con cada avance de código sin perder posiciones ni comentarios (los IDs de pantalla son estables).

Estados:  ok = ✅ hecho · wip = 🟡 parcial · todo = ⬜ pendiente · later = ⏸ pospuesto
Uso: gen_funcionalidades.py <salida flows.json>
"""
import html
import json
import sys

EMOJI = {"ok": "✅", "wip": "🟡", "todo": "⬜", "later": "⏸"}
LABEL = {"ok": "Hecho", "wip": "Parcial", "todo": "Pendiente", "later": "Pospuesto"}
ACTUALIZADO = "2026-12-09 (selección, menú ⋯, Deshacer, visor con zoom, DatePicker, etiquetas, Apariencia · spec 04)"


def screen(sid, title, copy, status, items, source, tag=None):
    lis = "".join(
        f'<li class="{s}"><b>{EMOJI[s]}</b><span>{html.escape(t)}</span></li>' for s, t in items
    )
    body = (
        f'<div class="dv"><div class="dv-st dv-{status}">{EMOJI[status]} {LABEL[status]}</div>'
        f'<ul class="dv-ul">{lis}</ul>'
        '<div class="dv-ph">📷 Captura pendiente · aún no existe el frontend de esta pantalla</div></div>'
    )
    return {"id": sid, "title": title, "copy": copy, "body": body, "caption": source, "tag": tag or LABEL[status]}


FLOWS = [
    {
        "id": "arranque",
        "title": "Puesta en marcha (backend + frontend)",
        "desc": "Cómo se levanta la app en cualquier computadora con Git y Docker. Leyenda: ✅ hecho · 🟡 parcial · ⬜ pendiente · ⏸ pospuesto.",
        "foot": "Spec 01 §6 (Work/Specs/doc-vault) · README del repo. Puerto de la app: 8010.",
        "steps": [
            screen("arr-clonar", "1 · Clonar el repositorio", "git clone de la rama develop", "ok",
                   [("ok", "git clone -b develop …/Dock-vault-app.git"), ("ok", "cd Dock-vault-app/dock-vault")],
                   "Spec 01 §6 paso 1"),
            screen("arr-env", "2 · Crear el .env", "Cada computadora crea el suyo; no se versiona", "ok",
                   [("ok", "Copiar tu .env a dock-vault/ (sin plantilla en el repo)"), ("ok", "Rellenar DJANGO_SECRET_KEY"), ("ok", "DJANGO_ADMIN_URL_PATH: URL secreta del admin (hexadecimal)"), ("ok", "Usuario de pruebas: DJANGO_SUPERUSER_*"), ("ok", "Ningún .env sube a git (.gitignore)")],
                   "Spec 01 §6 paso 2 · .gitignore"),
            screen("arr-up", "3 · Levantar contenedores", "docker compose up --build -d", "ok",
                   [("ok", "db · PostgreSQL 16 · 5432"), ("ok", "backend · Django · 8010"), ("ok", "frontend · Vite · 5173"), ("ok", "Proyecto «dock-vault» visible en Docker Desktop"), ("ok", "Atajo: make up")],
                   "docker-compose.yml"),
            screen("arr-migrate", "4 · Crear las tablas", "manage.py migrate", "ok",
                   [("ok", "Migraciones de users, documents, notes, axes"), ("ok", "makemigrations --check sin cambios")],
                   "Spec 01 §6 paso 4"),
            screen("arr-superuser", "5 · Usuario de pruebas", "createsuperuser --noinput", "ok",
                   [("ok", "Lee DJANGO_SUPERUSER_* del .env"), ("ok", "Contraseña con Argon2")],
                   "Spec 01 §6 paso 5"),
            screen("arr-abrir", "6 · Abrir la app", "http://localhost:8010", "ok",
                   [("ok", "Pantalla de login"), ("ok", "Panel de administración en la URL secreta (/admin/ da 404)")],
                   "Spec 01 §6 paso 6"),
        ],
    },
    {
        "id": "acceso",
        "title": "Acceso y sesión",
        "desc": "Entrar con usuario y contraseña, protección contra intentos y expiración por inactividad.",
        "foot": "PRD §4.1 · Flujo §2 · Esquema §5.",
        "steps": [
            screen("login", "Iniciar sesión", "Email + contraseña", "ok",
                   [
                    ("ok", "Login con email y contraseña (Argon2) y botón para ver/ocultar la contraseña"),
                    ("ok", "Error «Credenciales inválidas» con redirección (recargar no da 405)"),
                    ("ok", "Modo claro / oscuro (por defecto, el del navegador)"),
                    ("ok", "Selector de idioma ES/EN (recarga completa)"),
                   ],
                   "frontend/src/Pages/Auth/Login.vue · Flujo §2"),
            screen("olvide", "Olvidé mi contraseña", "/forgot-password", "ok",
                   [
                    ("ok", "Enlace «¿Olvidaste tu contraseña?» en el login"),
                    ("ok", "Se escribe el correo (validación en línea) y llega un enlace de un solo uso que caduca en 15 minutos"),
                    ("ok", "La respuesta es siempre la misma exista o no la cuenta; límite de solicitudes por correo e IP"),
                    ("ok", "El correo sale en el idioma de la cuenta, con plantilla HTML de marca, icono de la app, «Hola, <nombre>» y botón (SMTP con Resend; probado con el correo real)"),
                   ],
                   "frontend/src/Pages/Auth/ForgotPassword.vue · Flujo §2b · Spec 04 4.18"),
            screen("nueva-contrasena", "Nueva contraseña", "/reset-password/…", "ok",
                   [
                    ("ok", "Nueva contraseña + confirmación, con ojo, pista y validación en línea"),
                    ("ok", "Enlace usado o caducado: aviso y «Pedir un enlace nuevo»"),
                    ("ok", "Al guardar: cierra las sesiones, levanta el bloqueo por intentos y vuelve al login con un aviso fijo en la tarjeta"),
                   ],
                   "frontend/src/Pages/Auth/ResetPassword.vue · Spec 04 4.18"),
            screen("bloqueo", "Bloqueo por intentos", "5 fallos → 1 hora", "ok",
                   [
                    ("ok", "django-axes bloquea tras 5 fallos (usuario + IP)"),
                    ("ok", "Página «Demasiados intentos» traducida"),
                    ("ok", "IP real detrás de proxy (AXES_PROXY_COUNT)"),
                   ],
                   "Esquema §3 · Flujo §7b"),
            screen("sesion-expirada", "Sesión expirada", "30 min de inactividad", "ok",
                   [
                    ("ok", "Cierre de sesión por inactividad"),
                    ("ok", "Mensaje «Tu sesión expiró» en el login"),
                    ("ok", "Última actividad en la sesión (máx. 1 escritura por minuto)"),
                    ("ok", "Tiempo editable en Ajustes → Seguridad (5-480 min)"),
                   ],
                   "apps/core/middleware.py · Esquema §5"),
        ],
    },
    {
        "id": "documentos",
        "title": "Documentos (núcleo)",
        "desc": "Subir, ver, buscar, editar y borrar documentos importantes.",
        "foot": "PRD §4.2 · Flujo §3-5 · Esquema §2 y §6.",
        "steps": [
            screen("doc-lista", "Lista de documentos", "Buscar, filtrar y ordenar", "ok",
                   [("ok", "Tarjetas con miniatura (imagen, PDF y Word/Excel fiel con LibreOffice, también .doc/.xls), extensión, sticker de categoría, estrella y aviso de vencimiento; la lista no carga miniaturas"),
                    ("ok", "Búsqueda sin acentos (nombre, archivo, nota y tags) con espera de 300 ms y atajo ⌘K"),
                    ("ok", "Filtros: categoría y etiqueta (chips en carrusel con flechas), favoritos y por vencer (se combinan y viajan en la URL)"),
                    ("ok", "Avisos (toast) compactos que se cierran a los 7 s y se pausan con el ratón"),
                    ("ok", "Orden (recientes, nombre sin acentos, vencimiento) y vista cuadrícula/lista que se recuerda"),
                    ("ok", "15 documentos por carga + botón «Cargar más» (con los mismos filtros) y contador; la URL guarda las páginas cargadas (`?page=N`)"),
                    ("ok", "Estado «sin resultados» con «Limpiar filtros» y lista vacía con botón de subir")],
                   "frontend/src/Pages/Documents/Index.vue · FilterBar.vue · Flujo §4"),
            screen("doc-subir", "Subir documento", "Modal con arrastrar y soltar", "ok",
                   [("ok", "Elegir o arrastrar el archivo (la cámara llega con la app móvil)"),
                    ("ok", "Nombre automático, categoría (stickers), tags (chips), nota y vencimiento"),
                    ("ok", "Validar tipo real, 25 MB, HEIC→JPEG (navegador y servidor)"), ("ok", "Reverso opcional siempre visible; bloqueado si el archivo no es foto"), ("ok", "Miniatura y sha256 al subir"),
                    ("ok", "Barra de progreso, aviso y registro de éxito/causa en la consola (navegador y servidor)")],
                   "frontend/src/Components/Documents/UploadModal.vue · Flujo §3 · Esquema §6"),
            screen("doc-detalle", "Detalle del documento", "Vista previa y acciones", "ok",
                   [("ok", "Vista previa: imagen, PDF incrustado (móvil: botón «Abrir PDF»), HEIC como JPEG"),
                    ("ok", "Descarga autenticada (siempre adjunto) y «Abrir en una pestaña nueva»"),
                    ("ok", "Categoría, tags, vencimiento, tamaño, fecha y archivo original; huella sha256 en «Detalles técnicos»"),
                    ("ok", "Marcar / quitar favorito"), ("ok", "Documento ajeno o inexistente → 404 (con aviso en el log)"),
                    ("ok", "Reverso de una foto: se voltea con un toque o deslizando (pista tenue «Toca para ver el reverso»); añadir, cambiar, descargar y quitar"),
                    ("ok", "Animación de carga (destello + anillo «Cargando documento…») mientras llega la imagen"),
                    ("ok", "Pantalla completa con botón abajo a la derecha (imagen, reverso y PDF), con una View Transition leve al abrir y cerrar")],
                   "frontend/src/Pages/Documents/Show.vue · Flujo §5"),
            screen("doc-editar", "Editar y reemplazar", "Metadatos o archivo", "ok",
                   [("ok", "Editar nombre, categoría, tags, nota y vencimiento (errores junto a cada campo)"),
                    ("ok", "Reemplazar archivo: mismas validaciones que la subida; conserva nombre, categoría, tags y nota"),
                    ("ok", "El archivo anterior se borra solo al confirmar la operación"),
                    ("ok", "Registro en consola de cada edición y reemplazo (éxito o causa)")],
                   "frontend/src/Components/Documents/EditDocumentModal.vue · ReplaceFileModal.vue · Flujo §5"),
            screen("doc-eliminar", "Mover a la papelera", "«¿Mover a la papelera?»", "ok",
                   [("ok", "Selección múltiple en la lista (cuadrícula y lista): «Seleccionar», casillas, barra inferior y confirmación en bloque"),
                    ("ok", "Diálogo de confirmación con el nombre del documento"),
                    ("ok", "Va a la papelera con archivos y etiquetas (30 días para restaurarlo)"),
                    ("ok", "Aviso «Documento movido a la papelera…» con botón «Deshacer» y registro en consola"),
                    ("ok", "Menú «⋯» en cada tarjeta (abrir, favorito, editar, papelera) y Mayús+clic para elegir un rango"),
                    ("ok", "Notas: selección múltiple y «Papelera» en bloque (también con «Deshacer»)")],
                   "frontend/src/Components/Ui/ConfirmDialog.vue · Flujo §5 · Spec 04"),
            screen("papelera", "Papelera", "/trash/ · 30 días", "ok",
                   [("ok", "Documentos y notas borrados, con «En la papelera desde…» y días que faltan"),
                    ("ok", "Restaurar · Eliminar definitivamente · Vaciar papelera (cada uno con confirmación, claro y oscuro)"),
                    ("ok", "A los 30 días se elimina solo (`make purge`, cron diario; también al abrir la papelera)"),
                    ("ok", "Selección múltiple: casillas, «Seleccionar todos» y barra para restaurar o eliminar en bloque"),
                    ("ok", "Enlace en el menú lateral y en la barra inferior del móvil")],
                   "frontend/src/Pages/Trash/Index.vue · Spec 04 D1-D5 · 4.7"),
        ],
    },
    {
        "id": "organizacion",
        "title": "Organizar y dividir",
        "desc": "Categorías por usuario (8 base con candado + propias) y etiquetas libres. Se gestionan en Ajustes → Organización.",
        "foot": "PRD §4.4 · Flujo §7 · Esquema §2.",
        "steps": [
            screen("org-categorias", "Categorías", "Por usuario, con candado", "ok",
                   [("ok", "Cada cuenta tiene sus 8 categorías base (bloqueadas) y su número de documentos"),
                    ("ok", "Candado: cerrado = no se puede eliminar; se abre y se cierra con un clic"),
                    ("ok", "Las base eliminadas se restauran (una o todas) y vuelven bloqueadas"),
                    ("ok", "Crear, renombrar y cambiar el color de cualquier categoría (8 colores pastel)"),
                    ("ok", "No admite nombres repetidos (compara también con la traducción)"),
                    ("ok", "Borrar con confirmación; con candado el botón se desactiva; con documentos pide «Mover sus documentos a…» y lo hace en un paso")],
                   "frontend/src/Components/Documents/OrganizationTab.vue · Esquema §2 Category"),
            screen("org-tags", "Etiquetas", "Libres, por usuario", "ok",
                   [("ok", "Lista con el número de documentos de cada una"),
                    ("ok", "Renombrar (sin repetir nombres) y borrar con confirmación (no borra documentos)"),
                    ("ok", "«Eliminar N etiquetas sin uso» de una vez"),
                    ("ok", "Filtro por etiqueta en la lista de documentos")],
                   "Esquema §2 Tag"),
        ],
    },
    {
        "id": "notas",
        "title": "Notas",
        "desc": "Notas independientes (con vencimiento y recordatorio), avisos y nota asociada a cada documento.",
        "foot": "PRD §4.3 · Flujo §6 · Spec 03 §11.",
        "steps": [
            screen("notas-lista", "Lista de notas", "Tarjetas, búsqueda y orden", "ok",
                   [
                    ("ok", "Tarjetas con título, primeras líneas y fecha de edición; «Cargar más» (15 por carga)"),
                    ("ok", "Búsqueda sin acentos en título y contenido (300 ms, ⌘K); orden por última edición o título A-Z"),
                    ("ok", "Estados vacío y «sin resultados» con «Borrar búsqueda»; la URL guarda búsqueda y orden"),
                   ],
                   "frontend/src/Pages/Notes/Index.vue · Spec 03 §5"),
            screen("notas-editor", "Crear / editar nota", "Modal: título + contenido", "ok",
                   [
                    ("ok", "«Nueva nota» y tocar una tarjeta abren el mismo modal; título obligatorio, contenido opcional (20 000 caracteres, con contador)"),
                    ("ok", "Errores junto al campo que se borran al corregir, sin toast de error repetido; aviso «Nota creada» / «Cambios guardados» (7 s)"),
                    ("ok", "Cerrar con cambios sin guardar pregunta «¿Descartar los cambios?»"),
                    ("ok", "Eliminar con confirmación: va a la papelera (30 días)"),
                    ("ok", "El texto se muestra siempre como texto (nada de HTML); los logs no guardan título ni contenido"),
                    ("ok", "Fecha de vencimiento y «Recordarme el» (fecha y hora) opcionales; un recordatorio pasado se rechaza; orden por vencimiento"),
                   ],
                   "frontend/src/Components/Notes/NoteModal.vue · Spec 03 D1-D8"),
            screen("notas-avisos", "Avisos", "Campana + /reminders/", "ok",
                   [
                    ("ok", "Campana en la cabecera con el número de avisos pendientes (notas y documentos)"),
                    ("ok", "Recordatorios (con «Entendido» y «Marcar todos»), Vencidos, Por vencer (≤ 30 días) y Próximos"),
                    ("ok", "Cada aviso abre su nota (modal) o su documento; al entrar, «Tienes N avisos pendientes»"),
                   ],
                   "frontend/src/Pages/Reminders/Index.vue · Spec 03 D9-D11"),
            screen("nota-documento", "Nota del documento", "Dentro del detalle", "ok",
                   [("ok", "Se edita desde «Editar» en el detalle del documento (campo «Nota»)"), ("ok", "No aparece en /notes; sí en la búsqueda de documentos")],
                   "Flujo §6 punto 3"),
        ],
    },
    {
        "id": "ajustes",
        "title": "Ajustes y cuenta",
        "desc": "Perfil, seguridad y administración de usuarios.",
        "foot": "PRD §4.1 · Flujo §7.",
        "steps": [
            screen("aj-perfil", "Perfil", "Nombre, idioma y tema", "ok",
                   [
                    ("ok", "Editar nombre"),
                    ("ok", "Idioma de la interfaz (ES/EN, guardado en el perfil)"),
                    ("ok", "Tema: Claro / Oscuro (perfil + navegador); sin elegir, el del navegador"),
                    ("ok", "«Instalar la app» (PWA): botón del navegador, pasos de iPhone o del menú; página «Sin conexión»"),
                   ],
                   "frontend/src/Pages/Settings/Index.vue"),
            screen("aj-notificaciones", "Notificaciones", "Push en este dispositivo", "wip",
                   [
                    ("ok", "Activar / desactivar / enviar una prueba; explica navegador no compatible, bloqueado o iPhone sin instalar"),
                    ("ok", "`send_reminders` envía «Recordatorio» / «Por vencer» una sola vez (cron cada 15 min; `make reminders`)"),
                    ("wip", "Entrega real sin probar fuera de la herramienta (spec 03 R6); falta el cron de producción (R7)"),
                   ],
                   "frontend/src/Components/Settings/NotificationsTab.vue · Spec 03 D12-D15"),
            screen("aj-seguridad", "Seguridad", "Email, contraseña, sesión", "ok",
                   [
                    ("ok", "Cambiar email (pide contraseña actual)"),
                    ("ok", "Cambiar contraseña con validadores"),
                    ("ok", "Elegir minutos de inactividad"),
                   ],
                   "frontend/src/Pages/Settings/Index.vue"),
            screen("aj-apariencia", "Apariencia", "Letra, contraste, animaciones", "ok",
                   [
                    ("ok", "Tema Automático / Claro / Oscuro (en Perfil)"),
                    ("ok", "Tamaño de letra normal, grande o muy grande"),
                    ("ok", "Alto contraste y animaciones activadas o desactivadas (se guardan en el navegador)")],
                   "frontend/src/Pages/Settings/Index.vue · composables/useAppearance.ts · Spec 04 4.17"),
            screen("aj-actividad", "Actividad", "Dispositivos e historial", "ok",
                   [("ok", "Dispositivos conectados («Este dispositivo»); cerrar uno o todos los demás, con confirmación"),
                    ("ok", "Historial: últimas 100 acciones (inicios de sesión, intentos fallidos, subidas, papelera…); 180 días"),
                    ("ok", "Enlace al documento o la nota si sigue existiendo")],
                   "frontend/src/Components/Settings/ActivityTab.vue · Spec 04 D6-D7"),
            screen("aj-usuarios", "Usuarios (admin)", "Crear cuentas", "ok",
                   [("ok", "Crear usuario con nombre (obligatorio), email y contraseña temporal"), ("ok", "Lista de usuarios"), ("ok", "Solo visible para admin"),
                    ("wip", "Contraseña temporal para otra cuenta: solo existe con DEBUG=True (apagada en producción)")],
                   "apps/users/views.py"),
        ],
    },
    {
        "id": "transversal",
        "title": "Transversal",
        "desc": "Lo que atraviesa todas las pantallas: navegación, idioma/tema y estados del sistema.",
        "foot": "Flujo §7b y §8 · UI/UX §5-6.",
        "steps": [
            screen("trans-nav", "Navegación", "Sidebar y barra inferior", "ok",
                   [
                    ("ok", "Sidebar (escritorio) y barra inferior (móvil)"),
                    ("ok", "Documentos · Notas · Ajustes"),
                    ("ok", "Estilo híbrido: ítem activo amarillo con sombra dura"),
                   ],
                   "frontend/src/Layouts/AppLayout.vue"),
            screen("trans-idioma-tema", "Idioma y tema", "Traducciones .po + claro/oscuro", "ok",
                   [
                    ("ok", "Interruptor solo Claro / Oscuro; arranca con el tema del navegador"),
                    ("ok", ".po por app (core, users, documents, notes) y $_() en Vue"),
                    ("ok", "Tokens claro/oscuro del estilo híbrido"),
                    ("ok", "Fuentes Space Grotesk e Inter empaquetadas"),
                   ],
                   "TRD §6 · UI/UX §2 y §6"),
            screen("trans-errores", "Estados del sistema", "403 · 404 · 500 · vacíos", "wip",
                   [
                    ("ok", "Páginas 403/404/500 con botón «Volver a Documentos» (la 404 también se ve en desarrollo)"),
                    ("ok", "Raíz «/»: al login sin sesión, a Documentos con sesión"),
                    ("ok", "Avisos de éxito y error (flash)"),
                    ("ok", "Estados vacíos de Documentos con botón de acción («Subir documento», «Limpiar filtros»)"),
                    ("ok", "Estado vacío de Notas con botón «Nueva nota»"),
                    ("ok", "Responsive revisado: todas las pantallas a 375, 768 y 1280 px, claro y oscuro (falta la pasada en inglés)"),
                   ],
                   "Flujo §7b"),
        ],
    },
    {
        "id": "cimientos",
        "title": "Cimientos técnicos (Fase 0.5)",
        "desc": "Primer bloque de código: la base sobre la que se construye todo lo demás.",
        "foot": "Spec 01 §7 · Plan Fase 0.5.",
        "steps": [
            screen("cim-convenciones", "Convenciones y CI", "Calidad desde el inicio", "wip",
                   [
                    ("ok", "CLAUDE.md"),
                    ("ok", "Makefile (make up, test, check, translations…)"),
                    ("ok", "ruff"),
                    ("todo", "ESLint"),
                    ("ok", "pytest + conftest.py"),
                    ("ok", "GitHub Actions (archivo creado; aún no ejecutado en GitHub)"),
                   ],
                   "Spec 01 §7.1"),
            screen("cim-build", "Versiones y build", "Producción segura", "ok",
                   [
                    ("ok", "Django 5.2 LTS · Inertia v2"),
                    ("ok", "django-vite + WhiteNoise (build de producción verificado con gunicorn)"),
                    ("ok", "Seguridad: DEBUG, SECRET_KEY, cookies, HSTS"),
                    ("ok", "ATOMIC_REQUESTS · axes por usuario + IP"),
                   ],
                   "Spec 01 §7.2"),
            screen("cim-i18n", "Traducciones por app", "gettext + .po", "ok",
                   [
                    ("ok", "locale/ en core, users, documents, notes"),
                    ("ok", "LOCALE_PATHS · APP_LOCALES · JS_INFO_DICT"),
                    ("ok", "Middleware de idioma + User.language"),
                    ("ok", "generate_i18n_js y extract_translations"),
                    ("ok", "vue-i18n retirado"),
                   ],
                   "TRD §6 · Spec 01 §7.3"),
            screen("cim-estilo", "Estilo híbrido", "Quiet Archive × DocuPunk", "wip",
                   [
                    ("ok", "Tokens claro/oscuro en variables CSS + Tailwind"),
                    ("ok", "useTheme: Claro/Oscuro y, sin elección, el del navegador"),
                    ("wip", "Componentes base: botón, tarjeta, sticker, input y select listos; chip y modal se crean al usarse"),
                   ],
                   "UI/UX v3 · Spec 01 §7.4"),
            screen("cim-app", "Capa de aplicación", "Patrón Corpus", "ok",
                   [
                    ("ok", "inertia_compat (flash de un solo uso)"),
                    ("ok", "Marshmallow para validar"),
                    ("ok", "Middleware de sesión corregido"),
                    ("ok", "POST /login unificado y páginas de error"),
                   ],
                   "Spec 01 §7.5"),
            screen("cim-archivos", "Archivos y tests", "Dependencias y pruebas", "ok",
                   [
                    ("ok", "pillow, pillow-heif, pypdfium2 instaladas (se usan en la Fase 2)"),
                    ("ok", "unaccent: migración + búsqueda con prueba"),
                    ("ok", "Tests: 37 backend + 8 frontend"),
                   ],
                   "Spec 01 §7.6-7.7"),
        ],
    },
    {
        "id": "despues",
        "title": "Después (móvil y mejoras)",
        "desc": "Pospuesto hasta cerrar la arquitectura base y que la app funcione bien en local.",
        "foot": "Plan Fase 5 · Futuras mejoras.",
        "steps": [
            screen("des-movil", "App móvil (Capacitor)", "Android / iOS", "later",
                   [("later", "Cámara nativa para subir"), ("later", "Pull-to-refresh y swipe actions"), ("later", "Haptics y safe areas"), ("later", "Carpeta mobile/")],
                   "Plan Fase 5"),
            screen("des-recordatorios", "Recordatorios de vencimiento", "Email / push", "later",
                   [("ok", "Aviso push al vencer y en /reminders/ (spec 03)"), ("later", "Email 30/15/7 días antes")],
                   "Futuras mejoras"),
            screen("des-papelera", "Exportar y versiones", "No perder documentos", "later",
                   [("ok", "Papelera con retención de 30 días (hecha, spec 04)"), ("ok", "Copias de seguridad: `make backup` (pg_dump → bucket de respaldo en R2, retención 30 días) y `make restore`"), ("later", "Programar el cron y ensayar con el bucket real"), ("later", "Exportar todo en ZIP"), ("later", "Versionado de reemplazos")],
                   "Futuras mejoras"),
            screen("des-seguridad", "Seguridad extra", "2FA, biometría, cifrado", "later",
                   [("later", "2FA (TOTP)"), ("later", "Biometría en móvil"), ("later", "Cifrado propio de la aplicación"), ("later", "Auditoría de accesos")],
                   "Futuras mejoras · TRD §5"),
            screen("des-mejoras", "Ronda de mejoras (tras la etapa visual)", "Revisar con pantallas reales", "later",
                   [("later", "Probar la interfaz con datos reales y pulir diseño y experiencia"), ("later", "Añadir capturas reales a este tablero"), ("later", "Registrar los cambios en el brief de UI/UX")],
                   "Plan Fase 4.5"),
            screen("des-comercial", "Versión comercial", "Si el uso personal funciona bien", "later",
                   [("later", "Registro y recuperación de contraseña"), ("later", "Planes, cuotas y cobro"), ("later", "Términos, privacidad, eliminar cuenta")],
                   "Futuras mejoras"),
        ],
    },
]

# Cables entre pantallas (si se escribe `edges` hay que listar TODOS, también los secuenciales).
SEQ = [(a["id"], b["id"]) for f in FLOWS if f["id"] in ("arranque", "cimientos") for a, b in zip(f["steps"], f["steps"][1:])]
EDGES = (
    [{"from": a, "to": b, "type": "sequence", "label": ""} for a, b in SEQ]
    + [
        {"from": "login", "to": "bloqueo", "type": "sequence", "label": "5 fallos"},
        {"from": "login", "to": "olvide", "type": "branch", "label": "olvidé mi contraseña"},
        {"from": "olvide", "to": "nueva-contrasena", "type": "sequence", "label": "enlace del correo"},
        {"from": "nueva-contrasena", "to": "login", "type": "branch", "label": "contraseña nueva"},
        {"from": "doc-lista", "to": "doc-subir", "type": "sequence", "label": "+ Subir"},
        {"from": "doc-subir", "to": "doc-detalle", "type": "sequence", "label": "se guarda"},
        {"from": "doc-detalle", "to": "doc-editar", "type": "sequence", "label": "Editar"},
        {"from": "doc-detalle", "to": "doc-eliminar", "type": "branch", "label": "Eliminar"},
        {"from": "doc-eliminar", "to": "papelera", "type": "sequence", "label": "a la papelera"},
        {"from": "org-categorias", "to": "org-tags", "type": "sequence", "label": ""},
        {"from": "notas-lista", "to": "notas-editor", "type": "sequence", "label": "+ Nueva"},
        {"from": "aj-perfil", "to": "aj-seguridad", "type": "sequence", "label": ""},
        {"from": "aj-seguridad", "to": "aj-actividad", "type": "sequence", "label": ""},
        {"from": "aj-actividad", "to": "aj-usuarios", "type": "sequence", "label": "admin"},
        # cruces entre flujos
        {"from": "arr-abrir", "to": "login", "type": "branch", "label": "abrir la app"},
        {"from": "login", "to": "doc-lista", "type": "branch", "label": "login correcto"},
        {"from": "sesion-expirada", "to": "login", "type": "branch", "label": "vuelve a entrar"},
        {"from": "doc-lista", "to": "org-categorias", "type": "branch", "label": "gestionar"},
        {"from": "doc-detalle", "to": "nota-documento", "type": "branch", "label": "nota"},
    ]
)

# Posiciones iniciales: una fila por flujo, con margen amplio a la izquierda y arriba para poder
# arrastrar las pantallas hacia cualquier lado. El tablero no limita el movimiento (ver postprocess.py).
X0, Y0, DX, DY = 420, 260, 620, 690
POSITIONS = {
    st["id"]: {"x": X0 + DX * si, "y": Y0 + DY * fi, "w": 504}
    for fi, f in enumerate(FLOWS)
    for si, st in enumerate(f["steps"])
}

model = {
    "version": 2,
    "brand": "DocVault",
    "title": "DocVault · funcionalidades básicas",
    "boardId": "dockvault-funcionalidades",
    "flows": FLOWS,
    "edges": EDGES,
    "positions": POSITIONS,
}

if __name__ == "__main__":
    out = sys.argv[1]
    json.dump(model, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{out}: {len(FLOWS)} flujos, {sum(len(f['steps']) for f in FLOWS)} pantallas, {len(EDGES)} cables (actualizado {ACTUALIZADO})")
