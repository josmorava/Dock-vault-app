# Esquema de Backend — DocVault

## 1. Apps Django

```
apps/
├── users/        # User, login/logout, perfil, ajustes, usuarios (admin)
├── documents/    # Document, Category, Tag
├── notes/        # Note
└── core/         # middlewares (idioma, sesión, props compartidas), páginas de error y bloqueo,
                  # cambio de idioma, decoradores y esquemas compartidos, comandos de traducciones,
                  # migración `unaccent` y (Fase 2) el helper de almacenamiento

utils/            # inertia_compat.py: render_inertia y share_flash (como Corpus App)
```

## 2. Modelos de datos

### users.User (custom, extiende AbstractUser)
| Campo | Tipo | Notas |
|---|---|---|
| id | UUID | PK |
| email | EmailField | unique, usado como username |
| name | CharField | |
| is_admin | Boolean | puede crear otros usuarios |
| session_timeout_minutes | Integer | default 30, configurable en ajustes |
| dark_mode_preference | CharField | `light` / `dark`; `system` (valor por defecto) significa «sin elegir: seguir al navegador» y la interfaz ya no lo ofrece como opción |
| language | CharField | `es` / `en-us`, default `es`; idioma de la interfaz (ver sección 8) |
| date_joined / last_login | DateTime | heredados de `AbstractUser` (no hay `updated_at`) |
| password, is_active, is_staff, is_superuser | — | heredados de `AbstractUser`; `is_superuser` cuenta como admin en la app |

### documents.Category
| Campo | Tipo | Notas |
|---|---|---|
| id | UUID | PK |
| code | SlugField | clave estable de las 8 categorías base (`identity`, `education`...); null en las que crea el usuario. Único por usuario (`owner`, `code`) cuando no es null |
| name | CharField | en las base sin renombrar es el **msgid en inglés** ("Identity") y se traduce al mostrarlo; si el usuario la renombra, el texto que escribió. Único por usuario sin distinguir mayúsculas |
| color | CharField | hex del relleno del **sticker**; siempre uno de los 8 de la paleta de `04-UIUX-Design-Brief.md` §2 (no se permiten colores libres) |
| owner | FK User | **obligatorio**: cada cuenta tiene sus propias categorías (al crearse recibe una copia de las 8 base) |
| is_locked | Boolean | candado cerrado = no se puede borrar. Las 8 base nacen bloqueadas; el usuario puede abrir y cerrar el candado de cualquiera |

`Category.display_name` devuelve `gettext(name)` solo si la categoría tiene `code` y su `name` sigue siendo el de fábrica; si el usuario la renombró (o es suya), se muestra tal cual. La plantilla de las 8 base vive en `apps/documents/categories.py` (`ensure_user_categories`); una señal `post_save` la copia a cada cuenta nueva.

### documents.Tag
| Campo | Tipo | Notas |
|---|---|---|
| id | UUID | PK |
| name | CharField | único por usuario |
| owner | FK User | |

### documents.Document
| Campo | Tipo | Notas |
|---|---|---|
| id | UUID | PK |
| owner | FK User | índice, aislamiento de datos |
| name | CharField | nombre visible |
| original_filename | CharField | nombre del archivo tal como se subió |
| file | FileField | storage backend S3 (R2) |
| back | FileField (null) | reverso opcional de una foto (paso 2.10): JPEG de hasta 2400 px sin metadatos; solo si el archivo es JPG, PNG o HEIC |
| thumbnail | FileField (null) | miniatura JPEG generada al subir (imágenes, HEIC, primera página de PDF y de Word/Excel —`.docx`, `.xlsx`, `.doc`, `.xls`— con LibreOffice); null si no se pudo |
| file_type | CharField | mime real detectado (magic bytes) |
| file_size | Integer | bytes |
| sha256 | CharField(64) | huella del archivo, calculada al subir (integridad y detección de duplicados) |
| category | FK Category | on_delete=RESTRICT (una categoría con documentos no se borra; borrar la cuenta sí borra categorías y documentos) |
| tags | M2M Tag | |
| note | TextField | nota asociada al documento, opcional |
| expiration_date | DateField (null) | fecha de vencimiento del documento (pasaporte, permiso…). En el MVP se muestra y se puede ordenar; los recordatorios llegan después |
| is_favorite | Boolean | default False |
| back | FileField (null) | reverso opcional (solo si el archivo es foto; spec 02 paso 2.10) |
| deleted_at | DateTime (null) | **papelera** (spec 04): con fecha, el documento está en la papelera. `objects` (manager por defecto) lo oculta en todas partes; `all_objects` lo ve. Se elimina para siempre a los 30 días (`TRASH_RETENTION_DAYS`) |
| created_at / updated_at | DateTime | |

