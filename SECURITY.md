# Seguridad
Reporte de vulnerabilidades: privado al equipo de A-Dev Software (definir contacto antes de publicar).
Implementado: validación de archivos por contenido (magic bytes) y tamaño, claves de IA solo en backend (variables de entorno), scrypt para contraseñas,
tokens firmados con expiración, `store_id` en todas las tablas, texto de documentos tratado como dato no confiable (`sanitize_untrusted`).
Pendiente (ver PROJECT_STATUS): filtrado por `store_id` en todos los endpoints, rate limiting, CSRF/CORS definidos, backups/restauración, borrado controlado, revisión OWASP ASVS real,
revisión legal de la Ley 25.326 (Argentina) y de datos personales de compradores presentes en facturas. No se declara cumplimiento de ninguna norma.
