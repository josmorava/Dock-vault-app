# Flujo de la App — DocVault

## 1. Mapa de navegación

```
/login
  └─► /documents (home tras login)
        ├─► /documents?category=X&tag=Y&q=texto   (filtros/búsqueda)
        ├─► /documents/new                         (modal/página de subida)
        ├─► /documents/:id                         (detalle: preview + nota + metadata)
        │     ├─► editar (categoría, tags, nota, reemplazar archivo)
        │     ├─► descargar
        │     └─► eliminar → papelera (confirmación)
        ├─► /notes                                  (listado de notas independientes)
        │     └─► modal «Nueva nota» / «Editar nota» (con eliminar, vencimiento y recordatorio)
        ├─► /reminders                              (avisos: campana de la cabecera)
        ├─► /trash                                  (papelera: restaurar o eliminar para siempre; 30 días)
        └─► /settings
              ├─► perfil (nombre, idioma, tema, instalar la app)
              ├─► organización (categorías y etiquetas)
              ├─► notificaciones (avisos push en este dispositivo)
              ├─► seguridad (email, contraseña, tiempo de sesión)
              ├─► actividad (dispositivos conectados e historial)
              └─► usuarios (crear usuario; contraseña temporal, solo en desarrollo) [solo admin]

  Estados del sistema: sesión expirada → /login · bloqueo por intentos · 403 / 404 / 500
```

## 2. Flujo: Login
1. Usuario abre la app → si no hay sesión activa, redirige a `/login`.
2. Ingresa email + contraseña (el campo de contraseña tiene un botón con un ojo para verla u ocultarla mientras se escribe).
3. Si falla 5 veces → bloqueo temporal (django-axes).
4. Login exitoso → redirige a `/documents`.
5. Sesión inactiva > 30 min → próxima acción fuerza logout con mensaje "Tu sesión expiró" (texto traducido según el idioma activo).
6. Idioma en el login: se aplica en este orden: `?lang=` → cookie `user_language` → idioma del navegador → español. La pantalla de login tiene un selector de idioma (ES / EN) que guarda la cookie. Si el idioma del perfil del usuario es distinto al de la página de login, al entrar la página se recarga por completo para que toda la interfaz pase al idioma del perfil.

## 2b. Flujo: Restablecer la contraseña (spec 04 4.18)
1. En el login, «¿Olvidaste tu contraseña?» → `/forgot-password`: se escribe el correo (se valida mientras se escribe) → «Enviar enlace».
2. La pantalla dice siempre lo mismo («Si existe una cuenta con ese correo, te enviamos un enlace…»), exista o no. Si existe, llega un correo (en el idioma de la cuenta) con un enlace que funciona una vez y caduca en 15 minutos.
3. El enlace abre `/reset-password/…`: nueva contraseña + confirmación (mínimo 8 caracteres, validación en línea y la de Django). Si el enlace ya se usó o caducó, la pantalla lo dice y ofrece «Pedir un enlace nuevo». Al guardar, vuelve al login (`/login?password_updated=1`) con un **aviso fijo** «Contraseña actualizada…» dentro de la tarjeta (no un aviso de 7 s, que se podía perder).
4. Al guardar: se cierran las sesiones abiertas de esa cuenta, se levanta el bloqueo por intentos fallidos y se vuelve al login con «Contraseña actualizada».
5. Límite: 3 solicitudes por hora por correo y 10 por IP (la respuesta no cambia).

## 3. Flujo: Subir documento
1. Desde `/documents`, botón «Subir documento» (en el listado vacío hay otro igual). En móvil el botón flotante «+» y la cámara llegan con la app móvil (Capacitor).
2. Ventana modal con:
   - Zona para **arrastrar y soltar** o elegir el archivo (muestra tipos permitidos y el límite de 25 MB). Antes de enviar, el navegador comprueba extensión y tamaño; el servidor repite todo y además mira el **contenido real** del archivo.
   - Nombre del documento (se rellena con el nombre del archivo, editable).
   - Categoría (obligatoria): stickers de color que se eligen como un grupo de radios; la primera (Identidad) viene marcada.
   - Etiquetas libres como chips (Enter o coma para añadir, hasta 10; sugiere las ya usadas).
   - Fecha de vencimiento (opcional) y nota en texto plano (opcional).
