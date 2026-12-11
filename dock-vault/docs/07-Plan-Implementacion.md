# Plan de Implementación — DocVault

## Estado de las fases (se actualiza con cada avance)

| Fase | Qué es | Estado |
|---|---|---|
| 0 | Scaffolding | ✅ |
| 0.5 | Cimientos (versiones, seguridad, traducciones, estilo, pruebas) | ✅ |
| 1 | Auth y ajustes | ✅ |
| **2** | **Módulo Documentos** (pasos 2.1 a 2.9; detalle en `Work/Specs/doc-vault/02_modulo_documentos-spec.md` §14) | ✅ **completa** (2.1 a 2.9: incluye los ajustes tras la prueba del dueño: categorías por usuario con candado, logo/favicon, toasts de 7 s, carrusel de chips, miniaturas de Word/Excel, fieles con LibreOffice desde el 2026-12-06). Errores y pendientes de revisión: spec 02 §16 |
| 3 | Módulo Notas (pasos 3.1 a 3.4; detalle en `Work/Specs/doc-vault/03_modulo_notas-spec.md` §14) | ✅ **completa** (CRUD en modal, búsqueda sin acentos, orden, «Cargar más», seed). Errores y pendientes: spec 03 §16 |
| 4 | Pulido UI/UX y responsive (etapa visual) | 🟡 parcial: las pantallas de las fases 2 y 3 la completan |
| 4.5 | Ronda de mejoras tras la etapa visual | 🟡 en curso: reverso y pantalla completa (spec 02 paso 2.10) y **papelera, actividad, dispositivos y app instalable (spec 04)** hechos el 2026-12-06; **mejoras de UI** (menú ⋯, Deshacer, visor con zoom, DatePicker, etiquetas, Apariencia, selección, copias de seguridad) y **restablecer contraseña por correo** el 2026-12-09 (spec 04 4.7 a 4.18) |
| 5 | Móvil (Capacitor) | ⏸ pospuesto |
| 6 | Despliegue | ⬜ |
| 7 | Pruebas finales y cierre del MVP | ⬜ |

> **Definición de "terminado" para cualquier fase:** tests del código nuevo; todos los textos nuevos pasados por `gettext` con su entrada en el `.po` (es); y **actualizados el flujo visual (`frontend/docs/flows/`) y la spec de puesta en marcha (`01_puesta_en_marcha-spec.md`)** cuando el avance cambie pantallas o pasos de arranque.
> **Alcance:** primero **personal** (un usuario o una familia, sin cobro). Cuando funcione sin problemas en local se evaluará volverlo comercial (ver `06-Futuras-Mejoras.md`).
> **Git:** se trabaja en `develop` y **no se hace commit ni push** hasta tener un producto funcional en local; entonces se integra todo en `main`.

## Fase 0 — Scaffolding ✅
- Repo git y estructura `backend/` + `frontend/`. (`mobile/` se crea en la Fase 5.)
- Docker Compose (Postgres + backend + frontend dev server).
- Django base + `inertia-django` + páginas Vue de Login, Documentos, Notas y Ajustes (solo lectura).
- Tailwind con una paleta provisional.

## Fase 0.5 — Alineación con el TRD (cimientos) ✅ implementada el 2026-11-20 (sin commit)
- Django 5.0 → 5.2 LTS; Inertia v1 → v2 (`inertia-django` 2.x, `@inertiajs/vue3` 2.x).
- `django-vite` + WhiteNoise + `STATICFILES_DIRS` (build de producción).
- Bloque de seguridad de producción, `ATOMIC_REQUESTS`, `django-axes` con IP real tras proxy.
- **Traducciones `.po` por app (como Corpus):** carpeta `locale/es/LC_MESSAGES/` con `django.po` y `djangojs.po` en `core`, `users`, `documents` y `notes`; `LOCALE_PATHS` + `APP_LOCALES` + `JS_INFO_DICT`; middleware de idioma, `User.language`, comando `generate_i18n_js`, `$_()` en Vue; retirar `vue-i18n` (y migrar sus textos actuales a los `.po` de cada app); script de extracción de `djangojs` por app (la extracción desde `.vue` ya está validada; ver TRD §6) y `gettext` en la imagen Docker.
- `utils/inertia_compat.py`, decoradores y Marshmallow como en Corpus.
- `ruff` ✅, `pytest` + `conftest.py` ✅ (37 pruebas backend + 8 frontend), GitHub Actions ✅ (archivo creado; simulado en local con todos sus pasos en verde, aún no ejecutado en GitHub), `Makefile` ✅, `CLAUDE.md` ✅, ESLint ✅ (`frontend/eslint.config.js`; `npm run lint`, `make lint` y CI).
- `package-lock.json` multiplataforma ✅ (ya corregido).
- Puerto de la app **8010** ✅ (ya fijado en `docker-compose.yml` y `Dockerfile`).
- **Dependencias a añadir** — backend: Django 5.2 LTS, `inertia-django` 2.x, `django-vite`, `whitenoise`, `marshmallow`, `pillow`, `pillow-heif`, `pypdfium2`, `sentry-sdk`, `ruff`; `django.contrib.postgres` en `INSTALLED_APPS` (migración `UnaccentExtension`); `gettext` en el Dockerfile. Frontend: `@inertiajs/vue3` 2.x, `vitest`, `@fontsource-variable/space-grotesk`, `@fontsource-variable/inter`, ESLint; **quitar** `vue-i18n`.

