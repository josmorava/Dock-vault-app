# TRD — DocVault
Technical Requirements Document · v2 (2026-11-18)

> Este documento es la fuente de verdad técnica. Si otro documento de `docs/` lo contradice, manda este.
> Referencia de arquitectura: **Corpus App** (la más reciente de la familia Legalys). Cuando haya duda sobre cómo hacer algo, se copia el patrón de Corpus App; Legalys App es referencia secundaria (PWA/push, 2FA, auditoría, suscripciones).
> Lo marcado **[Pendiente]** es una decisión abierta, no un requisito.

## 1. Stack tecnológico

| Capa | Tecnología | Notas |
|---|---|---|
| Backend | Python 3.12+ · Django **5.2 LTS** | Mantener siempre una versión con parches de seguridad |
| Puente Backend↔Frontend | Inertia.js **v2**: `inertia-django` 2.x + `@inertiajs/vue3` 2.x | Sin API REST separada. Capa `utils/inertia_compat.py` (`render_inertia`, `share`, `share_flash`) como en Corpus |
| Frontend | Vue 3 (Composition API) + TypeScript | |
| Estilos | Tailwind CSS 3.4 + variables CSS | Estilo **híbrido Quiet Archive × DocuPunk** con modo claro y oscuro; tokens semánticos definidos en `04-UIUX-Design-Brief.md` §2. Fuentes Space Grotesk e Inter empaquetadas con la app |
| Build frontend | Vite 8 (Node 22 en Docker) | Integrado con Django mediante **`django-vite`** (manifest) |
| Servir estáticos | WhiteNoise | Evita depender de otro servidor para JS/CSS |
| Validación de datos | Marshmallow 4 (`serializers.py` por app) | Mismo patrón que Corpus; sin DRF |
| **Traducciones** | **`gettext` de Django + archivos `.po`** (ver §6) | Reemplaza a `vue-i18n` |
| Base de datos | PostgreSQL 16+ | Con ICU (orden alfabético español `es-x-icu`; viene en la imagen oficial y en Neon/Supabase) |
| Storage de archivos | Cloudflare R2 (S3-compatible, plan gratuito de 10 GB) vía `django-storages` | En desarrollo local: disco (`USE_S3_STORAGE=False`) |
| Auth | Django auth por sesión + `django-axes` (límite de intentos) + Argon2 | |
| Lint / formato | `ruff` (Python), ESLint + `vue-tsc` (frontend) | |
| Errores en producción | Sentry | |
| Avisos push | Web Push con VAPID vía `pywebpush` 2.5 + service worker `/sw.js` | Sin servicios de pago (usa el push del navegador). Claves `VAPID_PUBLIC_KEY`/`VAPID_PRIVATE_KEY`/`VAPID_SUBJECT` (ver §7). Spec 03 §11 |
| Mobile wrapper | Capacitor (versión estable vigente al iniciar la Fase 5) | **Pospuesto** hasta cerrar la arquitectura base |
| Contenedores | Docker + Docker Compose | Puertos de desarrollo: app (Django) en **8010**, Vite en 5173, PostgreSQL en 5432 |
| Repositorio | GitHub `josmorava/Dock-vault-app`, ramas `develop` y `main` | Hoy es **público** → ver §9 |

## 2. Arquitectura general

```
┌──────────────┐      HTTPS       ┌───────────────────┐      S3 API      ┌─────────────┐
│ Vue 3 + TS   │ ───────────────► │ Django + Inertia  │ ───────────────► │Cloudflare R2│
│ (navegador;  │ ◄─────────────── │     Backend       │ ◄─────────────── │ (archivos)  │
│  Capacitor   │   Inertia pages  └───────────────────┘                  └─────────────┘
│  más adelante)│                          │
└──────────────┘                           ▼
                                    ┌─────────────┐
                                    │ PostgreSQL  │
                                    └─────────────┘
```