3. Tras elegir el archivo la zona muestra su nombre y tamaño. La **miniatura** (imágenes, HEIC, PDF y también Word/Excel `.docx`/`.xlsx`, que se dibujan con el principio del contenido) se genera en el servidor y aparece en la tarjeta de la **cuadrícula**; la vista lista no carga miniaturas (solo un icono, extensión y datos). Los `.doc`/`.xls` antiguos muestran un icono con su extensión.
4. Confirmar → barra de progreso → aviso «Documento subido.» → el modal se cierra y el documento nuevo queda arriba del listado. Si el mismo archivo (mismo `sha256`) ya existía, se sube igual y el aviso lo indica con el nombre del existente.
5. Si algo falla, el modal sigue abierto con el motivo junto al campo (archivo vacío, demasiado grande, tipo no permitido, contenido que no coincide con la extensión…).
6. **Consola:** cada intento deja su resultado con la causa, en el servidor (`docker compose logs -f backend`) y, en desarrollo, también en la consola del navegador (`[DocVault] upload :: …`). Ver TRD §12.

## 4. Flujo: Buscar/filtrar documentos
1. Barra de búsqueda superior: busca en nombre, nombre del archivo, nota y etiquetas, sin distinguir mayúsculas ni acentos («cedula» encuentra «Cédula»). El atajo **⌘K** (Mac) o **Ctrl+K** lleva el cursor a la búsqueda desde cualquier parte de la página.
2. Chips de categoría debajo de la barra: «Todas» más una por categoría; pulsar una filtra y pulsarla de nuevo la quita. Debajo, otra fila con las **etiquetas** en uso (chip con su número; pulsar filtra, pulsar de nuevo quita). Ambas filas se desplazan en horizontal sin barra, con **flechas animadas** a los lados (solo aparecen si hay más chips en esa dirección) y también se arrastran con el dedo.
3. Filtro de etiqueta (lista desplegable con el número de documentos de cada etiqueta; solo salen las que se usan).
4. Los resultados se actualizan solos (a los 300 ms de dejar de teclear; Enter lo hace al instante) sin recargar la página (recarga parcial de Inertia). La URL guarda los filtros (`?q=…&category=…`) para poder recargar o compartir el enlace; solo lleva lo que se aparta del valor por defecto.
5. Controles adicionales: **Favoritos** (estrella), **Por vencer** (documentos con `expiration_date` en los próximos 30 días o ya vencidos), **ordenar** (más recientes, nombre A-Z sin tener en cuenta acentos, fecha de vencimiento con los que no tienen fecha al final) y alternar **cuadrícula / lista**. La vista (cuadrícula o lista) es una preferencia de este navegador y se recuerda; no va en la URL. Los filtros se combinan entre sí. Un documento con fecha próxima o vencida muestra un aviso en su tarjeta o fila.
6. **15 documentos por carga:** debajo de la lista, el botón «Cargar más» añade los 15 siguientes (con los mismos filtros) sin recargar la página (se oculta cuando ya no hay más). Al cambiar búsqueda, filtros u orden, la lista vuelve a empezar. La URL guarda cuántas páginas se cargaron (`?page=N`): al recargar o con «Volver a Documentos» se ve lo mismo que antes. El orden por nombre es el alfabético español (la «ñ» después de la «n»).
7. El contador bajo el título dice «23 documentos» o, con filtros, «2 resultados».
8. Sin resultados: estado vacío con el mensaje «No encontramos documentos con esos filtros» y un botón «Limpiar filtros» (quita todos los filtros y conserva el orden). «Limpiar filtros» también aparece junto a los controles mientras haya alguno activo. Si la biblioteca está vacía no se muestra la barra de filtros.

