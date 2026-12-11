# CLAUDE.md — DocVault (Dock Vault App)

Aplicación **en desarrollo** para guardar documentos importantes (cédula, pasaporte, permisos…) con notas, organizarlos por categorías y etiquetas, y buscarlos. Primero **uso personal**; más adelante, quizá producto comercial y app móvil (Android/iOS con Capacitor, aún no).

## Stack
Django 5.2 LTS · Inertia.js v2 · Vue 3.5 + TypeScript · Tailwind 3.4 · Vite 8 (`django-vite` + WhiteNoise) · PostgreSQL 16 · Cloudflare R2 (S3, plan gratuito) · Docker Compose · Marshmallow · ruff · pytest + Vitest. Referencia de arquitectura: **Corpus App** (`Work/Corpus App/corpus`) y Legalys App. Detalle y versiones objetivo: `dock-vault/docs/02-TRD.md`.

## Estructura
```
dock-vault/
├── docs/        PRD, TRD, flujos, UI/UX, esquema, futuras mejoras, plan  (fuente de verdad; SE SUBE al repo para poder seguir desde otra PC)
├── backend/      Django: config/ · apps/{users,documents,notes,core}/ (cada app con su locale/) · utils/
├── frontend/     Vue + Vite: src/{Pages,Components,Layouts,composables} · docs/flows/ (flujo visual)
├── mobile/       (no existe todavía: Fase 5)
└── docker-compose.yml
```
Los estudios y análisis viven **fuera del repo**, en `dock-vault-app/analisis/`; las specs, en `Work/Specs/doc-vault/`.

## Comandos (desde `dock-vault/`)
```bash
# Antes: copiar el .env del dueño a dock-vault/.env (a mano; no hay plantilla en el repo)
docker compose up --build -d                                      # app en http://localhost:8010 · Vite 5173 · Postgres 5432
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py createsuperuser --noinput   # usa las variables DJANGO_SUPERUSER_*
docker compose exec backend python manage.py check
docker compose exec backend python manage.py makemigrations --check --dry-run
docker compose exec frontend npx vue-tsc --noEmit
docker compose down        # apagar (conserva datos) · down -v borra la base de datos
```
Atajos (`make help`): `make backup` (copia de la base; `FILES=1` copia también los archivos al bucket de respaldo) · `make restore` (`SRC=` clave/ruta; **borra los datos actuales**) · `make up` (usa `--renew-anon-volumes`) · `make prod-check` (modo producción local en :8011) · `make test` · `make check` · `make lint`/`fmt` (ruff + ESLint) · `make translations` · `make messages` (extrae textos nuevos a los `.po`) · `make reminders` (avisos push pendientes) · `make expiry-emails` (correo de vencimientos pendiente) · `make purge` (vacía lo que lleva 30 días en la papelera y la actividad de más de 180 días) · `make scheduler` (planificador propio `run_scheduler`: avisos cada 15 min, correo de vencimientos 08:00, papelera 03:00, copia 03:30; **una sola copia**; en producción reemplaza al cron). Miniaturas: `docker compose exec backend python manage.py make_thumbnails [--office]` (`--office` rehace las de Word/Excel con LibreOffice).
Correo: sin `EMAIL_HOST` los correos salen por la consola del servidor; con Resend por SMTP se configura con variables (`EMAIL_*`, `DEFAULT_FROM_EMAIL`, `SITE_URL`), y tras cambiar el `.env` hay que recrear el contenedor (`docker compose up -d backend`).
Pruebas: `docker compose exec backend pytest` · `docker compose exec frontend npm test`.
**Traducciones:** tras añadir textos nuevos → `make messages`, traducir el `msgstr` en `apps/<app>/locale/es/LC_MESSAGES/*.po` y `make translations`. Los textos van como cadenas literales (no con acentos graves ni concatenados).