- Django devuelve "páginas" Inertia (JSON con props) y Vue las renderiza. Mismo patrón que Corpus App.
- **Acceso a archivos (regla única):** todo acceso pasa por una vista autenticada que comprueba que el documento pertenece al usuario.
  - En producción/pruebas con R2: la vista responde con **redirección a una URL firmada de ~5 minutos**.
  - En desarrollo local sin S3: la vista **entrega el archivo en streaming** autenticado (`FileResponse`).
  - El bucket es siempre privado; nunca hay URL pública directa.
  - **Única excepción a «archivos solo por vistas autenticadas»:** el enlace temporal (`/s/<token>`). El token es la credencial (solo se guarda su hash), el archivo sale por streaming de la app —nunca una URL de R2—, con `noindex`, `no-store` y `no-referrer`, y la página enseña el documento (foto con reverso, zoom y giro; PDF en la página; Word/Excel con su icono) por `/s/<token>/view` y `/back`, que **no cuentan como descarga**; solo `/s/<token>/file` descuenta del máximo, y un enlace sin descargas deja de servir también la vista. Con contraseña, nada se sirve hasta acertarla: queda una cookie firmada de 30 min (`dv_share`, HttpOnly, limitada a esa ruta y atada al enlace).

## 3. Estructura del repositorio

La raíz del repo (`Dock-vault-app/`) contiene la carpeta del proyecto `dock-vault/`:

```
Dock-vault-app/
└── dock-vault/
    ├── docs/                      # esta documentación (versionada; sin credenciales)
    ├── backend/
    │   ├── config/                 # settings, urls, wsgi
    │   ├── apps/                   # cada app lleva su propia carpeta locale/ (ver §6)
    │   │   ├── users/              # auth, perfil, ajustes de cuenta, idioma
    │   │   │   └── locale/es/LC_MESSAGES/{django,djangojs}.po
    │   │   ├── documents/          # Document, Category, Tag
    │   │   │   └── locale/es/LC_MESSAGES/{django,djangojs}.po
    │   │   ├── notes/              # Note
    │   │   │   └── locale/es/LC_MESSAGES/{django,djangojs}.po
    │   │   └── core/               # middlewares, storage helper, textos compartidos
    │   │       └── locale/es/LC_MESSAGES/{django,djangojs}.po
    │   ├── utils/                  # inertia_compat (render_inertia, share_flash) como Corpus
    │   │                           # (decoradores y esquemas Marshmallow compartidos viven en apps/core/)
    │   ├── locale/                 # solo textos globales que no pertenecen a ninguna app
    │   ├── manage.py
    │   ├── requirements.txt
    │   └── Dockerfile
    ├── frontend/
    │   └── src/
    │       ├── Pages/              # páginas Inertia
    │       ├── Components/         # DocumentCard, UploadModal, FilterBar...
    │       ├── Layouts/            # AppLayout, AuthLayout
    │       ├── composables/        # useTheme, useGettext...
    │       └── main.ts
    ├── mobile/                     # Capacitor (android/ ios/) — se crea en la Fase 5
    ├── docker-compose.yml
    ├── docker-compose.prod.yml     # se crea en la Fase 6
    └── .env                        # local, ignorado por git
```

Regla: **cada app es dueña de sus traducciones** (`apps/<app>/locale/`), igual que en Corpus App y Legalys App. Una app nueva se crea siempre con su carpeta `locale/es/LC_MESSAGES/` y se registra en la configuración (§6).