## 5. Flujo: Ver/editar/eliminar documento
1. Tap/click en cualquier parte de la tarjeta → página de detalle (`/documents/:id/`) con la vista previa grande. Un documento ajeno o inexistente da 404.
2. Acciones: Descargar / Editar / Reemplazar archivo / Marcar favorito / Eliminar. El detalle muestra vista previa (imagen en línea; PDF en visor incrustado en escritorio y, en móvil, miniatura con botón «Abrir PDF»; HEIC como su JPEG; Word/Excel solo ícono y descarga), categoría, tags, nota, vencimiento, tamaño, fecha de subida, nombre del archivo original y la huella `sha256`. «Descargar» entrega siempre el archivo original; «Abrir en una pestaña nueva» solo aparece si hay vista previa.
   - **Reverso (paso 2.10):** una foto puede llevar reverso (se añade al subir, opcional, o desde el detalle: añadir, cambiar, descargar, quitar). En el detalle la imagen se voltea con un toque, Enter/Espacio o deslizando a un lado, con una pista tenue «Toca para ver el reverso».
   - **Pantalla completa:** botón con ícono abajo a la derecha de la vista previa (imagen, reverso y PDF; en móvil el PDF sigue con «Abrir PDF»). Esc o la X salen.
3. **Mobile (con la app móvil):** swipe izquierda sobre la tarjeta en el listado revela accesos directos a Editar/Eliminar sin entrar al detalle.
4. **Editar** abre un modal con los mismos campos que la subida (nombre, categoría, etiquetas, vencimiento y nota); los errores salen junto a cada campo y el servidor deja en el log qué campos cambiaron.
5. **Reemplazar archivo** abre un modal con la zona de arrastrar y soltar y las mismas validaciones que la subida. Conserva nombre, categoría, etiquetas y nota; si se elige el mismo archivo que ya tiene el documento se rechaza, y si el nuevo ya existe como otro documento se avisa. El archivo anterior (y su miniatura) se borran solo cuando el cambio se confirma.
6. **Favorito** es un botón que alterna el estado; la estrella aparece en el título y en la tarjeta del listado.
7. Eliminar pide confirmación («¿Mover a la papelera?», botón «Mover a la papelera» a la derecha). El documento va a la **papelera** con sus archivos y etiquetas y se vuelve al listado con el aviso «Documento movido a la papelera. Puedes restaurarlo durante 30 días.».

## 5b. Flujo: Papelera (spec 04)
1. «Papelera» en el menú lateral y en la barra inferior. Lista documentos y notas borrados (más recientes primero) con «En la papelera desde…» y los días que faltan.
2. «Restaurar» lo devuelve a su sitio. «Eliminar definitivamente» y «Vaciar papelera» piden confirmación (no se puede deshacer).
3. A los 30 días se elimina solo (cron diario `purge_trash`; también al abrir la papelera).
4. **Selección múltiple:** cada fila tiene su casilla; con alguna marcada sale la barra inferior («N seleccionados», «Seleccionar todos», «Cancelar», «Restaurar», «Eliminar» con confirmación).

## 5c. Flujo: Selección múltiple en Documentos (spec 04)
1. «Seleccionar» (arriba) activa el modo, en cuadrícula y en lista: tocar una tarjeta o fila la marca en lugar de abrirla (casilla amarilla, borde grueso).
2. La barra inferior muestra «N seleccionados», «Seleccionar todos», «Cancelar» y «Mover a la papelera» (pide confirmación; se pueden restaurar 30 días). Al filtrar o cambiar de página lo que ya no se ve deja de estar marcado.

