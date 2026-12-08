# Pipeline de IA
`Provider` (OpenAI-compatible, Gemini, Null) → `CachedAnalyzer` (caché SHA-256, reintentos, límite, registro de uso) → `validate_analysis` (esquema, nulos, categorías fuera de catálogo = pendientes de aprobación).
La confianza es heurística (no probabilidad calibrada). Los adaptadores HTTP **no se probaron contra las APIs reales**; nombres de modelo y claves por entorno. Costo estimado: pendiente.