Índices: `(owner, category)`, `(owner, created_at)`, `(owner, expiration_date)`, `(owner, is_favorite)`.

**Búsqueda (decisión):** en el MVP, `unaccent` + `icontains` sobre `name`, `original_filename`, `note` y nombres de tags (insensible a mayúsculas y acentos: "cedula" encuentra "Cédula"). Requiere `django.contrib.postgres` y una migración `UnaccentExtension()` (verificado: `unaccent` está disponible en la imagen `postgres:16-alpine`). Si la lista crece y se vuelve lenta, se añade `pg_trgm` con índice GIN. No se usa `SearchVector` porque stemmatiza por idioma y falla con contenido mixto español/inglés y con búsquedas parciales mientras se escribe.

### notes.Note (independiente)
| Campo | Tipo | Notas |
|---|---|---|
| id | UUID | PK |
| owner | FK User | |
| title | CharField(255) | obligatorio, sin espacios sobrantes |
| content | TextField | opcional, máx. 20 000 caracteres (se valida en Marshmallow) |
| due_date | Date (null) | vencimiento opcional; «por vencer» = ≤ 30 días (`apps/core/dates.py`) |
| remind_at | DateTime (null) | recordatorio opcional (se escribe en la hora de la app, America/Panama) |
| reminder_sent_at | DateTime (null) | cuándo se envió el push del recordatorio; se borra si cambia `remind_at` |
| reminder_seen_at | DateTime (null) | «Entendido» en `/reminders/`; se borra si cambia `remind_at` |
| due_notified_at | DateTime (null) | cuándo se avisó del vencimiento; se borra si cambia `due_date` |
| deleted_at | DateTime (null) | papelera, igual que en `Document` |
| created_at / updated_at | DateTime | |

Índices `(owner, -updated_at)`, `(owner, due_date)` y `(owner, remind_at)`. `Document` suma `expiry_notified_at` (igual que `due_notified_at`, se borra si cambia `expiration_date`).

### users.PushSubscription
| Campo | Tipo | Notas |
|---|---|---|
| id | UUID | PK |
| owner | FK User | |
| endpoint | URL(1000) | único; si otra cuenta suscribe el mismo navegador, pasa a esa cuenta |
| p256dh / auth | CharField | claves del navegador para cifrar el aviso |
| user_agent | CharField | para reconocer el dispositivo |
| created_at | DateTime | |

Se borra cuando el servicio de push responde 404/410.

### users.Activity (spec 04)
| Campo | Tipo | Notas |
|---|---|---|
| id | BigAuto | PK |
| owner | FK User | |
| action | CharField | código (`login`, `document_uploaded`, `note_trashed`…; lista en `users/activity.py`); el texto se traduce al mostrarlo |
| target_kind / target_id / target_name | Char / UUID (null) / Char | sobre qué (documento, nota o usuario); el nombre se copia para que siga legible si se borra |
| device / ip | Char / GenericIP (null) | «Chrome · macOS» y la IP (`USE_X_FORWARDED_FOR` detrás del proxy) |
| created_at | DateTime | índice `(owner, -created_at)`; se borra a los 180 días (`ACTIVITY_RETENTION_DAYS`) |

Nunca guarda contenido ni contraseñas. Se ven las últimas 100 en Ajustes → Actividad.

