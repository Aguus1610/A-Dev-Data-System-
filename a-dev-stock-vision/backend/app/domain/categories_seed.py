SEED = {
 "Remeras": ["Manga corta", "Manga larga", "Musculosas", "Chombas", "Tops"],
 "Pantalones": ["Jeans", "Joggers", "Cargo", "Vestir", "Calzas"],
 "Pantalones cortos": ["Shorts", "Bermudas"],
 "Buzos": ["Con capucha", "Sin capucha", "Con cierre", "Sweaters"],
 "Abrigos": ["Camperas", "Chalecos", "Tapados", "Sacos"],
 "Otras prendas": ["Camisas", "Vestidos", "Polleras", "Ropa interior", "Ropa deportiva"],
 "Calzado": ["Zapatillas", "Zapatos", "Sandalias", "Ojotas", "Botas"],
 "Accesorios": ["Cinturones", "Billeteras", "Tarjeteros", "Carteras", "Bolsos", "Mochilas", "Lentes", "Gorras", "Sombreros", "Bijouterie", "Otros"],
}
# Talle no es obligatorio en todas las categorías (spec §6)
SIZE_REQUIRED = {"Remeras", "Pantalones", "Pantalones cortos", "Buzos", "Abrigos", "Otras prendas", "Calzado"}


def make_sku(prefix: str, seq: int) -> str:
    """SKU persistente: se asigna una vez y NO se recalcula si cambia la categoría o descripción."""
    return f"{prefix.upper()[:3]}-{seq:05d}"
