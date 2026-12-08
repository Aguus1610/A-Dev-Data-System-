Endpoints (todos SIN EJECUTAR): GET /health · POST /api/setup · POST /api/auth/login · POST /api/users (owner) · GET /api/categories · POST /api/bootstrap-categories ·
POST /api/products (idempotente) · GET /api/inventory?q= · GET /api/movements · POST /api/invoices/preview · POST /api/invoices/confirm · POST /api/import/excel (confirm=false: revisión; true: importa) ·
GET /api/export/xlsx · GET /api/export/tiendanube.csv (409 si la plantilla no está verificada) · POST /api/products/{id}/photos · GET /api/export/photos.zip.
Todos filtran por store_id del token y exigen permiso del rol.