### users.UserSession (spec 04)
| Campo | Tipo | Notas |
|---|---|---|
| id | BigAuto | PK |
| session_key | Char único | la sesión de Django de ese navegador |
| owner | FK User (`devices`) | |
| user_agent / ip | Char / GenericIP | para mostrar el dispositivo |
| created_at / last_seen | DateTime | `last_seen` se actualiza como máximo una vez por minuto |

Se crea al iniciar sesión (señal `user_logged_in`) y se borra al cerrarla. Al listar se descartan las caducadas, inactivas o invalidadas por un cambio de contraseña. Texto plano: se muestra siempre como texto (nunca `v-html`). Los logs guardan solo el `id` y el largo, nunca el título ni el contenido.

## 3. Reglas de negocio / permisos
- Todo queryset filtra siempre por `owner=request.user` — ningún endpoint debe permitir acceso cruzado entre usuarios (verificado con tests de permisos).
- Las categorías son **por usuario**: nadie ve ni toca las de otro. Una categoría con candado cerrado o con documentos no se puede borrar; las base borradas se pueden restaurar.
- Eliminar un documento o una nota lo **mueve a la papelera** (`deleted_at`). El borrado definitivo (desde la papelera, al vaciarla o a los 30 días con `purge_trash`) borra el registro y, al confirmar la transacción, todos sus archivos. Al borrar una categoría, sus documentos en la papelera pasan a «Otros». Los conteos y «etiquetas sin uso» solo miran documentos activos.
- Reemplazo de archivo en edición borra el archivo anterior del storage tras confirmar el nuevo upload.

## 4. Endpoints/Rutas Inertia (equivalentes REST internos)