## 4. Seguridad
- **HTTPS obligatorio** fuera de desarrollo: `SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, HSTS y `SameSite=Lax`, activados cuando `DEBUG=False` (mismo bloque que Corpus). Si falta `DJANGO_SECRET_KEY` y `DEBUG=False`, la app **no arranca**.
- **Páginas de error:** `handler400/403/404/500` renderizan `Errors/Error` (título, mensaje y botón; la 500 sin detalles). Con `DEBUG=True` Django tapa la 404 con su página técnica, así que `BrandedNotFoundMiddleware` la sustituye por la de la app mientras `SHOW_ERROR_PAGES` esté activo (por defecto en desarrollo; nunca en producción). Para probar todo como en producción: `make prod-check` (gunicorn con `DEBUG=False` en http://localhost:8011).
- **URL secreta del admin** (como Legalys y Corpus): el panel de Django no cuelga de `/admin/` sino de `DJANGO_ADMIN_URL_PATH`, una cadena hexadecimal larga que solo está en el entorno (`config/admin_url.py`); `/admin/` responde 404. En desarrollo, si no se define, se usa `admin`; con `DEBUG=False` es **obligatoria** y debe ser hexadecimal de 16 a 64 caracteres (la app no arranca si falta o es débil). Generar: `python -c "import secrets; print(secrets.token_hex(16))"`.
- **Sesión:** `SESSION_COOKIE_AGE` fija el máximo absoluto de la sesión; el **timeout por inactividad** lo aplica un middleware que compara `now - last_activity` con `session_timeout_minutes` (default 30, editable en ajustes). `last_activity` se actualiza como máximo una vez por minuto para no escribir en BD en cada petición. Al expirar: `logout()` y redirección a `/login` con el mensaje traducido "Tu sesión expiró".
- CSRF nativo de Django + Inertia (cookie `XSRF-TOKEN`, cabecera `X-XSRF-TOKEN`).
- Contraseñas con Argon2.
- Límite de intentos con `django-axes` (5 fallos, bloqueo de 1 hora). Detrás de un proxy hay que configurar la IP real del cliente y bloquear por usuario + IP, para que 5 fallos de una persona no bloqueen a todas.
- `ATOMIC_REQUESTS=True`.
- Archivos: bucket privado, acceso solo según §2, validación según §5.
- Secretos únicamente en variables de entorno / `.env` (ignorado por git). **Nunca** credenciales dentro de `docs/` ni en ningún archivo versionado.
- **2FA (TOTP) hecho:** el secreto se guarda en la tabla de usuarios, cifrado (Fernet con una llave derivada de `DJANGO_SECRET_KEY`: **cambiar la clave después de activar cuentas deja inservibles los 2FA ya creados**, así que se fija antes de abrir el registro); los códigos de respaldo solo como huella; ningún dato de 2FA va a R2. Preparado para el cifrado de archivos en reposo y auditoría (ver `06-Futuras-Mejoras.md`) sin cambiar la arquitectura.

### Restablecer la contraseña por correo (spec 04 4.18)
- Token de Django (`default_token_generator`) en el enlace `/reset-password/<uid>/<token>`: **15 minutos** (`PASSWORD_RESET_TIMEOUT`) y **un solo uso** (depende del hash de la contraseña).
- **Sin enumeración:** «Olvidé mi contraseña» responde siempre lo mismo; si la cuenta no existe o está inactiva no se envía nada (queda en el log).
- **Correo con plantilla de marca:** `backend/templates/emails/password_reset.html` (HTML con tablas y estilos en línea, compatible con Gmail/Outlook/Hotmail, ancho 480 px, botón amarillo, texto de vista previa y enlace de respaldo) más versión en texto plano; los textos pasan por `gettext` y salen en el idioma de la cuenta. El icono de la app va **dentro del correo** como imagen en línea (`cid:`, `static/favicon/icon-192.png`), sin imágenes externas, así que no depende de ninguna URL ni la bloquea el cliente. Saluda con el nombre del usuario («Hola, Ana,») si lo tiene (Ajustes → Perfil).
- **Límite:** 3 solicitudes por hora por correo y 10 por IP (`PASSWORD_RESET_MAX_PER_EMAIL`/`_PER_IP`, caché de Django **compartida entre procesos**: `CACHES` usa `DatabaseCache` (tabla `django_cache` en PostgreSQL, creada por la migración `core.0002_cache_table`), así el límite cuenta igual con varios workers de gunicorn).
- Al restablecer: se cierran todas las sesiones de la cuenta, se levanta el bloqueo de django-axes y se anota en Ajustes → Actividad. La contraseña pasa por `validate_password`.
- El correo sale en el idioma de la cuenta (texto y HTML). Un fallo del servidor de correo se registra (ERROR) pero la persona no lo nota.

## 5. Storage de archivos — detalle
- Bucket privado en **Cloudflare R2** (un bucket distinto por entorno: desarrollo/pruebas y producción). Decisión del 2026-12-05: se elige R2 por su plan gratuito (10 GB, sin cobro por descargas, sin tarjeta para empezar); **Backblaze B2** queda como alternativa (mismo código, solo cambian las variables).
- `django-storages` (S3) con `AWS_QUERYSTRING_AUTH=True`, expiración de 300 s, `AWS_S3_REGION_NAME=auto` (R2 solo admite esa región) y firma `s3v4`; `AWS_S3_ENDPOINT_URL=https://<ID_DE_CUENTA>.r2.cloudflarestorage.com`. La clave es un token de R2 limitado a ese bucket.
- Key del archivo: `{user_id}/{document_uuid}/{filename_original}`; facilita el borrado por usuario.
- Límite por archivo: 25 MB (`MAX_UPLOAD_SIZE_MB`).
- Tipos permitidos: `.jpg .jpeg .png .heic .pdf .doc .docx .xls .xlsx`.
- **Validación de tipo real** (magic bytes con `python-magic`) en el backend; la extensión y el `content_type` del cliente no son de fiar.
- Los archivos Word/Excel (y cualquier tipo sin previsualización segura) se sirven **siempre como descarga** (`Content-Disposition: attachment`) y con `X-Content-Type-Options: nosniff`. Solo imágenes y PDF se muestran inline.
- **Miniaturas y previsualización:** se generan de forma síncrona al subir (sin Celery). Imágenes con Pillow; **HEIC** con `pillow-heif` (se convierte a JPEG porque los navegadores no lo muestran); **PDF** (primera página) con `pypdfium2`. **Word/Excel (.docx, .xlsx, .doc, .xls)**: **LibreOffice headless** (en la imagen del backend, ~500 MB; decisión del dueño del 2026-12-06) convierte solo la 1.ª página u hoja a PDF y se dibuja con `pypdfium2`. Cada conversión usa un perfil temporal con las macros desactivadas y los enlaces externos sin actualizar, un filtro de entrada fijo por extensión (un archivo ilegible falla en vez de abrirse como texto) y un límite de 60 s (se matan todos sus procesos). Si LibreOffice no está o falla, .docx/.xlsx usan una «hoja» dibujada con Pillow a partir de los primeros párrafos o filas (el XML se lee por trozos y se descarta si trae DOCTYPE/ENTITY; letra `fonts-dejavu-core`). Ajuste `OFFICE_THUMBNAILS_WITH_LIBREOFFICE` (activo por defecto). `make_thumbnails --office` rehace las ya creadas. Se descarta PyMuPDF por su licencia AGPL. Verificado en Docker arm64 (~25 ms HEIC, ~10 ms PDF, sin paquetes del sistema).
- **Búsqueda:** `unaccent` + `icontains` en el MVP (insensible a mayúsculas y acentos); `pg_trgm` más adelante si hace falta. No se usa `SearchVector` (ver `05-Esquema-Backend.md` §2). El **orden por nombre** usa `lower(unaccent(name))` y no el orden por defecto de la base (que ordena por bytes y deja las letras con acento al final); la «ñ» cuenta como «n».
- **Cifrado (decisión aprobada el 2026-11-20):** en el MVP los archivos viajan por HTTPS, viven en un bucket privado y se cifran en reposo con el cifrado del proveedor (Cloudflare R2 cifra todos los objetos y sus metadatos en reposo con AES-256 por defecto, sin configurar nada; en B2 habría que activar *Default Encryption* en el bucket). El cifrado propio de la aplicación (clave del usuario, "zero-knowledge") **no** forma parte del MVP; si algún día se adopta cambia la búsqueda, las miniaturas y la recuperación de cuenta, y se decide antes de abrir el producto a terceros.
- **Privacidad de archivos y miniaturas (regla):** ni los documentos ni sus miniaturas ni sus vistas previas son accesibles sin iniciar sesión. Se guardan en el bucket privado y solo se entregan por una vista autenticada que comprueba que el documento es del usuario que lo pide (URL firmada de ~5 minutos o streaming). Las respuestas llevan `Cache-Control: private, no-store` (sin caché compartida ni de proxy) y `X-Content-Type-Options: nosniff`; las miniaturas nunca se publican en rutas estáticas ni en el CDN. Un documento ajeno responde 404, igual que uno inexistente.
- Al eliminar o reemplazar un documento se borran sus archivos del almacenamiento con `transaction.on_commit` (si la petición se revierte, no se pierde nada). Un reemplazo guarda el archivo, la miniatura y la vista previa con **nombres únicos** (prefijo aleatorio): R2/S3 sobrescribe por defecto y, sin eso, el archivo nuevo podría pisar al anterior antes de confirmar; si el reemplazo falla a medias se borran solo los archivos nuevos que se alcanzaron a guardar.