## Fase 1 — Auth y ajustes
- Modelo `User` custom + login/logout. ✅
- Middleware de expiración de sesión por inactividad (mensaje "Tu sesión expiró", escritura limitada, tiempo editable por el usuario). ✅
- Página `/settings`: cambiar email, cambiar contraseña, crear usuario (admin). ✅
- Idioma y tema: selectores en login, barra superior y Ajustes → Perfil, guardados en el perfil. ✅

## Fase 2 — Módulo Documentos (core del producto)
- Modelos `Category` (con `code`), `Tag`, `Document` (con `expiration_date`, `is_favorite`, `sha256`, `thumbnail`, `deleted_at` reservado) + seed de categorías default.
- Integración storage R2/S3 (`django-storages`) con URLs firmadas; `core/storage.py` con miniaturas (Pillow, `pillow-heif`, `pypdfium2`).
- Upload con validación de tipo real (magic bytes) y tamaño.
- Listado con búsqueda (`unaccent` + `icontains`), filtros (categoría, tag, favoritos, por vencer), orden y vista cuadrícula/lista; 15 documentos por carga con «Cargar más».
- Detalle, edición, reemplazo de archivo, favoritos, eliminación con confirmación.
- Gestión de categorías propias y etiquetas (Ajustes → Organización).
- **Registro en consola** (como Legalys): éxito o error con su causa en cada subida, reemplazo, edición y borrado (TRD §12).

## Fase 3 — Módulo Notas
- Modelo `Note` + CRUD completo (listado, crear, editar, eliminar). Spec: `Work/Specs/doc-vault/03_modulo_notas-spec.md` (aprobada el 2026-12-05; pasos 3.1 a 3.4 hechos).
- **Añadido el 2026-12-06 (spec 03 §11, pasos 3.5 a 3.9 ✅):** vencimiento y recordatorio en las notas; campana y página de avisos (notas y documentos juntos); aviso al entrar; notificaciones push (Web Push/VAPID, `send_reminders` cada 15 min). Pendiente para producción: el cron del proveedor y las claves VAPID del entorno (§7 del TRD).

## Fase 4 — Pulido UI/UX + responsive
- Estilo visual **híbrido Quiet Archive × DocuPunk** con modo claro y oscuro (decidido): pasar los tokens de `04-UIUX-Design-Brief.md` §2 a variables CSS + `tailwind.config.js`; empaquetar Space Grotesk e Inter; construir primero los componentes base (botón con sombra dura, tarjeta, chip, sticker, input, modal).
- Layouts mobile-first, dark mode (tokens semánticos, sin variantes `dark:` sueltas), empty states, toasts. **Revisión responsive de todas las pantallas** (móvil, tablet y escritorio; claro y oscuro; es/en): hasta ahora solo se han visto en oscuro a 375 px y en escritorio.
- BottomNav mobile / Sidebar desktop, LanguageSwitcher.
- Revisar cada pantalla en español e inglés (largo de textos).

## Fase 4.5 — Ronda de mejoras tras la etapa visual
- Al terminar la etapa visual (pantallas con datos reales), el dueño revisa la interfaz en uso y se hace una ronda de mejoras de diseño y de experiencia antes de pasar a móvil. Se añaden las capturas reales al flujo visual y se registran los cambios en `04-UIUX-Design-Brief.md`.

