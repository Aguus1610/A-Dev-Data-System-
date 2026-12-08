# Arquitectura (referencia ISO/IEC/IEEE 42010)
PWA React (IndexedDB + outbox idempotente) → API FastAPI → servicios de dominio → SQLAlchemy (SQLite dev / PostgreSQL prod, compatible con Supabase como Postgres gestionado).
Proveedores de IA detrás de `Provider`; sin credenciales: `NullProvider` y carga manual. Multicomercio: `store_id` en cada tabla desde el día 1.