## 6. Internacionalización y traducciones (archivos `.po`)

Se usa el sistema estándar de Django, igual que Corpus App y Legalys App. **No se usa `vue-i18n` ni se guardan textos de interfaz en el código del frontend.**

- **Idiomas:** `LANGUAGES = [("es", "Español"), ("en-us", "English")]`; idioma por defecto `es`. Añadir `it`/`pt` más adelante es solo agregar `.po` (ya existen en Corpus).
- **Convención de msgid:** el texto fuente va **en inglés** en el código (`_("Documents")`); el español vive en `locale/es/LC_MESSAGES/django.po`. Inglés no necesita catálogo (es el msgid).
- **Backend (Python):** `gettext` / `gettext_lazy` para mensajes de vistas y validaciones, `verbose_name`, `choices` y correos.
- **Plantillas Django:** `{% trans %}` / `{% blocktrans %}`.
- **Frontend (Vue/TS):** los textos usan `$_("...")` (y `$n_` para plurales), que envuelven `window.gettext` / `window.ngettext`, como Corpus. Se ofrece un composable `useGettext()` tipado para TypeScript.
- **Comentarios `#:` de los `.po`:** llevan solo el archivo (`#: frontend/src/Components/ThemeToggle.vue`), sin el número de línea (`--add-location=file`, como en Legalys): con el número, cualquier cambio de código movería líneas en todos los `.po`. Una prueba lo vigila.
- **Un apartado de traducciones por app (como Corpus/Legalys):** cada app tiene `apps/<app>/locale/<idioma>/LC_MESSAGES/django.po` (textos del backend y plantillas de esa app) y `djangojs.po` (textos del frontend de las pantallas que pertenecen a esa app). `locale/` en la raíz del backend queda solo para textos globales que no son de ninguna app.
- **A qué app pertenece cada texto del frontend:**

  | App | Archivos del frontend cuyos textos van en su `djangojs.po` |
  |---|---|
  | `core` | `Components/**` y `Layouts/**` compartidos, `composables/**`, navegación, selector de idioma/tema, toasts, páginas de error y mensajes comunes |
  | `users` | `Pages/Auth/**` (login) y `Pages/Settings/**` (ajustes) |
  | `documents` | `Pages/Documents/**` y los componentes propios del módulo (`DocumentCard`, `UploadModal`, `FilterBar`) |
  | `notes` | `Pages/Notes/**` |

  Un archivo Vue nuevo pertenece a la app de su funcionalidad; si lo usan dos o más apps, va a `core`.
