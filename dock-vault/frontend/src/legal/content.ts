/** Términos y política de privacidad. Son contenido jurídico versionado (cada cambio sube `TERMS_VERSION` en el
 *  servidor y pide aceptarlos de nuevo), no textos de interfaz: por eso viven aquí y no en los catálogos .po.
 *  Un borrador redactado desde lo que la app hace de verdad; debe revisarlo un abogado antes de abrir el registro. */

export interface LegalSection {
  heading: string;
  body: string[];
}
export interface LegalDoc {
  title: string;
  intro: string;
  sections: LegalSection[];
}
export type LegalKind = "terms" | "privacy";
export type LegalLocale = "es" | "en";

const privacyEs: LegalDoc = {
  title: "Política de privacidad",
  intro: "DocVault es un lugar privado para guardar tus documentos importantes. Aquí explicamos qué datos guardamos, para qué, cuánto tiempo y qué puedes hacer con ellos.",
  sections: [
    { heading: "Qué datos guardamos", body: ["Tu cuenta: nombre, correo y una huella de tu contraseña (nunca la contraseña en sí).", "Lo que subes: documentos, notas, categorías, etiquetas, fechas de vencimiento y recordatorios.", "Actividad de la cuenta: acciones realizadas (por ejemplo «subió un documento»), con fecha, tipo de navegador y dirección IP, y los dispositivos con sesión abierta.", "Si activas los avisos, la dirección técnica de tu navegador o teléfono para enviarte notificaciones."] },
    { heading: "Para qué los usamos", body: ["Solo para ofrecerte el servicio: guardar y mostrar tus documentos, avisarte de vencimientos, proteger tu cuenta (avisos de inicios de sesión nuevos, límites de intentos) y restablecer tu contraseña.", "No vendemos tus datos, no los usamos para publicidad ni para entrenar modelos, y no usamos cookies de seguimiento."] },
    { heading: "Quién puede ver tus documentos", body: ["Solo tú. Los administradores del servicio pueden gestionar cuentas y ver cuántos documentos tiene cada una, cuánto espacio ocupa y un registro de actividad con el tipo de objeto, pero no leen el contenido ni los títulos de tus documentos o notas.", "Si creas un enlace temporal, cualquiera que tenga ese enlace (y la contraseña, si la pones) podrá descargar ese documento hasta que caduque o lo revoques."] },
    { heading: "Dónde se guardan y quién nos ayuda", body: ["Los archivos se guardan en un almacenamiento en la nube de Cloudflare (R2), los datos de la cuenta en una base de datos PostgreSQL en nuestro proveedor de alojamiento y los correos se envían con Resend. Estos proveedores tratan los datos solo para prestarnos su servicio.", "La conexión con la app va cifrada (HTTPS)."] },
    { heading: "Cuánto tiempo los conservamos", body: ["Lo que mandas a la papelera se elimina para siempre a los 30 días. El historial de actividad se borra a los 180 días.", "Si eliminas tu cuenta, se programa su borrado a 14 días (puedes cancelarlo entrando de nuevo); pasado ese plazo se borran tus datos y archivos. Las copias de seguridad antiguas que aún los contengan expiran de forma automática en un plazo corto.", "Las cuentas que nunca confirman su correo se borran a los 7 días."] },
    { heading: "Tus derechos", body: ["Puedes consultar tus datos en la app, descargar una copia completa (Ajustes → Tus datos), corregirlos y eliminar tu cuenta cuando quieras.", "Para cualquier consulta sobre tus datos, escríbenos al contacto indicado al final."] },
    { heading: "Cookies", body: ["Solo usamos cookies necesarias: la sesión, la protección contra falsificación de formularios, el idioma, el tema y una marca firmada de tu navegador para avisarte de inicios de sesión nuevos."] },
    { heading: "Cambios", body: ["Si cambiamos esta política de forma importante, te lo diremos y la versión aceptada quedará registrada en tu cuenta."] },
  ],
};

const privacyEn: LegalDoc = {
  title: "Privacy policy",
  intro: "DocVault is a private place to keep your important documents. This page explains which data we keep, why, for how long and what you can do with it.",
  sections: [
    { heading: "What data we keep", body: ["Your account: name, email and a hash of your password (never the password itself).", "What you upload: documents, notes, categories, tags, expiry dates and reminders.", "Account activity: actions taken (for example “uploaded a document”), with date, browser type and IP address, and the devices that are signed in.", "If you turn on notifications, the technical address of your browser or phone so we can send them."] },
    { heading: "What we use it for", body: ["Only to provide the service: store and show your documents, remind you of expiry dates, protect your account (new sign-in alerts, attempt limits) and reset your password.", "We do not sell your data, use it for advertising or to train models, and we do not use tracking cookies."] },
    { heading: "Who can see your documents", body: ["Only you. Administrators of the service can manage accounts and see how many documents each one has, how much space it uses and an activity log with the type of object, but they cannot read the contents or titles of your documents or notes.", "If you create a temporary link, anyone who has it (and the password, if you set one) can download that document until it expires or you revoke it."] },
    { heading: "Where it is stored and who helps us", body: ["Files are stored in Cloudflare cloud storage (R2), account data in a PostgreSQL database at our hosting provider, and emails are sent with Resend. These providers process data only to deliver their service to us.", "The connection to the app is encrypted (HTTPS)."] },
    { heading: "How long we keep it", body: ["Whatever you move to the trash is deleted for good after 30 days. The activity history is deleted after 180 days.", "If you delete your account, the deletion is scheduled in 14 days (you can cancel it by signing in again); after that your data and files are deleted. Older backups that may still contain them expire automatically after a short period.", "Accounts that never confirm their email are deleted after 7 days."] },
    { heading: "Your rights", body: ["You can view your data in the app, download a full copy (Settings → Your data), correct it and delete your account whenever you want.", "For any question about your data, write to the contact shown at the end."] },
    { heading: "Cookies", body: ["We only use necessary cookies: the session, protection against forged forms, language, theme and a signed mark of your browser to alert you about new sign-ins."] },
    { heading: "Changes", body: ["If we change this policy in a significant way we will tell you, and the version you accepted is recorded in your account."] },
  ],
};