| Método | Ruta | Acción |
|---|---|---|
| GET | `/login` | página login |
| POST | `/login` | autenticar. **Decisión:** esta es la ruta definitiva (hoy el código usa `/login/submit`; se unifica en la Fase 0.5). Un login fallido redirige a `GET /login` con el error en el flash, para que recargar no dé 405 |
| POST | `/logout` | cerrar sesión |
| GET | `/documents` | listado + filtros (`?q=&category=&tag=&favorite=1&expiring=1&sort=recent\|name\|expiration&page=N`). `q` busca en nombre, archivo, nota y etiquetas con `unaccent`; un UUID mal escrito en `category`/`tag` o un `sort` desconocido se ignora (nunca da error). `sort=name` ordena con la intercalación ICU `es-x-icu` (`core/collation.py`: sin mayúsculas ni tildes y «ñ» tras «n»; la de por defecto de Postgres pone «Cédula» después de «Contrato»); `sort=expiration` deja los que no tienen fecha al final. 15 documentos por carga («Cargar más» pide `page=N` como recarga parcial y lo escribe en la URL; una carga completa con `?page=N` trae las N primeras páginas, máx. 10, para volver a la lista tal como estaba); responde `documents` (con `merge` y `match_on=id`), `pagination` (`page`, `has_next`, `total` = coincidencias), `filters` (los filtros ya normalizados), `categories`, `tags` (con `count`), `tag_suggestions` y `upload_limits`. La vista cuadrícula/lista es una preferencia del navegador, no un parámetro |
| POST | `/documents` | crear documento (multipart) |
| GET | `/documents/:id/` | detalle (página `Documents/Show`: datos, `sha256` y qué vista previa admite: `image`, `pdf` o ninguna) |
| PUT | `/documents/:id/` | editar nombre, categoría, etiquetas, nota y vencimiento (cuerpo JSON; fecha vacía = sin vencimiento; errores con prefijo `edit.`). Registra los campos cambiados |
| POST | `/documents/:id/replace` | reemplazar archivo (multipart `file`): mismas validaciones que la subida; conserva nombre, categoría, etiquetas y nota; rechaza el mismo archivo (`same_file`) y avisa si ya existe como otro documento. Los archivos nuevos llevan nombres únicos y los anteriores se borran con `transaction.on_commit` |
| GET | `/documents/:id/download` | descarga autenticada, siempre `attachment` con el nombre original limpio (redirige a URL firmada de 5 min en R2; streaming en local). Queda en el log |
| GET | `/documents/:id/file` | vista en línea solo de imagen y PDF (un HEIC se entrega como su JPEG de vista previa); Word/Excel/.doc/.xls responden como descarga. Es la única ruta con `X-Frame-Options: SAMEORIGIN` (para incrustar el PDF); el resto de la app usa `DENY` |
| GET · POST · DELETE | `/documents/:id/back` | reverso: ver (o `?download=1`), añadir o cambiar (solo fotos), quitar. Solo el dueño; ajeno → 404 |
| GET | `/documents/:id/thumbnail` | miniatura **solo para el dueño con sesión iniciada** (misma regla que el archivo: bucket privado, URL firmada o streaming; `Cache-Control: private, no-store`; ajeno → 404) |
| POST | `/documents/:id/favorite` | alterna favorito (sin aviso; la interfaz muestra el estado) |
| DELETE | `/documents/:id/` | mover a la papelera (tras confirmar en la interfaz); archivos y etiquetas se conservan; responde 303 al listado |
| POST | `/settings/categories` | crear categoría (JSON: nombre 1-80 y uno de los 8 colores pastel). Rechaza nombres repetidos (sin distinguir mayúsculas; se compara con el nombre y con su traducción). Errores con prefijo `org_category.` |
| PUT | `/settings/categories/:id` | renombrar / cambiar color (cualquiera de las del usuario, también las base; una ajena responde 404) |
| PUT | `/settings/categories/:id/lock` | cerrar o abrir el candado (JSON `{locked: bool}`; sin aviso, la interfaz muestra el estado) |
| DELETE | `/settings/categories/:id` | borrar; se rechaza si tiene el candado cerrado («Esta categoría está bloqueada…», causa `locked`). Si tiene documentos, el cuerpo JSON `{move_to: <id>}` (otra categoría del usuario) los mueve y la borra en un paso; sin `move_to` válido se rechaza (causa `has_documents`) |
| POST | `/settings/categories/restore` | restaurar categorías base borradas (JSON `{code?}`: una o todas); vuelven con el candado cerrado; si el nombre ya lo usa otra categoría, se rechaza |
| PUT | `/settings/tags/:id` | renombrar etiqueta (1-50 caracteres; rechaza una que ya exista; errores con prefijo `org_tag.`) |
| DELETE | `/settings/tags/:id` | borrar etiqueta (se quita de los documentos, que no se borran) |
| DELETE | `/settings/tags/unused` | borrar todas las etiquetas del usuario que no usa ningún documento |
| GET | `/notes/` | listado (`?q=&sort=recent\|title\|due&page=N&open=<id>`; `q` busca en título y contenido con `unaccent`; un `sort` desconocido se ignora; `open` abre esa nota, solo si es del usuario) con «Cargar más» de 15 |
| POST | `/notes/` | crear nota (JSON `{title, content, due_date, remind_at}`; fechas vacías = sin fecha; un recordatorio pasado se rechaza con causa `reminder_in_past`; errores con prefijo `note.`) |
| GET | `/reminders/` | página de avisos: `reminders`, `expired`, `soon`, `upcoming` (máx. 20). Toda página recibe además `reminders_count` (campana) |
| POST | `/reminders/notes/:id/seen` | «Entendido» en un recordatorio (ajeno → 404) |
| POST | `/reminders/seen` | marcar todos los recordatorios que llegaron |
| POST | `/notifications/subscribe` | guardar este navegador para push (JSON `{endpoint, keys: {p256dh, auth}}`; solo `https://`) |
| POST | `/notifications/unsubscribe` | darlo de baja (solo los del usuario) |
| POST | `/notifications/test` | enviar un aviso de prueba a sus dispositivos |
| GET | `/sw.js` | service worker de los avisos y de la página sin conexión (público, `Service-Worker-Allowed: /`, `no-cache`; solo guarda en caché `/offline`) |
| PUT | `/notes/:id/` | editar nota (ajena → 404) |
| DELETE | `/notes/:id/` | mover la nota a la papelera (ajena → 404) |
| GET | `/trash/` | papelera: `items` (documentos y notas, más recientes primero, máx. 200, con `days_left`) y `retention_days`. Al abrirla elimina lo vencido |
| DELETE | `/trash/` | vaciar la papelera (definitivo) |
| POST | `/trash/:kind/:id/restore` | restaurar (`kind` = `document` o `note`; ajeno o activo → 404) |
| DELETE | `/trash/:kind/:id` | eliminar para siempre, con sus archivos |
| POST | `/trash/bulk` | selección múltiple: JSON `{action: "restore"\|"delete", items: [{kind, id}]}`; solo lo propio y lo que está en la papelera (lo demás se ignora); máx. 200; aviso con el conteo |
| GET/POST | `/forgot-password` | «Olvidé mi contraseña»: GET página (`?sent=1` muestra la confirmación), POST JSON `{email}` → correo con el enlace si hay cuenta; respuesta siempre igual; límite por correo e IP |
| GET/POST | `/reset-password/<uid>/<token>` | GET: `valid` (enlace bueno o no); POST JSON `{new_password, new_password_confirmation}` → cambia la contraseña, cierra las sesiones, levanta el bloqueo y vuelve al login |
| POST | `/notes/bulk-trash` | igual que el de documentos, para notas: JSON `{ids: [...]}` → papelera; el aviso (`flash.undo`) lleva lo movido para «Deshacer» (restaura con `/trash/bulk`) |
| POST | `/documents/bulk-trash` | selección múltiple: JSON `{ids: [...]}` → papelera; solo los propios; máx. 200; vuelve a la lista de donde vino (conserva filtros) |
| POST | `/settings/devices/:id/signout` | cerrar la sesión de otro dispositivo (el actual → 404) |
| POST | `/settings/devices/signout-others` | cerrar todas las demás sesiones |
| POST | `/settings/users/:id/password` | **TEMPORAL (spec 04 D8):** el admin pone una contraseña temporal (JSON `{password}`; errores `reset_<id>.password`; cierra sus sesiones). 404 si está apagado: solo se enciende con `DEBUG=True` |
| GET | `/manifest.webmanifest` | manifiesto de la app instalable (traducido; inicio `/documents/`) |
| GET | `/offline` | página «Sin conexión» que guarda el service worker (pública, sin datos) |
| GET | `/settings` | página ajustes (`?tab=` guarda la pestaña; las acciones de Ajustes vuelven a la misma pestaña); incluye `org_categories` y `org_tags` (con su número de documentos) y `sticker_colors` para la pestaña Organización, `push` (`public_key` VAPID, vacía si el servidor no tiene claves, y `devices`), `devices` (dispositivos conectados), `activity` (últimas 100) y `admin_password_reset` |
| PUT | `/settings/profile` | nombre, idioma (`language`) y tema (`theme` → `dark_mode_preference`) |
| POST | `/i18n/language` | fija el idioma (cookie `user_language`; y `User.language` si hay sesión) |
| PUT | `/settings/email` | cambiar email (requiere password) |
| PUT | `/settings/password` | cambiar password (no cierra la sesión actual) |
| PUT | `/settings/session` | minutos de inactividad del usuario (5 a 480) |
| GET | `/locked` | página «Demasiados intentos» (django-axes redirige aquí tras 5 fallos) |
| POST | `/settings/users` | crear usuario (solo admin); `name` obligatorio (errores `new_user.name`) |