- **Configuración** (igual que Corpus): `LOCALE_PATHS = [BASE_DIR / "locale"]` más un bucle sobre `APP_LOCALES = ["core", "users", "documents", "notes"]` que añade `apps/<app>/locale`; y `JS_INFO_DICT = {"packages": ("apps.core", "apps.users", "apps.documents", "apps.notes")}`. Al crear una app nueva se añade a ambas listas.
- **Catálogo JS:** el comando `generate_i18n_js` (portado de Corpus) junta los `djangojs.po` de todas las apps de `JS_INFO_DICT` en **un solo** archivo JS de catálogo. La plantilla base inyecta `window.__DJANGO_LANG__` y el tag `{% js_translation %}`.
- **Msgid repetidos:** si dos apps tienen el mismo msgid, Django los fusiona y gana el primero de `LOCALE_PATHS`. Por eso las palabras comunes ("Save", "Cancel", "Delete"…) viven solo en `core` y ninguna app las traduce de otra manera.
- **Extracción (implementada: `manage.py extract_translations`, `make messages`):** para `django.po` ejecuta `makemessages` dentro de cada app. Para `djangojs.po`, `xgettext` no lee los atributos de plantilla Vue (`:label="$_('Email')"`), así que el comando busca las llamadas `$_()`, `_()`, `$n_()` y `window.gettext()` con una expresión regular, las pasa a un JS mínimo por app (según la tabla anterior, sin perder el número de línea) y deja el resultado en `apps/<app>/locale/`, conservando lo ya traducido. Normaliza la cabecera del `.po` y el plural del español. Requiere `gettext` en la imagen Docker.
- **Reglas para que la extracción funcione:** el texto va como cadena literal (comillas simples o dobles, también dentro de atributos), **nunca** con acentos graves (`` `texto` ``) ni concatenado ni partido en varias líneas. Los textos con variables usan marcadores (`$_("%s documents")` o `interpolate`). En Python, los mensajes de Marshmallow se marcan con `gettext_noop("…")` y se traducen al armar la respuesta. `gettext.ts` y los `*.test.ts` se ignoran.
- **Selección del idioma activo (orden de prioridad):** parámetro `?lang=` → preferencia del usuario autenticado (`User.language`) → cookie `user_language` (visitantes, p. ej. login) → idioma del navegador (`Accept-Language`) → `es`.
- **Datos que se traducen al mostrarse:** las categorías predefinidas se guardan con un `code` estable y su nombre en inglés como msgid; la etiqueta se traduce al renderizar (mismo patrón que `document_types.py` en Legalys). Los nombres de categorías/tags creados por el usuario no se traducen.
- **Fechas, números y tamaños** se formatean según el idioma activo.
- **Flujo de trabajo:** extraer (por app) → traducir en el `.po` correspondiente → `compilemessages` (en la raíz del backend, encuentra todas las carpetas `locale/`) + `generate_i18n_js`. Los `.po` se versionan; los `.mo` y el JS generado **no** (están en `.gitignore`). La imagen Docker instala `gettext` y el build de despliegue ejecuta `compilemessages`.
- **Regla de calidad:** ningún texto visible al usuario puede quedar fijo en español o inglés dentro del código; el CI falla si `makemessages` deja cadenas nuevas sin entrada en el `.po`.