## Reglas del proyecto (decididas por el dueño)
- **Puerto 8010** para la app Django.
- **El admin de Django vive en una URL secreta** (`DJANGO_ADMIN_URL_PATH`, hexadecimal larga, como en Legalys/Corpus): `/admin/` da 404; en producción la variable es obligatoria. Nunca imprimir su valor (TRD §4).
- **Ningún `.env` se versiona** (`.env`, `.env.*`, `*.env`) ni se crea `.env.example`: el dueño copia su `.env` a mano a cada equipo, y el README solo explica dónde ponerlo. Nunca imprimir ni copiar credenciales (`.env`, `docs/Access*`). Antes de cada commit, comprobar que ningún valor del `.env` aparece en los archivos a subir.
- **Comentarios y docstrings del código:** sin referencias a las specs (`spec 04`, `D8`, `R16`, `paso 2.10`…) ni al `.env`; cuentan solo qué hace el código y por qué. Las decisiones viven en `docs/` y en las specs.
- **Entornos:** el código es el mismo en pruebas y producción; cambia solo el `.env`/variables de cada despliegue (otra base, otros buckets, otro `SITE_URL`, otras claves VAPID y de correo). Cada entorno tiene su propio `.env`.
- **Traducciones `.po` por app** (como Corpus): `apps/<app>/locale/es/LC_MESSAGES/{django,djangojs}.po`; msgid en inglés, español por defecto; `$_()` en Vue; **sin `vue-i18n`**. Ningún texto visible fijo en el código. Ver TRD §6.
- **Estilo visual:** híbrido Quiet Archive × DocuPunk, claro y oscuro. Colores/tamaños solo con tokens semánticos (`04-UIUX-Design-Brief.md`); sin colores sueltos ni variantes `dark:` repartidas.
- **Todo dato de usuario se filtra por `owner=request.user`**; los archivos solo se sirven por vistas autenticadas (URL firmada o streaming), nunca públicos. **Única excepción:** el enlace temporal que el dueño crea (`/s/<token>`): solo se guarda el hash del token, el archivo sale por streaming de la app (nunca una URL de R2) y caduca, se limita o se revoca.
- **Logs de consola** (como Legalys): `app :: acción :: user=… :: mensaje :: clave=valor`; éxito en INFO, rechazos con su **causa** en WARNING, fallos en ERROR. Sin contraseñas ni contenido de archivos (TRD §12).
- Vistas con Inertia (sin API REST aparte); validación con Marshmallow; copiar el patrón de Corpus antes de inventar uno.
- **Móvil (Capacitor) está pospuesto** hasta cerrar la arquitectura base.
- **Organización de documentos:** categorías + etiquetas (sin carpetas; decisión del 2026-11-24).
- Tras la etapa visual hay una **ronda de mejoras** (Plan, Fase 4.5).

## Git
- Se trabaja en la rama **`develop`**. Primer commit y push hechos el 2026-12-11 por orden del dueño; **solo se hace commit/push cuando él lo pide**, y **nunca a `main`** sin permiso explícito. Al hacerlo: `git merge origin/main` primero (si el README choca, se queda el de `develop`) y recordarle el merge `develop` → `main`.
- **Mensajes de commit** como en Legalys App: `tipo(módulo): resumen breve de qué cambia y por qué`, en español, una línea (`fix(core): …`, `feat(users): …`, `chore: …`, `docs: …`). Commits pequeños por módulo, sin mezclar.
- El repo es **público**: nada sensible. `dock-vault/docs/Access.md` (antes `.docs/`) se subió por error. El 2026-12-11 se reescribió el historial de `develop` (push forzado) para quitarlo, pero GitHub aún sirve el commit viejo `d7facbd` por su SHA: lo que contenga **hay que rotarlo** (spec 04 R12). Tras esa reescritura, cualquier otro clon de `develop` debe rehacerse (`git fetch && git reset --hard origin/develop`). `docs/Access*` está en `.gitignore`.
- **Al salir a producción (regla general):** avisar al dueño de que el despliegue puede continuar **desde otra máquina**: `git clone` trae el código y `docs/` con toda la documentación, pero **el `.env` de cada entorno hay que copiarlo a mano** (no está en el repo). Repasar con él ese día: dominio y `SITE_URL`, Resend con dominio verificado, `.env` de producción propio, planificador en marcha (una copia), `ALLOW_ADMIN_PASSWORD_RESET=False`, contraseña de prueba cambiada, nombre obligatorio al crear cuentas (spec 04 R11), rotar lo de `Access.md`. **Recordar también:** (1) hacer **Entrar con Google** (T-F01) solo cuando dominio y despliegue estén hechos; (2) la tarea **T-M01: revisar el nombre «DocVault» (marcas)**, antes de comprar el dominio; (3) poner `ALLOW_SIGNUP` donde se quiera el registro abierto.

## Definición de "terminado"
Tests del código nuevo · textos pasados por `gettext` · **docs base al día**: si un cambio o decisión no está en `dock-vault/docs/` (PRD, TRD, Flujo, UI/UX, Esquema, Futuras, Plan, Ronda de mejoras), editarlo allí y avisar al dueño · **actualizar el flujo visual** (`frontend/docs/flows/`) **y la spec 01** (`Work/Specs/doc-vault/01_puesta_en_marcha-spec.md`) cuando el avance cambie pantallas o el arranque.