## 5. Middleware de expiración de sesión
- Middleware custom `SessionActivityMiddleware`: en cada request autenticado, compara `now - last_activity` (guardada **en la sesión**, no en la tabla de usuarios) contra `session_timeout_minutes`; si excede, hace `logout()` y redirige a `/login` con el mensaje traducido "Tu sesión expiró" (`share_flash`). Actualiza `last_activity` como máximo una vez por minuto (no en cada request). `SESSION_COOKIE_AGE` fija el máximo absoluto de la sesión (ver `02-TRD.md` §4).

## 6. Storage helper (`core/storage.py`)
- Wrapper sobre `django-storages` para:
  - Generar key de archivo (`{user_id}/{document_id}/{filename}`).
  - Generar URL firmada de descarga (expira en 5 min).
  - Validar tipo real de archivo (`python-magic`) contra whitelist.
  - Calcular `sha256` al subir.
  - **Generar la miniatura** (JPEG, lado mayor 480 px) de forma síncrona al subir, sin Celery: imágenes con Pillow; **HEIC** con `pillow-heif` (se guarda también una versión JPEG para previsualizar); **PDF** (primera página) con `pypdfium2`. **Word/Excel** (`.docx`, `.xlsx`, `.doc`, `.xls`): 1.ª página con LibreOffice headless (`core/libreoffice.py`: perfil sin macros ni enlaces externos, filtro de entrada fijo, 60 s máx.); si falla, `.docx`/`.xlsx` se dibujan con Pillow (primeros párrafos o filas; letra DejaVu Sans) y `.doc`/`.xls` quedan con el icono. `manage.py make_thumbnails` crea las que falten; con `--office` rehace las de Word/Excel. Prueba de concepto hecha en Docker arm64: HEIC → JPEG en ~25 ms, PDF → JPEG en ~10 ms, sin paquetes del sistema. Se descarta PyMuPDF por su licencia AGPL.
  - Borrar archivo y miniatura del bucket al eliminar/reemplazar documento.