## 5d. Flujo: Acciones rápidas y visor (spec 04, 2026-12-09)
1. **Menú «⋯»** en cada tarjeta o fila (abrir, añadir/quitar favorito, editar, mover a la papelera con confirmación). Editar abre el detalle con la ventana de edición.
2. **Mayús+clic** en modo selección marca un rango; las **Notas** también tienen «Seleccionar» y «Papelera» en bloque (en móvil el botón dice «Papelera»).
3. Al mover a la papelera sale el aviso con **«Deshacer»** (restaura lo movido y la lista se actualiza sin recargar).
4. Al abrir un documento con miniatura, la imagen «vuela» al detalle (View Transition; sin soporte, navega normal). Las tarjetas entran escalonadas (se puede desactivar).
5. **Visor a pantalla completa:** zoom con rueda, pellizco, doble toque o botones (teclas + − 0 R), arrastrar para mover, girar, miniaturas Frente/Reverso, descargar y compartir. En PDF, barra propia sobre el lector del navegador.
6. **Formularios:** fechas con calendario propio (Hoy/Borrar), etiquetas con sugerencias de colores, mensajes de validación bajo el campo y «Cambios sin guardar».

## 6. Flujo: Notas
1. `/notes` lista las notas independientes en tarjetas, por fecha de edición (o por título A-Z), con buscador sin acentos (título y contenido) y «Cargar más» (15 por carga).
2. «Nueva nota» abre un **modal** (decisión 2026-12-05, como en Documentos): título obligatorio + contenido opcional (hasta 20 000 caracteres, con contador) → guardar. Tocar una tarjeta abre el mismo modal para editar, con «Eliminar» (pide confirmación). Si se cierra con cambios sin guardar, pregunta «¿Descartar los cambios?».
3. **Vencimiento y recordatorio (spec 03 §11, 2026-12-06):** el modal tiene «Fecha de vencimiento (opcional)» y «Recordarme el (opcional)» (fecha y hora, en la hora de la app). Un recordatorio en el pasado se rechaza solo si se acaba de cambiar. La tarjeta muestra la etiqueta «Vencido» / «Vence en N días» (≤ 30 días) y la del recordatorio. Se puede ordenar por vencimiento.
4. **Avisos:** la campana de la cabecera lleva a `/reminders/` y muestra cuántos quedan pendientes (recordatorios que llegaron + notas y documentos vencidos o por vencer). La página tiene cuatro secciones: Recordatorios (con «Entendido» y «Marcar todos como vistos»), Vencidos, Por vencer y Próximos recordatorios; cada aviso abre su nota (`/notes/?open=<id>`) o su documento. Al entrar, si hay avisos, sale «Tienes N avisos pendientes».
5. **Notificación push:** si se activa en Ajustes → Notificaciones, el teléfono o navegador recibe «Recordatorio» / «Por vencer» / «Vencido» + el título, una sola vez por aviso (cambiar la fecha lo vuelve a armar); tocarla abre el aviso.
6. Notas por documento se editan directamente desde el detalle del documento (no aparecen en `/notes`, están claramente diferenciadas en UI con un ícono/label "Nota del documento").

## 7. Flujo: Ajustes
1. `/settings` con tabs: Perfil, Organización, Notificaciones, Seguridad, **Apariencia**, Actividad, Usuarios (si aplica rol admin). **Apariencia:** tamaño de letra, contraste alto y animaciones (se guardan en el navegador); el tema ofrece «Automático».
   - En **Notificaciones**: «Activar» pide permiso al navegador y suscribe este dispositivo; luego «Enviar una prueba» y «Desactivar». Explica si el navegador no es compatible, si las bloqueó o, en iPhone/iPad, que primero hay que añadir DocVault a la pantalla de inicio.
   - En **Perfil**: nombre e **idioma de la interfaz** (Español / English). Al guardar, la página se vuelve a renderizar en el idioma elegido sin cerrar sesión; la preferencia queda en `User.language` y aplica en todos los dispositivos.