## Estado
**Hechas:** Fase 0.5 (cimientos), Fase 1 (auth y ajustes), Fase 2 (Documentos: categorías por usuario, subida, miniaturas, detalle, búsqueda, filtros, reverso de fotos), Fase 3 (Notas con vencimiento/recordatorio, campana, página `/reminders/`, push con VAPID) y Fase 4.5 (spec 04): papelera de 30 días (`deleted_at` + `ActiveManager`; usar `all_objects` para ver lo borrado), actividad y dispositivos, PWA instalable, selección múltiple, copias de seguridad a R2 (`make backup`, probadas), menú «⋯», «Deshacer», visor con zoom y giro, Ajustes → Apariencia, **restablecer la contraseña por correo** (Resend por SMTP, plantilla HTML con el icono y «Hola, <nombre>») y el **planificador de tareas** (`run_scheduler`). **Panel lateral reducible** (se recuerda en el navegador). Revisión en inglés hecha.

**Hecho para producción (4.20 y 4.21):** nombre obligatorio al crear cuentas y en el perfil; caché compartida (PostgreSQL) para el límite de contraseña; la contraseña temporal del admin solo existe con `DEBUG=True`.

**Ronda de mejoras (Fase 4.6), en curso:** ya hechos el registro abierto con giro login/registro (`ALLOW_SIGNUP` + interruptor de pausa para el admin, 404 si está cerrado), checks de contraseña (validador propio), aviso con temblor en todos los formularios (`formGuard.ts`; todo `<form>` lleva `novalidate`) y el historial de actividad paginado. Después, el 2026-12-11: confirmación de correo, términos/privacidad, anti-abuso (honeypot, límites, desechables, Turnstile sin claves), aviso de dispositivo nuevo con «No fui yo», cambio de correo confirmado, exportar ZIP, eliminar cuenta (14 días), enlace temporal para compartir, **panel de administración** (`/admin-panel/`, con identidad visual propia del admin), Inicio (`/home/`), paleta de comandos y atajos, edición en lote, densidad y el resto de la UI (esqueletos, «Guardado» en notas, «⋯» y tooltips, vista rápida con Espacio, atajos fijados en el panel lateral, migas y scroll recordado, orden por tamaño). Inicio (`/home/`) es solo del administrador; las demás cuentas entran directo a Documentos, donde una cuenta vacía ve la guía de bienvenida. El enlace compartido (`/s/<token>`) enseña el documento (foto con reverso y zoom, PDF en la página). **Verificación en dos pasos (TOTP + códigos de respaldo; secreto cifrado en PostgreSQL, derivado de `DJANGO_SECRET_KEY`).** Auditoría de accesibilidad con axe: 0 fallos. Correos de vencimientos (resumen diario a las 08:00 por el planificador). Los fallos 5xx y los errores del navegador quedan en el log con usuario y ruta (TRD §12). **715 pruebas de backend y 252 de frontend en verde.** Falta: revisión legal de los textos, claves de Turnstile, correo real con dominio, Lighthouse sobre `make prod-check` y VoiceOver (T-C09; Accesibilidad 100 y Buenas prácticas 100 en desarrollo), y lo de `docs/08` (cifrado, nombre «DocVault»). Decisiones y tareas en `dock-vault/docs/08-Ronda-de-Mejoras.md` (descartados: carpetas, versionado, idiomas extra). Estudio en `analisis/07-…md`. **Se aplica paso a paso cuando el dueño lo indique. Antes de abrir el registro en producción: T-A02 (confirmar correo), T-A03 (términos) y T-A04 (anti-abuso).**

**Pendiente:** correo real con dominio verificado (hoy solo llega al correo de la cuenta de Resend), push real en un teléfono, comprobar View Transition en Safari/Firefox, rotar lo de `Access.md` (R12), despliegue (Fase 6: VPS + Compose + Caddy; arrancar el planificador, una sola copia, y poner un `.env` propio de producción con la contraseña real del admin) y merge `develop` → `main`.

Datos de ejemplo: `docker compose exec backend python manage.py seed_demo` (solo `DEBUG=True`). Errores y pendientes: spec 02, 03 y 04 §16. Pasos: `Work/Specs/doc-vault/02_modulo_documentos-spec.md` §14 y `docs/07-Plan-Implementacion.md`.
