# Reglas de inventario
Sumar (`receive`) ≠ reemplazar (`count`). Todo movimiento: usuario, motivo, antes/después, idempotency key. Sin stock negativo. Propósito de importación: sumar stock / solo vincular / actualizar costos / recuento / histórica (no toca stock).
Vincular fotos a un renglón facturado nunca crea unidades extra; sobre-asignación bloqueada salvo motivo explícito. Cobertura: `tests/unit/test_core.py::Inventory`.
