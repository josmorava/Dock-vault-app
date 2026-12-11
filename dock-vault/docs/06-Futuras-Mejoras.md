# Futuras Mejoras — DocVault
Roadmap post-Fase 1, no bloqueante para el MVP.

## Seguridad
- 2FA (TOTP) para el login, dado que hay documentos de identidad.
- Cifrado de archivos en reposo a nivel de aplicación (cifrar antes de subir a R2, clave derivada del usuario).
- Log de auditoría (quién vio/descargó qué documento y cuándo).

## Producto comercial (después de que la versión personal funcione sin problemas en local)
- Registro público con verificación de email y recuperación de contraseña.
- Planes y cuotas de almacenamiento (el medidor de espacio del diseño ya está previsto); cobro con Stripe en web y Google Play Billing en Android.
- Términos, privacidad, eliminar cuenta y exportar todos los datos (obligatorios para publicar en Play Store).
- 2FA, auditoría de accesos y límites de abuso antes de abrirla a terceros; decidir el cifrado propio de la aplicación.
- Backups verificados, monitoreo (Sentry) y soporte.
- Ideas de monetización y comparación con la competencia: ver el estudio local `analisis/00-estudio-legalys-app.md`.

## Acceso y cuentas (decisiones y lista de tareas en `08-Ronda-de-Mejoras.md`)
- Registro con **giro** entre inicio de sesión y registro (4 propuestas en el artefacto; recomendadas A en escritorio y D en móvil) y **correo de confirmación** (enlace de 24 h, un solo uso).
- **Entrar con Google** (django-allauth; solo vincular si `email_verified`; las cuentas sin contraseña necesitan «Crear contraseña»). Depende del dominio.
- Interruptor `ALLOW_SIGNUP` / invitaciones, Turnstile, cuotas por usuario, términos y privacidad, eliminar cuenta y exportar datos antes de abrir el registro.
- **Confirmar el correo nuevo** al cambiarlo en Ajustes (hoy se aplica al instante).

## Documentos
- Fecha de vencimiento por documento (el campo ya existe en el MVP): **recordatorios automáticos** (email/push) 30/15/7 días antes.
- ~~OCR para extraer texto y sugerir fecha de vencimiento~~ ❌ descartado por el dueño (2026-12-11).
- Compartir un documento puntual vía link temporal firmado (para trámites con terceros).
- Carpetas y subcarpetas para organizar documentos (hoy se organizan con categorías + etiquetas; decisión del 2026-11-24).
- ~~Papelera con retención de 30 días~~ ✅ hecha el 2026-12-06 (spec 04).
- ~~Restablecer la contraseña por email~~ ✅ hecho el 2026-12-09 (spec 04 4.18). La contraseña temporal del admin queda solo para desarrollo (apagada en producción).
- Correos de aviso (vencimientos y recordatorios) usando el mismo envío SMTP, además de las notificaciones push.
- Avisos de seguridad: email o push (ya hay envío de correo) al iniciar sesión en un dispositivo nuevo (los datos ya están en Ajustes → Actividad).
- Exportar todo el archivo personal en un ZIP de respaldo descargable.
- Versionado de documentos (historial de reemplazos, no solo el último archivo).

## Multiusuario
- Decidido el 2026-12-11: **solo administrador y miembro**; el administrador gestiona cuentas y ve el registro de actividad (docs/08 §2.9). Espacios compartidos y compartir categorías entre cuentas: descartado por ahora.

## Idiomas
- Añadir italiano y portugués (ya existen como ejemplo en Corpus App): basta crear `locale/<idioma>/LC_MESSAGES/*.po` y registrarlos en `LANGUAGES`.
- Correos y notificaciones traducidos según el idioma del usuario.

## Mobile / Capacitor
- Notificaciones push para recordatorios de vencimiento.
- Modo offline con sincronización posterior (cache local de metadata, no de archivos completos).
- Biometría (Face ID/huella) como capa adicional antes de abrir la app, vía Capacitor.

## Infraestructura
- Dominio propio: hace falta para que el correo (Resend) llegue a otras personas y para la URL pública con HTTPS (en Cloudflare Registrar, `docvaultapp.dev` ronda 12 USD/año; «docvault» está tomado).
- Dominio propio si el proyecto crece más allá de uso personal.
- Monitoreo básico (Sentry) para errores en producción.
- Backups verificados automáticamente (test de restauración periódico).