const termsEs: LegalDoc = {
  title: "Términos de uso",
  intro: "Al crear una cuenta en DocVault aceptas estos términos y la política de privacidad.",
  sections: [
    { heading: "El servicio", body: ["DocVault te permite guardar documentos y notas privados, organizarlos, buscarlos y recibir avisos de vencimiento. Es un servicio en desarrollo: puede cambiar y tener errores."] },
    { heading: "Tu cuenta", body: ["Eres responsable de la contraseña y de lo que ocurra con tu cuenta. Usa una contraseña única y avísanos si crees que alguien entró sin permiso.", "Debes dar un correo propio y real. No se permiten correos temporales."] },
    { heading: "Tu contenido", body: ["Tus documentos son tuyos. Nos das permiso solo para guardarlos y mostrártelos a ti (o a quien tú compartas con un enlace temporal).", "No subas contenido ilegal ni que vulnere derechos de otras personas, ni material con virus. Podemos suspender cuentas que incumplan esto o abusen del servicio."] },
    { heading: "Uso aceptable", body: ["No intentes acceder a cuentas ajenas, saturar el servicio, saltarte sus límites ni usarlo para enviar correo no deseado."] },
    { heading: "Copias y disponibilidad", body: ["Hacemos copias de seguridad, pero el servicio se ofrece «tal cual», sin garantía de disponibilidad continua. Te recomendamos descargar una copia de tus datos de vez en cuando (Ajustes → Tus datos)."] },
    { heading: "Eliminar tu cuenta", body: ["Puedes eliminar tu cuenta cuando quieras. Se borra a los 14 días, salvo que vuelvas a entrar antes. También podemos cerrar cuentas inactivas o sin confirmar."] },
    { heading: "Responsabilidad", body: ["En la medida que permita la ley, no respondemos por pérdidas indirectas ni por datos perdidos por causas fuera de nuestro control."] },
    { heading: "Cambios", body: ["Si cambiamos estos términos de forma importante te lo diremos y la versión aceptada quedará registrada."] },
  ],
};

const termsEn: LegalDoc = {
  title: "Terms of use",
  intro: "By creating a DocVault account you accept these terms and the privacy policy.",
  sections: [
    { heading: "The service", body: ["DocVault lets you store private documents and notes, organize and search them and get expiry reminders. It is a service under development: it can change and have errors."] },
    { heading: "Your account", body: ["You are responsible for your password and for what happens in your account. Use a unique password and tell us if you think someone got in without permission.", "You must give a real email address of your own. Temporary emails are not allowed."] },
    { heading: "Your content", body: ["Your documents are yours. You give us permission only to store them and show them to you (or to whoever you share with a temporary link).", "Do not upload illegal content, content that infringes other people's rights, or files with viruses. We may suspend accounts that break this or abuse the service."] },
    { heading: "Acceptable use", body: ["Do not try to access other accounts, overload the service, get around its limits or use it to send spam."] },
    { heading: "Backups and availability", body: ["We make backups, but the service is provided “as is”, with no guarantee of continuous availability. We recommend downloading a copy of your data from time to time (Settings → Your data)."] },
    { heading: "Deleting your account", body: ["You can delete your account whenever you want. It is erased after 14 days unless you sign in again before then. We may also close inactive or unconfirmed accounts."] },
    { heading: "Liability", body: ["To the extent the law allows, we are not liable for indirect losses or for data lost for reasons beyond our control."] },
    { heading: "Changes", body: ["If we change these terms in a significant way we will tell you, and the accepted version is recorded."] },
  ],
};

export const LEGAL: Record<LegalLocale, Record<LegalKind, LegalDoc>> = {
  es: { terms: termsEs, privacy: privacyEs },
  en: { terms: termsEn, privacy: privacyEn },
};

/** El documento en el idioma activo (español por defecto). */
export function legalDoc(kind: LegalKind, locale: string): LegalDoc {
  return LEGAL[locale.startsWith("en") ? "en" : "es"][kind];
}
