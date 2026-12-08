import re


def normalize_cuit(s: str) -> str | None:
    d = re.sub(r"\D", "", s or "")
    return d if len(d) == 11 else None

def is_valid_cuit(s: str) -> bool:
    d = normalize_cuit(s)
    if not d:
        return False
    w = [5, 4, 3, 2, 7, 6, 5, 4, 3, 2]
    r = 11 - sum(int(a) * b for a, b in zip(d[:10], w)) % 11
    dv = {11: 0, 10: 9}.get(r, r)
    return dv == int(d[10])
