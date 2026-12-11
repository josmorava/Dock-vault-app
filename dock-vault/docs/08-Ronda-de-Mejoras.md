# Ronda de mejoras (Fase 4.6) — decisiones y lista de tareas

Estado (2026-12-11, actualizado): n1, n3, n4, parte de n5/n6 y el panel de administración **implementados**; ver las marcas ✅/🟡 en la tabla de tareas. Toda la UI de la ronda (T-C03, C06, C08–C11, C13, C15, C16) quedó hecha el 2026-12-11; falta pasar Lighthouse/axe (T-C09). 2FA hecho (T-D01). Pendiente de la ronda: cifrado y la revisión del nombre «DocVault» (T-M01). Antes se leía: **analizada y aprobada en lo esencial el 2026-12-11; implementado: panel lateral reducible (T-C01), registro con giro y checks de contraseña (T-A01), aviso con temblor en todos los formularios y paginación del historial de actividad.** Se avanza **paso a paso, cuando el dueño lo indique**. Estudio de apoyo (fuera del repo): `analisis/07-registro-de-usuarios-y-mejoras-ui.md`. Propuestas visuales del giro login/registro: artefacto «DocVault · Flip de inicio de sesión y registro».

## 1. Decisiones tomadas
| # | Decisión | Detalle |
|---|---|---|
| D1 | **Registro abierto, controlado por `ALLOW_SIGNUP`** | Con `True` aparece la opción «Crear cuenta» en `/login` y existe `/register`; con `False` se oculta el selector/panel de registro y `/register` responde 404. Se cambia desde el `.env`/variables del entorno (en Heroku: config var; reinicia la app). Valor por defecto en el código: `False` (si falta la variable, queda cerrado). **`ALLOW_SIGNUP=True` ya está agregada al `.env` local** (2026-12-11); en cada entorno nuevo se agrega a mano. Extensión propuesta: un interruptor «Pausar registro» en el panel del administrador (no hace falta redeploy); el registro está abierto solo si la variable **y** el interruptor lo permiten |
| D2 | **Giro lateral** (eje vertical, como voltear una carta de lado) sobre el diseño de panel dividido (C) | Tres variantes (C1 panel fijo + tarjeta que gira, C2 toda la tarjeta gira, C3 libro que pasa la página) y la móvil (D). **Elegida: C1** (panel fijo + tarjeta que gira, con selector). Corrección: los placeholders son ejemplos reales **sin «Ej.»** y neutros para cualquier idioma («Carla Gómez», «carla@example.com», «Blue#Vault47», que cumple las reglas); no se traducen |
| D3 | **Entrar con Google: solo con dominio y despliegue hechos** | Recordatorio fijo (§5) |
| D4 | **OCR descartado** | Sale de Futuras |
| D5 | **Carpetas, 2FA, roles y cifrado propio**: quedan como tareas/notas para revisar, no se aplican aún | §4 |
| D7 | **Reglas de contraseña con checks en vivo** | Mínimo 8 caracteres, un número, una mayúscula, una minúscula y un carácter especial; en el formulario de registro se marcan al escribir (barra de 5 tramos + lista). Para que no sea solo visual, se añade un validador propio en `AUTH_PASSWORD_VALIDATORS` y vale en **todas** las pantallas que fijan contraseña (registro, restablecer, cambiar, crear usuario desde Ajustes); el mismo componente de checks se reutiliza en ellas. Se mantienen los validadores actuales (contraseña común, solo números, parecida al correo) |
| D8 | **Aprobadas** | Eliminar cuenta (T-B02), exportar ZIP (T-B01), enlace temporal (T-B03), aviso de dispositivo nuevo (T-A06) |
| D9 | **Roles: solo administrador y miembro** (sin espacios compartidos) | El administrador gestiona cuentas y ve el **registro de actividad** de todas (§2.9). Espacios compartidos descartados por ahora |
| D6 | **Revisar el nombre «DocVault» (marcas)** es una tarea aparte (T-M01) | Va **antes** de comprar el dominio y de crear la pantalla de consentimiento de Google (muestran el nombre) |

## 2. Cómo resolvemos cada punto
### 2.1 «Hueco»: cambiar el correo sin confirmar (T-A05)
Hoy el correo nuevo se aplica al instante. Solución: la cuenta guarda `pending_email`; se envía un **enlace firmado (24 h, un solo uso)** al correo **nuevo**; solo al abrirlo se cambia. Mientras tanto sigue valiendo el correo viejo, que recibe un **aviso** («pidieron cambiar tu correo a j***@…; si no fuiste tú, cambia tu contraseña»). Se mantiene pedir la contraseña actual. Al confirmar se cierran las demás sesiones y se registra en Actividad.

### 2.2 ¿Captcha? (T-A04)
Con registro abierto, **sí, conviene**: el riesgo no es solo crear cuentas basura, sino que cualquiera haga que *nuestro* correo envíe mensajes a terceros (confirmaciones a cuentas ajenas) y gaste la cuota gratuita de Resend o dañe su reputación. Recomendación en capas: (1) honeypot + límites por IP y por correo + bloqueo de dominios desechables (sin dependencias, primero); (2) **Cloudflare Turnstile** (gratis, casi sin fricción, sin puzzles de imágenes) en registro y en «¿Olvidaste tu contraseña?», cuando haya dominio. Variables nuevas: `TURNSTILE_SITE_KEY`, `TURNSTILE_SECRET_KEY` (vacías = desactivado en local).

### 2.3 Términos y privacidad (T-A03)
Dos páginas públicas `/terms` y `/privacy` (ES/EN) y casilla obligatoria al registrarse, guardando **versión y fecha de aceptación** (`terms_version`, `terms_accepted_at`). El texto lo redacto yo desde lo que la app *realmente* hace (qué datos se guardan, Cloudflare R2, Resend y el hosting como encargados, retención: papelera 30 días, actividad 180 días, copias N días; derechos de acceso, exportación y eliminación; contacto) y **debe revisarlo un abogado** (Legalys puede hacerlo; en Panamá aplica la ley de protección de datos personales, a verificar). Las copias de seguridad retienen datos tras eliminar la cuenta: se declara y se fija una retención corta (p. ej. 30 días) en el bucket.

### 2.4 Exportar todo en ZIP (T-B01)
Ajustes → «Tus datos» → «Descargar todo». Contenido: `documentos/<categoría>/…` (los originales, con su nombre), `notas/` (una `.md` por nota, con vencimiento), `datos.json` (metadatos, etiquetas, categorías) y un `LEEME.txt`. Primera versión: **ZIP en streaming** (no usa memoria ni choca con el límite de 30 s de Heroku mientras salgan bytes). Si algún día pesa demasiado, pasa a tarea en segundo plano con aviso por correo. Límite: 1 exportación por hora; queda en Actividad.

### 2.5 Eliminar cuenta (T-B02)
Ajustes → «Zona de peligro». Pide la contraseña (o un correo de confirmación si no tiene), ofrece «Descargar mis datos primero», y **programa** la eliminación a **14 días** (la cuenta queda en pausa; si entra de nuevo, se cancela). Pasado el plazo, el planificador borra filas, **archivos de R2** y sesiones, y envía un correo de confirmación. No se puede eliminar al último administrador. Quedan trazas mínimas (fecha) para auditoría y las copias antiguas expiran por su retención.

### 2.6 Compartir con enlace temporal (T-B03)
Detalle del documento → «Compartir» → elegir **caducidad** (1 h, 24 h, 7 d, máx. 30 d), **máx. descargas** (1, 5, ilimitado) y **contraseña opcional**. Se crea un `ShareLink` (token aleatorio guardado con hash, `expires_at`, `max_downloads`, `revoked_at`). La URL `/s/<token>` no exige sesión, muestra una página sencilla con el nombre y «Descargar» y **sirve el archivo a través de la app** (así se cuentan descargas y se puede revocar; no se expone R2). Cabeceras `noindex`, `no-store`, `no-referrer`; límite de intentos; accesos registrados en Actividad con aviso opcional al dueño. En el documento se ve la lista de enlaces activos con «Revocar». Muere si el documento va a la papelera. **Es una excepción consciente** a «los archivos solo se sirven por vistas autenticadas»: el token hace de credencial; queda escrito en el TRD al implementarlo.

### 2.7 Aviso de dispositivo nuevo (T-A06) — ¿por correo?
**Sí, por correo** (y push opcional): es un canal distinto al de la sesión, llega aunque el atacante tenga la app abierta y no depende de haber activado push. Se considera «nuevo» con una **cookie firmada de dispositivo** de larga vida (no con el navegador/UA, que cambia); el primer inicio tras crear la cuenta no avisa. Contenido: navegador y sistema, IP parcial y hora (sin geolocalización, que exige una base de datos de pago/licencia), y el botón **«No fui yo»** (cierra sesiones y lleva a cambiar la contraseña). Máximo un aviso por dispositivo; se puede desactivar en Ajustes.
**Botón «No fui yo»** (enlace firmado de un solo uso, válido 48 h, **no exige sesión**, porque quien lo pulsa puede no estar conectado): cierra **todas** las sesiones de la cuenta, marca ese dispositivo como no confiable, **invalida la contraseña actual** (obliga a crear una nueva con el enlace de restablecimiento que llega en ese momento), pide 2FA si está activo, lo anota en Actividad y envía una confirmación. Si quien pulsa no es el dueño (por ejemplo, alguien con el correo reenviado), el enlace **solo puede quitar acceso, nunca darlo**: no revela datos y la nueva contraseña solo se fija con el enlace de restablecimiento enviado al mismo correo. «Sí, fui yo» marca el dispositivo como de confianza. Límite real: si el atacante controla el correo, el correo no protege; ahí lo único que ayuda es el 2FA (T-D01). Mismo diseño y plantilla que el correo de restablecimiento.

### 2.8 «Cifrado propio»
Hoy los archivos viajan por HTTPS y R2 los guarda cifrados *del lado de Cloudflare* (ellos tienen la llave). «Cifrado propio» sería cifrar **nosotros** antes de subir. Dos formas: **(a) con una llave del servidor** (cifrado por archivo con una llave maestra guardada aparte): protege si se filtra el bucket, pero no si comprometen el servidor, y mantiene miniaturas y búsqueda; **(b) de extremo a extremo** (la llave sale de la contraseña del usuario y vive en su navegador): ni nosotros podemos leerlo, pero se pierden miniaturas del servidor, vista previa de Office y búsqueda, y **si olvida la contraseña pierde sus archivos** (restablecerla no los recupera). **Cómo abordarlo (recomendación):** en tres escalones, de menor a mayor esfuerzo: **(1) ya, T-E03a:** cifrar las **copias de seguridad** antes de subirlas a R2 (contienen toda la base: notas, correos, nombres) con una llave propia que se guarda en el gestor de contraseñas del dueño y en un segundo lugar; es pequeño y es el hueco más barato de cerrar; **(2) más adelante, T-E03b:** cifrado por archivo con llave del servidor (AES-256-GCM, una llave de datos por archivo protegida por una llave maestra con número de versión para poder rotarla; incluye miniaturas) más un trabajo que cifra lo ya subido; solo si se comercializa o se guardan datos de terceros; **(3) E2E:** descartado. Regla de oro: **perder la llave maestra = perder todo**, así que se guarda siempre en dos sitios.

### 2.9 Roles y administración (aprobado: solo administrador y miembro)
- **Miembro:** su bóveda privada, sin cambios.
- **Administrador:** gestiona **cuentas** y ve el **registro de actividad**; **no puede leer documentos ni notas ajenos** (se dice en la política de privacidad).
- **Aclaración de términos:** «registro» tiene dos sentidos. (1) **Registrarse** = crear una cuenta (se controla con `ALLOW_SIGNUP`). (2) **Registro de actividad** = lo que hizo cada cuenta, y es lo que pides: *carla · subió un documento · 11-dic 09:41 · Chrome en Mac · IP …*. La app ya guarda esa actividad por cuenta (`Activity`, 180 días); falta la vista de administrador.
- **Panel de cuentas (T-G01):** lista con nombre, correo, rol, estado, fecha de alta, último inicio de sesión y espacio usado; **suspender/reactivar**, **cerrar todas sus sesiones**, **cambiar rol** (miembro ↔ administrador; siempre debe quedar al menos un administrador), **reiniciar su 2FA** (cuando exista), **eliminar cuenta** (con los 14 días de gracia) y crear cuenta. Un administrador no puede eliminarse ni degradarse si es el último.
- **Registro de actividad global (T-G02):** tabla paginada con usuario, acción, tipo de objeto, fecha, dispositivo e IP; filtros por usuario, acción y fechas; búsqueda; exportar CSV. **Por privacidad no muestra el título de documentos ni notas, solo el tipo** («documento», «nota», «enlace») salvo que el dueño decida otra cosa; los inicios fallidos y los cambios de rol/estado hechos por administradores también se registran (un administrador **no puede borrar** el registro).
- **Interruptor «Pausar registro»** (ver D1) en el mismo panel.

## 3. Lista de tareas (en el orden recomendado)
Tamaños: **S** ≤ medio día · **M** 1–2 días · **L** más. Cada tarea incluye pruebas, textos ES/EN, docs, spec y flujo visual. «🌐» = necesita dominio/despliegue para probarse de verdad.

### Bloque M — Marca (antes del dominio)
| ID | Tarea | Tamaño |
|---|---|---|
| T-M01 | **Revisar el nombre «DocVault»**: buscar marcas registradas (clases de software 9 y 42) en las oficinas relevantes (Panamá, EE. UU., UE/OMPI), disponibilidad de dominio y redes, productos con nombre igual (hay un `docvault.site`); decidir si se mantiene, se añade un apellido o se cambia. Si cambia: logo, textos, PWA, correos, README y dominio | S–M (investigación + decisión del dueño; con asesoría legal) |

### Bloque A — Cuentas y acceso
| ID | Tarea | Tamaño | Depende de |
|---|---|---|---|
| T-A01 | ✅ (2026-12-11) `ALLOW_SIGNUP` **y** interruptor «Registro de cuentas nuevas» en Ajustes → Usuarios (reactivo: el registro está abierto solo si el servidor lo permite **y** nadie lo pausó; si la variable es falsa el interruptor queda desactivado con su explicación y `/register` da 404); login con giro lateral C1 + versión móvil apilada; checks de contraseña en vivo en registro, restablecer, cambiar y crear usuario, con validador propio en el servidor; límite de altas por IP. Sin casilla de términos (T-A03) ni correo de confirmación (T-A02) todavía | M | — |
| T-A02 | ✅ (2026-12-11) código listo; el correo real necesita dominio verificado en Resend. **Correo de confirmación**: `email_verified`, enlace de 24 h, reenviar con límite, aviso al intentar entrar sin confirmar, marcar confirmadas las cuentas actuales, limpiar sin confirmar a los 7 días, correo de bienvenida | M | A01 · 🌐 para correos reales |
| T-A03 | ✅ (2026-12-11) textos **borrador** ES/EN en `legal/content.ts` (versión en `TERMS_VERSION`); **falta revisión de abogado**; las cuentas anteriores no tienen aceptación registrada. **Términos y privacidad**: páginas ES/EN, casilla obligatoria y versión/fecha aceptadas; revisión de abogado | M | A01 |
| T-A04 | ✅ (2026-12-11) honeypot, límites por IP y por correo y bloqueo de dominios desechables; **Turnstile listo pero sin claves** (`TURNSTILE_*`). **Anti-abuso**: honeypot, límites por IP/correo, bloqueo de dominios desechables; luego **Turnstile** 🌐 | S + S | A01 |
| T-A05 | ✅ (2026-12-11) **Confirmar el correo nuevo** al cambiarlo (§2.1) | S | A02 |
| T-A06 | ✅ (2026-12-11) **Aviso de dispositivo nuevo por correo** (§2.7) con «No fui yo» y opción para apagarlo | M | 🌐 para correo real |

### Bloque B — Tus datos
| ID | Tarea | Tamaño | Depende de |
|---|---|---|---|
| T-B01 | ✅ (2026-12-11) ZIP con `documents/`, `notes/`, `data.json`, `README.txt` (nombres en inglés), 1 por hora. **Exportar todo en .zip** (§2.4) | M | — |
| T-B02 | ✅ (2026-12-11) **Eliminar cuenta** con 14 días de gracia (§2.5) | M | B01 (botón «descargar primero») |
| T-B03 | ✅ (2026-12-11) **Compartir con enlace temporal** (§2.6) | L | — |

### Bloque C — Interfaz
| ID | Tarea | Tamaño |
|---|---|---|
| T-C01 | ✅ Panel lateral reducible (hecho el 2026-12-11) | — |
| T-C00a | ✅ Aviso en el campo + temblor leve cuando falta algo al enviar, en **todos** los formularios (un solo oyente global, `formGuard.ts`; respeta «reducir movimiento»); una prueba vigila que ningún formulario nuevo olvide `novalidate` | — |
| T-C00b | ✅ Historial de actividad paginado: filas que caben en la altura de la pantalla (5–12), «Anterior / Página N de M / Siguiente» | — |
| T-C02 | 🟡 hecho: atajos `/` `u` `n` `?` y paleta ⌘/Ctrl+K (secciones, ajustes, acciones y búsqueda en documentos/notas). Atajos de teclado (`/` buscar, `n` nueva nota, `u` subir) y **paleta de comandos** (⌘/Ctrl+K) con búsqueda global y acciones | M |
| T-C03 | ✅ (2026-12-11) esqueleto de pantalla (`PageSkeleton`) si un cambio de página tarda más de 250 ms; las listas ya tenían el suyo. Esqueletos de carga en todas las pantallas y transiciones coherentes entre páginas | S |
| T-C04 | 🟡 hecho: «arrastra un archivo a la ventana» en el vacío de Documentos. Vacíos con guía y acción contextual; «sube arrastrando» visible | S |
| T-C05 | ✅ (2026-12-11) Arrastrar y soltar archivos sobre **toda la ventana** | S |
| T-C06 | ✅ (2026-12-11) orden por tamaño y orden recordado (también en Notas). Orden de la lista (nombre, fecha, vencimiento, tamaño) visible y recordado | S |
| T-C07 | ✅ (2026-12-11) chips de búsqueda/categoría/etiqueta con «×» (el contador ya existía). Chips de filtro activos con «limpiar todo» y contador de resultados | S |
| T-C08 | ✅ (2026-12-11) al editar una nota la ventana sigue abierta con «Guardado». «Guardado» en notas y aviso de cambios sin guardar extendido (`DirtyHint`) | S |
| T-C09 | ✅ (2026-12-11) auditoría con axe-core en el navegador (claro y oscuro) sobre acceso, Documentos, detalle, subir, Notas, Papelera, Recordatorios, Ajustes y enlace compartido: 0 fallos tras arreglar `<main>` en acceso, nombres de las zonas laterales, contraste del reverso y de las categorías sin elegir y el nombre de la zona de subida. Contraste de los tokens vigilado por una prueba, objetivos ≥ 44 px. Lighthouse de escritorio (2026-12-11, servidor de desarrollo): Accesibilidad 100, Buenas prácticas 100, SEO 91 (faltaba `meta description`, ya puesta) y Rendimiento 58, que es del modo desarrollo (JS sin minificar y sin caché); se repite contra `make prod-check` (puerto 8011). Las páginas se cargan por separado (`main.ts`: el JS inicial pasó de 587 a 299 kB); eso destapó que WhiteNoise renombraba otra vez los archivos de Vite y el navegador cargaba dos copias de Inertia en producción (`Cannot read properties of undefined (reading 'auth')`): ahora `vite/` conserva su nombre (`utils/static_storage.py`) y se sirve con caché de un año. Queda una pasada con VoiceOver y Lighthouse móvil. Auditoría de accesibilidad: contraste, objetivos ≥ 44 px, foco, Lighthouse | M |
| T-C10 | ✅ (2026-12-11) las notas llevan el mismo «⋯» (editar, papelera) y los botones de icono llevan `title`. Menú «⋯» consistente en tarjetas y lista; tooltips en botones de icono | S |
| T-C11 | ✅ (2026-12-11) documentos y notas con vencimiento en Inicio (que ahora es solo del administrador). Bandeja **«Por vencer»** en el inicio (documentos y notas) | M |
| T-C12 | ✅ (2026-12-11) nueva pantalla Inicio (`/home/`), **solo para administradores** (las demás cuentas entran directo a Documentos). Inicio con resumen: medidor de almacenamiento, últimos documentos y actividad | M |
| T-C13 | ✅ (2026-12-11) Espacio sobre una tarjeta o fila abre la vista rápida, ← → pasan de uno a otro, Espacio/Esc cierran; también en el «⋯». Vista previa rápida (barra espaciadora) y flechas para pasar de un documento a otro en el visor | M |
| T-C14 | ✅ (2026-12-11) categoría y etiquetas en lote. Edición en lote (mover de categoría, etiquetar) sobre la selección múltiple | M |
| T-C15 | ✅ (2026-12-11) se fijan hasta 6 categorías/etiquetas en Ajustes → Organización y salen como «Atajos» en el panel lateral (solo escritorio: el móvil no tiene panel). Accesos directos a categorías/etiquetas favoritas en el panel lateral | M |
| T-C16 | ✅ (2026-12-11) miga «Documentos › Nombre» en el detalle (vuelve con filtros y al mismo punto de la página) y orden de Notas recordado. Migas y «volver» consistentes; recordar scroll y filtros también en Notas | S |
| T-C17 | ✅ (2026-12-11) Densidad compacta/cómoda en Apariencia | S |
| T-C18 | ✅ (2026-12-11) Introducción de 3 pasos para cuentas nuevas, ahora en Documentos sobre el texto de «todavía no tienes documentos» | S |

### Bloque D — Seguridad
| ID | Tarea | Tamaño |
|---|---|---|
| T-D01 | ✅ (2026-12-11) **2FA (TOTP)**: código de 6 dígitos de una app de autenticación (sin SMS), 8 códigos de respaldo de un solo uso, navegador de confianza 30 días, el administrador puede quitarla a una cuenta que lo perdió todo. El secreto va **en PostgreSQL, cifrado** (no en R2). Ver §4.1 | L |

### Bloque E — Mejoras mayores (para revisar y decidir)
| ID | Tarea | Tamaño |
|---|---|---|
| T-E01 | ❌ Descartado por el dueño (2026-12-11): carpetas. Se queda con categorías + etiquetas; revisar solo si hay demanda al comercializar | L |
| T-E03a | **Cifrar las copias de seguridad** antes de subirlas a R2 (§2.8) | S |
| T-E03b | Cifrado por archivo con llave del servidor (§2.8) — solo si se comercializa | L |
| T-E04 | ✅ (2026-12-11) **Correos de aviso de vencimientos**: un resumen por persona cada día a las 08:00 (planificador, `send_expiry_emails`), con tres etapas por fecha (≤ 30 días, ≤ 7 días, vencido; cada una avisa una vez y cambiar la fecha reinicia), interruptor en Ajustes → Notificaciones, idioma de la cuenta y la misma plantilla que el resto de correos (`emails/notice.html`; la de contraseña ya la usa). Falta probarlo con dominio verificado en Resend | M · 🌐 |
| T-E05 | ❌ Descartado por el dueño (2026-12-11): versionado de documentos (la papelera y las copias de seguridad cubren «me equivoqué») | L |
| T-E06 | ❌ Descartado por el dueño (2026-12-11, de momento): italiano y portugués | S |

### Bloque G — Administración (aprobado)
| ID | Tarea | Tamaño | Depende de |
|---|---|---|---|
| T-G01 | ✅ (2026-12-11) **Panel de cuentas** del administrador + interruptor «Pausar registro» (§2.9) | M | A01 |
| T-G02 | ✅ (2026-12-11) **Registro de actividad global** con filtros y CSV (§2.9) | M | G01 |

### Bloque F — Con dominio y despliegue hechos 🌐
| ID | Tarea |
|---|---|
| T-F01 | **Entrar con Google** (django-allauth): proyecto en Google Cloud, pantalla de consentimiento «En producción», `GOOGLE_CLIENT_ID/SECRET`, vincular solo con `email_verified`, «Crear contraseña» para cuentas sin ella, evento «inicio con Google» en Actividad, giro del login con el botón activo. **Recordatorio fijo (§5)** |
| T-F02 | Turnstile activo (parte de A04) |
| T-F03 | Resend con dominio verificado y correos reales (A02, A06, E04) |

**Descartado:** OCR.

**Orden sugerido:** M01 → A01 → A02 → A03 → A05 → B01 → B02 → A04 → A06 → C02–C10 → B03 → G01 → G02 → C11–C18 → E03a → D01 → E01. Lo marcado 🌐 se prueba de verdad tras el despliegue.

## 4. Resúmenes para revisar
### 4.1 T-D01 · Segundo factor (2FA con TOTP)
**Qué es:** además de la contraseña, pedir un **código de 6 dígitos que cambia cada 30 s** y que genera una app (Google Authenticator, Authy, 1Password, Bitwarden…). Si alguien roba la contraseña, no entra.
**Qué implica construir:**
- **Activarlo** (Ajustes → Seguridad): se muestra un código QR y una clave de texto; el usuario escribe un código para comprobar que quedó bien; se muestran **10 códigos de recuperación** de un solo uso (solo una vez; se guardan con hash).
- **Entrar:** tras la contraseña, una segunda pantalla pide el código (o uno de recuperación). Opción «recordar este dispositivo 30 días» (cookie firmada), que se puede revocar desde Dispositivos.
- **Apagarlo:** pide contraseña + código.
- **Seguridad:** el secreto TOTP se guarda **cifrado** (variable nueva en el `.env`, que hay que copiar a cada entorno y respaldar: si se pierde, nadie podría entrar); límites de intentos (se suma a axes); el restablecimiento de contraseña **no** salta el 2FA; registrar activación/desactivación en Actividad y avisar por correo.
- **Si pierde el teléfono:** códigos de recuperación; sin ellos, un proceso de recuperación por correo con espera (o que lo reinicie el administrador, decisión pendiente: es el punto más delicado).
- **Con Google:** si entra con Google, Google ya aplica su propio 2FA; decidir si además se exige el nuestro.
- **Alcance sugerido:** opcional para todos, con aviso insistente; obligatorio para administradores. Librería: `pyotp` + QR en SVG (o `django-otp`). Futuro: llaves de acceso (passkeys/WebAuthn).
**Riesgos:** bloqueos de usuarios, soporte por pérdida del teléfono, más pruebas (flujo de login, recuperación, límites). **Esfuerzo:** L.

### 4.2 T-E01 · Carpetas
**Decisión previa a revisar:** el 24-nov se eligió categorías + etiquetas sin carpetas. Las carpetas serían un tercer eje, no un reemplazo: **categoría** = *qué es* (identidad, salud…), **etiquetas** = *atributos* y **carpeta** = *dónde lo guardo* (p. ej. «Trámites 2026 / Visa»).
**Preguntas para decidir:** ¿carpetas anidadas y hasta qué profundidad (sugerido 4)? ¿un documento en una sola carpeta (sugerido) o en varias? ¿se puede ver una carpeta con filtros de categoría/etiqueta? ¿qué pasa al borrar una carpeta (sugerido: ella y su contenido van a la papelera juntos, restaurables)? ¿notas también?
**Piezas:** modelo `Folder(owner, parent, name, position, deleted_at)` y `Document.folder` (nulo = «Sin carpeta»); vista en árbol en el panel lateral o en una barra de migas con subcarpetas arriba de la lista; «Mover a…» y arrastrar y soltar (reutilizando la selección múltiple); búsqueda global que ignora carpetas y muestra la ruta; documentos compartidos y exportación (ZIP) respetan la estructura; papelera y recuento; pruebas de aislamiento por `owner`. **Esfuerzo:** L.

## 5. Recordatorios fijos
1. **Entrar con Google (T-F01)**: hacerlo **solo cuando el dominio y el despliegue estén hechos**. Recordárselo al dueño al cerrar el despliegue.
2. **Revisar la marca (T-M01)** antes de comprar el dominio.
3. Al terminar cada tarea: pruebas, textos ES/EN, estos docs, la spec 04 y el flujo visual.
