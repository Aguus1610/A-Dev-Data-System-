"""Diccionario de equivalencias por proveedor con historial (spec §15). Sin reentrenar modelos."""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Entry:
    raw: str; interpretation: str; supplier: str; context: str; user: str
    confirmed: bool; at: str
    history: list[dict] = field(default_factory=list)


class SupplierDictionary:
    def __init__(self): self._e: dict[tuple[str, str], Entry] = {}

    def propose(self, supplier, raw, interpretation, *, user, context="", confirmed=False):
        k = (supplier, raw.upper().strip())
        now = datetime.now(timezone.utc).isoformat()
        if k in self._e:
            e = self._e[k]
            e.history.append({"interpretation": e.interpretation, "confirmed": e.confirmed, "user": e.user, "at": e.at})
            e.interpretation, e.confirmed, e.user, e.at, e.context = interpretation, confirmed, user, now, context
        else:
            self._e[k] = Entry(raw, interpretation, supplier, context, user, confirmed, now)
        return self._e[k]

    def confirm(self, supplier, raw, *, user):
        e = self._e[(supplier, raw.upper().strip())]
        e.history.append({"interpretation": e.interpretation, "confirmed": e.confirmed, "user": e.user, "at": e.at})
        e.confirmed, e.user, e.at = True, user, datetime.now(timezone.utc).isoformat()

    def pending(self): return [e for e in self._e.values() if not e.confirmed]

    def expand(self, supplier, text: str) -> str:
        """Aplica SOLO equivalencias confirmadas (palabras completas)."""
        for (s, raw), e in self._e.items():
            if s == supplier and e.confirmed:
                text = re.sub(rf"\b{re.escape(raw)}\b", e.interpretation, text, flags=re.I)
        return text