## 7. Despliegue

Dos etapas, porque el objetivo es empezar gratis o casi gratis:

| Etapa | Cuándo | Opciones |
|---|---|---|
| **Pruebas** | Datos ficticios | App en Render o Koyeb (plan gratuito, se duerme tras inactividad) · Postgres en Neon o Supabase · archivos en Cloudflare R2 |
| **Uso real** | Antes de subir cédulas/pasaportes reales | Un VPS barato (Hetzner u otro) con Docker Compose y Caddy para HTTPS, o Railway/Fly.io de pago mínimo · Postgres gestionado o en el mismo VPS con backups |

Los planes gratuitos cambian a menudo: verificar límites vigentes antes de contratar.

- **Backups (obligatorios antes de datos reales):** cron diario/semanal `pg_dump` → bucket R2 de backups, separado del de archivos (comparte los 10 GB gratuitos); retención 30 días; una prueba de restauración documentada. **Implementado (spec 04 §4.10):** `make backup` (`backup_db`: `pg_dump` formato custom → `BACKUP_BUCKET_NAME` o `backups/`; `--files` copia también los archivos al bucket de respaldo) y `make restore` (`restore_db`, exige `--yes`). El cron diario queda para el despliegue: `python manage.py backup_db --files`.
- **Variables de entorno** gestionadas en el proveedor; no hay plantilla versionada (el dueño copia su `.env` a mano a cada equipo).
- **Tareas periódicas (planificador propio):** `python manage.py run_scheduler` es un proceso de Python (sin cron del sistema ni Celery) que lanza `send_reminders` cada 15 min, `purge_trash` a las 03:00 y `backup_db --files` a las 03:30 (solo con `BACKUP_BUCKET_NAME`), en la hora de `TIME_ZONE`. **Debe haber una sola copia** (dos enviarían los avisos dos veces) y no recupera lo perdido si estuvo apagado. En compose es el servicio opcional `scheduler` (`make scheduler`); en producción, un proceso más junto a la web (Procfile/servicio «worker»). Alternativa equivalente: los «cron jobs» del proveedor o el `crontab` del VPS llamando a los mismos comandos (entonces no se arranca el planificador).
- **Avisos push (spec 03 D12):** los envía `send_reminders` (lo lanza el planificador). Las claves VAPID se generan **una vez por entorno** (el comando está en `.env.example`) y se guardan en las variables del proveedor; si se cambian, los dispositivos deben volver a activar las notificaciones. Push exige **HTTPS** (o `localhost`); en iPhone solo funciona con la app añadida a la pantalla de inicio (iOS 16.4+). Sin claves, la app funciona igual pero sin push.
- **Papelera y actividad (spec 04):** `python manage.py purge_trash` (lo lanza el planificador a diario) (elimina lo que lleva 30 días en la papelera y la actividad de más de 180). Detrás del proxy, `USE_X_FORWARDED_FOR=True` para registrar la IP real. **La contraseña temporal del admin solo existe con `DEBUG=True`**: con `DEBUG=False` queda apagada aunque `ALLOW_ADMIN_PASSWORD_RESET` diga lo contrario (comprobado con `check --deploy`).
- **App instalable (PWA):** manifiesto en `/manifest.webmanifest` y `/sw.js` en la raíz; requiere HTTPS (o `localhost`). El service worker solo guarda en caché la página `/offline`.
- **Correo (SMTP):** `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` y `SITE_URL` (base de los enlaces). Proveedor elegido: **Resend** por SMTP (`smtp.resend.com`, usuario `resend`, la clave de API como contraseña); requiere verificar un dominio (SPF/DKIM en el DNS) para enviar desde tu dirección. Sin `EMAIL_HOST` el correo se imprime en la consola (desarrollo). Las credenciales solo van en el `.env`.
- **Copias de seguridad con dos tokens:** el de la app lee/escribe el bucket de archivos; el de copias (`BACKUP_*`) solo escribe en `docvault-backups`. La copia de archivos lee con uno y escribe con el otro. Tras cambiar el `.env`, recrear el contenedor (`docker compose up -d backend`).
- **Dominio:** no requerido en la fase personal (sirve el subdominio del proveedor).