- Hecho el 2026-12-09 (spec 04, pasos 4.7 a 4.18): selección múltiple, copias de seguridad a R2, menú «⋯», aviso con «Deshacer», estados vacíos, progreso de subida, visor con zoom/giro, calendario propio, etiquetas sugeridas, validación en línea, Ajustes → Apariencia, restablecer contraseña por correo (Resend/SMTP).
- Pendiente de esta fase: probar el correo real con Resend (dominio verificado), revisar la transición en Safari/Firefox.

## Fase 4.6 — Ronda de mejoras de acceso, datos e interfaz (analizada el 2026-12-11)
- Decisiones y lista de tareas en `08-Ronda-de-Mejoras.md`: registro abierto con `ALLOW_SIGNUP` y giro login/registro, correo de confirmación, términos y privacidad, anti-abuso, confirmar el correo nuevo, aviso de dispositivo nuevo, exportar ZIP, eliminar cuenta, enlace temporal, mejoras de UI, y para revisar: 2FA, carpetas, roles y cifrado propio. OCR descartado.
- Hecho: panel lateral reducible. El resto se aplica **paso a paso cuando el dueño lo indique**. Tarea aparte: revisar el nombre «DocVault» (marcas) antes de comprar el dominio.

## Fase 5 — Capacitor / Mobile (pospuesta hasta cerrar las fases 0.5 a 4)
- Crear la carpeta `mobile/` y envolver el frontend con Capacitor (versión estable vigente en ese momento).
- Plugin Cámara para upload directo.
- Pull-to-refresh, swipe actions, Haptics.
- Build APK de prueba para instalar en el teléfono.

## Fase 6 — Deploy a producción
- Incluye: VPS + Docker Compose + Caddy, `SITE_URL` y `EMAIL_*` (Resend con dominio verificado), planificador (`run_scheduler`: `reminders` cada 15 min, `purge` y `backup` diarios), (ya hechos: caché compartida para el límite de contraseña, contraseña temporal del admin solo con `DEBUG=True` y nombre obligatorio al crear cuentas).
- Etapa de pruebas: Render/Koyeb + Neon/Supabase + Cloudflare R2 (gratis); etapa de uso real: VPS o Railway/Fly.io de pago mínimo (ver `02-TRD.md` §7).
- Configurar bucket R2 (prod) separado del de desarrollo (token limitado al bucket; el cifrado en reposo ya viene activo).
- Antes de desplegar se puede ensayar en local con `make prod-check` (gunicorn, `DEBUG=False`, estáticos compilados): ya se comprobó que `/` lleva al login, que `/admin/` y las URL desconocidas dan la 404 de la app y que el admin solo está en su URL secreta.
- Variables de entorno y secretos (incluida `DJANGO_ADMIN_URL_PATH`: hexadecimal de 16 a 64 caracteres, distinta de la de desarrollo; sin ella la app no arranca con `DEBUG=False`).
- Cron de backups (`pg_dump` → R2 backups bucket): el comando ya existe (`backup_db`, spec 04 §4.10); falta programarlo y ensayar la restauración con el bucket real.
- Deploy inicial + smoke test desde el teléfono.

## Fase 7 — Testing y cierre MVP
- Tests backend (permisos/aislamiento por usuario, upload/download).
- Tests de i18n: selección de idioma y catálogo JS. (La guarda «que no queden textos sin extraer ni sin traducir» ya existe desde la Fase 2: `apps/core/tests/test_translations_complete.py`.)
- E2E Playwright del flujo completo.
- Checklist de seguridad básica antes de subir documentos reales de identidad.
- **Cierre (recordatorio del dueño):** corregir y revisar todo lo anotado en `Work/Specs/doc-vault/02_modulo_documentos-spec.md` §16 (errores y pendientes de revisión de cada fase) y hacer el **responsive**: revisar todas las pantallas en móvil (375 px), tablet (768 px) y escritorio (≥ 1280 px), en modo claro y oscuro, en español e inglés.

---

**Siguiente paso inmediato:** Fase 0.5 — alinear el código con el TRD (empezando por el build de producción, la seguridad y las traducciones `.po`) y luego construir el módulo de Documentos (Fase 2).