2. Tab **Organización** (gestión de categorías y etiquetas; cada fila muestra cuántos documentos usa):
   - **Categorías (por usuario):** cada cuenta empieza con las 8 base, **bloqueadas** (candado cerrado), y puede crear más. Todas se pueden editar (nombre y color); el candado se abre y se cierra con un clic y, **cerrado, impide eliminar**. Eliminar pide confirmación; con candado el botón está desactivado y explica por qué. Si tiene documentos, el diálogo pide «Mover sus documentos a…» (otra categoría) y los mueve antes de borrarla. Una base eliminada aparece en «Categorías predefinidas eliminadas» con «Restaurar» / «Restaurar todas» y vuelve con el candado cerrado. No se aceptan nombres repetidos.
   - **Etiquetas:** renombrar (no se acepta un nombre que ya exista) y eliminar con confirmación («Se quitará de N documentos, que se quedan en tu biblioteca»). Se crean al subir o editar un documento. Si hay etiquetas sin documentos, «Eliminar N etiquetas sin uso» las borra de una vez.
3. Cambiar email → confirma con contraseña actual.
4. Cambiar contraseña → pide contraseña actual + nueva + confirmación.
5. Tiempo de sesión por inactividad (en Seguridad): el usuario elige cuántos minutos (mínimo 5, máximo 480).
6. Crear usuario (solo admin; pestaña **Usuarios**) → nombre (obligatorio) + email + contraseña temporal (con botón para verla). Se rechaza un email repetido o una contraseña débil (mínimo 8 caracteres, no común, no solo números). El usuario nuevo es un usuario normal con su biblioteca vacía; para darle rol de administrador se usa el panel de Django (URL secreta). Puede cambiar su contraseña en Ajustes → Seguridad. En el alcance personal no hay recuperación de contraseña por correo: un admin puede restablecerla.

## 7b. Estados del sistema
- **Sesión expirada:** redirige a `/login` con el aviso "Tu sesión expiró". Si caduca en mitad de una acción (favorito, reemplazar, eliminar…), tras volver a entrar se regresa a la página en la que estaba el usuario.
- **Bloqueo por intentos:** tras 5 fallos se muestra "Demasiados intentos. Vuelve a intentarlo en 1 hora." (HTTP 429 con página propia, traducida).
- **Raíz del sitio (`/`):** sin sesión lleva al login; con sesión, a Documentos. Una URL que no existe no da error técnico: muestra la página 404.
- **403 / 404 / 500:** página con título grande, mensaje corto y botón "Volver a Documentos"; la de 500 no muestra detalles técnicos. En desarrollo (`DEBUG=True`) la 404 también se ve así (`SHOW_ERROR_PAGES`); la de 500 muestra la traza para poder depurar.
- **Archivo no encontrado o sin permiso:** el documento ajeno responde igual que uno inexistente (404), para no revelar su existencia.

## 8. Interacciones móviles (Capacitor)
- **Pull-to-refresh** en `/documents` y `/notes` para recargar listado.
- **Swipe actions** en tarjetas de lista (editar/eliminar).
- **Cámara nativa** en el flujo de subida (botón "Tomar foto" además de "Elegir archivo").
- **Tema claro/oscuro:** si la persona no ha elegido, la app arranca con el tema del navegador o del sistema operativo (y lo sigue si cambia); el botón de la barra alterna solo entre claro y oscuro y recuerda la elección. En Ajustes → Perfil el selector de tema ofrece las mismas dos opciones.
- **Idioma** de la app: usa la preferencia del usuario; si aún no hay sesión, el idioma del dispositivo (con fallback a español).

## 9. Textos de la interfaz
Todo mensaje, etiqueta, error, toast y texto de confirmación que aparece en estos flujos (por ejemplo "¿Eliminar [nombre]?", "Tu sesión expiró", "Aún no tienes documentos") es una cadena traducible con `gettext` y vive en los archivos `.po`, nunca fijo en el código.