## 8. Flujo de ramas, CI y despliegue
- Se trabaja en `develop`. Cuando se cierran los cambios, `develop` se integra en `main`.
- **GitHub Actions** corre lint + tests en cada push y pull request (a `develop` y a `main`).
- **Solo `main` se despliega** (manual al principio; automático cuando el CI sea estable).

## 9. Repositorio público: reglas
Mientras el repositorio sea público:
- Ningún secreto, credencial, dato personal real ni archivo de usuarios en el repo. **Los archivos `.env` de cualquier tipo (`.env`, `.env.*`, `*.env`) están en `.gitignore`**: **no se versiona ninguna plantilla (tampoco `.env.example`)**: el dueño copia su `.env` a mano a cada equipo donde clone el repo. `docs/Access*` también está ignorado.
- Cualquier credencial que haya estado alguna vez en un commit se considera comprometida y se rota.
- **Decisión (2026-11-20):** el repositorio **se mantiene público hasta tener un producto final**. Mientras tanto, nada sensible entra al repo; los documentos de usuarios nunca se guardan en él (viven en el bucket y la base de datos). La contraseña de pruebas que estuvo en `Access.md` sigue en el historial público: se considera comprometida, se usa solo con datos de prueba y se cambia antes de desplegar.

## 10. Testing
- **Backend:** `pytest` + `pytest-django` con fixtures al estilo Legalys/Corpus (`conftest.py`: `create_user`, `auto_login_user`, `inertia_client`). Cubren modelos, aislamiento por usuario, upload/download, expiración de sesión e i18n (selección de idioma y catálogo).
- **Frontend:** `vue-tsc` (tipos) y Vitest para componentes clave (UploadModal, filtros del listado).
- **E2E:** **Playwright** para el flujo login → subir documento → filtrar → descargar → eliminar. (Legalys App usa Cypress; aquí se elige Playwright por ser un proyecto nuevo.)
- **Lint:** `ruff` (backend) y ESLint 10 (frontend: config plana en `frontend/eslint.config.js` con `typescript-eslint` + `eslint-plugin-vue`, sin reglas de formato) en el CI y en `make lint`/`make check`; `npm run lint` falla también con avisos (`--max-warnings 0`).