## 7. Seed inicial
- Las 8 categorías base se copian a **cada cuenta** al crearla (señal `post_save`) con `is_locked=True`. `manage.py seed_categories` da a cada usuario las que le falten (idempotente; repara cuentas antiguas) y las crea por `code` con el nombre en inglés como msgid (`identity` → "Identity", etc.; ver `01-PRD.md` §4.4). `manage.py make_thumbnails` genera las miniaturas que falten.

## 8. Internacionalización (`.po`)
- `LANGUAGE_CODE="es"`, `LANGUAGES=[("es","Español"),("en-us","English")]`, `USE_I18N=True`.
- **Cada app tiene su propio apartado de traducciones** (patrón Corpus/Legalys): `apps/users/locale`, `apps/documents/locale`, `apps/notes/locale` y `apps/core/locale`, cada uno con `es/LC_MESSAGES/django.po` y `djangojs.po`. `LOCALE_PATHS = [BASE_DIR/"locale"]` + bucle sobre `APP_LOCALES = ["core","users","documents","notes"]`; `JS_INFO_DICT["packages"]` lista las mismas apps. Los textos compartidos (botones comunes, navegación, errores) van en `core`.
- Middleware de idioma (en `apps/core`, patrón de `CorePropsMiddleware` de Corpus) que activa el idioma por prioridad: `?lang=` → `User.language` (si hay sesión) → cookie `user_language` → `Accept-Language` → `es`. Comparte el idioma activo como prop de Inertia (`locale`) y la plantilla base escribe `window.__DJANGO_LANG__`.
- Todo mensaje de vistas/validaciones/correos usa `gettext` / `gettext_lazy`, con el msgid en inglés. Modelos: `verbose_name` y `choices` con `gettext_lazy`.
- Archivos por app: `django.po` (backend y plantillas de esa app) y `djangojs.po` (frontend de las pantallas de esa app; la correspondencia carpeta de frontend → app está en `02-TRD.md` §6). Los `.mo` y el catálogo JS generado no se versionan.
- Comandos: `makemessages -l es` (dentro de cada app), `manage.py extract_translations` (extrae `django.po` y `djangojs.po` de cada app; implementado), `compilemessages` (raíz), `generate_i18n_js` (portado de Corpus). La imagen Docker incluye `gettext`.
- Reemplaza a `vue-i18n`: se eliminan `src/i18n.ts`, `src/i18n/locales/*` y el idioma en `localStorage`.
- Detalle del frontend y el flujo de trabajo: `02-TRD.md` §6.
