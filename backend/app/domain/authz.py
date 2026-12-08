"""Permisos por rol y aislamiento entre comercios (Tarea 1). Puro y probado; la API lo aplica en cada endpoint."""
ROLE_PERMS = {
    "owner": {"read", "product.write", "inventory.write", "invoice.import", "invoice.confirm", "export", "import.excel", "category.write", "user.admin", "audit.read"},
    "operator": {"read", "product.write", "inventory.write", "invoice.import", "invoice.confirm", "export", "import.excel"},
    "viewer": {"read", "export"},
}


class Forbidden(Exception): ...


def can(role: str, action: str) -> bool:
    return action in ROLE_PERMS.get(role, set())


def require(role: str, action: str) -> None:
    if not can(role, action):
        raise Forbidden(f"el rol {role!r} no puede {action}")


def ensure_same_store(user_store: str, resource_store: str | None) -> None:
    """Un recurso de otro comercio se trata como inexistente (no filtra su existencia)."""
    if resource_store != user_store:
        raise Forbidden("recurso no encontrado")