## 11. Estado actual del código frente a este TRD
La Fase 0.5 (cimientos) está implementada: Django 5.2 LTS, Inertia v2, `django-vite` + WhiteNoise (build de producción verificado con gunicorn), bloque de seguridad, middleware de sesión, traducciones `.po` por app, Marshmallow, `ruff`, ESLint, `pytest` y CI. Pendiente de esa lista: los componentes base que se crean al usarse (chip, modal). Ver `07-Plan-Implementacion.md`.

## 12. Registro de eventos (logs de consola)
Como en Legalys App, las operaciones importantes escriben en la consola del servidor (`make logs` o `docker compose logs -f backend`) un mensaje que permite interpretar qué pasó y por qué:

```
documents :: upload :: user=ana@example.com :: documento subido correctamente :: doc_id=… name="Pasaporte" type=application/pdf size=2.4MB sha256=4f8a12… thumbnail=yes ms=84
documents :: upload :: user=ana@example.com :: ERROR archivo rechazado :: causa=content_mismatch ext=.pdf detectado=application/x-dosexec archivo="factura.pdf"
```
- Formato: `app :: acción :: user=<email> :: mensaje :: clave=valor …`. Éxitos en nivel INFO, rechazos del usuario (validaciones) en WARNING con la **causa** (código estable) y los datos útiles, y fallos inesperados en ERROR con la traza (`exc_info`).
- Qué se registra en la subida: usuario, nombre, tipo detectado, tamaño, `sha256`, si hubo miniatura, duración y, en los fallos, la causa exacta (`too_large`, `empty_file`, `bad_extension`, `content_mismatch`, `corrupt_image`, `invalid_form`, `storage_error`…). Lo mismo para reemplazar, editar y eliminar.
- Editar (`edit`, con `changes=` los campos que cambiaron), reemplazar (`replace`, con `old_type`/`new_type` y tamaños), favorito (`favorite`) y eliminar (`delete`) siguen el mismo patrón: éxito en INFO, rechazo con `causa=` (`invalid_form`, `invalid_category`, `same_file`, `no_file`, o las de la subida) en WARNING y fallo de almacenamiento en ERROR con la traza.
- Descargas (`documents :: download`) en INFO; abrir, descargar o pedir la miniatura de un documento inexistente o ajeno responde 404 y deja un WARNING con `causa=not_found` y el `doc_id` (útil para detectar intentos de acceso cruzado).
- **Nunca** se registran contraseñas, el contenido del archivo ni URLs firmadas.
- **Fallos inesperados (monitoreo):** con `DEBUG=False` Django no escribe en consola las excepciones sin controlar, así que `LOGGING` manda `django.request` (5xx, con la traza) y `django.security` (CSRF y similares) a la consola con el formato del proyecto: `http :: error :: user=<email> :: … :: route=documents/<uuid:pk>/ method=GET status=500`. De la ruta solo se guarda el patrón, nunca la dirección real (lleva tokens). Los errores de JavaScript y de red del navegador llegan a `POST /client-errors` (`utils/errorReport.ts`) y quedan como `client :: js|promise|vue|network :: user=… :: mensaje :: page=… where=… browser=…`: sin parámetros ni tokens, máximo 5 por carga de página y 20 por IP cada 10 minutos. Para recoger y buscar todo esto en producción: `gunicorn --access-logfile - --error-logfile -` (para que los logs salgan a `docker logs`) y, si se quiere alertas por correo, `SENTRY_DSN` (ya soportado, sin datos personales).
- Se configura con `LOGGING` en `settings.py` (logger `docvault`, a la consola, formato con fecha y nivel). En desarrollo, el navegador también muestra en su consola (`console.info`/`console.error`) el resultado de la subida.
