"""Estado persistente entre ejecuciones, guardado en estado/ y versionado en el repositorio.

- ultimo_informe.json: hasta qué momento cubrió el último informe publicado.
- vistos.json: claves de noticias sin fecha fiable que ya salieron (AFM, webs leídas en HTML).

Solo se actualiza al cerrar un informe que se generó bien: si algo falla a mitad, el siguiente
informe vuelve a cubrir el mismo periodo y no se pierde nada.
"""
import json
from datetime import date, datetime, timedelta

from .config import RAIZ

CARPETA = RAIZ / "estado"
ULTIMO = CARPETA / "ultimo_informe.json"
VISTOS = CARPETA / "vistos.json"
DIAS_VISTOS = 60


def ultimo_hasta() -> datetime | None:
    if not ULTIMO.exists():
        return None
    return datetime.fromisoformat(json.loads(ULTIMO.read_text(encoding="utf-8"))["hasta"])


def cargar_vistos() -> dict[str, str] | None:
    """None si todavía no hay registro (primera ejecución)."""
    return json.loads(VISTOS.read_text(encoding="utf-8")) if VISTOS.exists() else None


def cerrar(fecha: str) -> datetime:
    """Marca como publicado el informe de `fecha`: avanza el periodo y añade sus claves a vistos."""
    datos = json.loads((RAIZ / "datos" / fecha / "bruto.json").read_text(encoding="utf-8"))
    hasta = datetime.fromisoformat(datos["periodo"]["hasta"])
    hoy = date.fromisoformat(fecha)

    vistos = dict(cargar_vistos() or {})
    for clave in datos.get("claves_vistas", []):
        vistos.setdefault(clave, hoy.isoformat())
    limite = (hoy - timedelta(days=DIAS_VISTOS)).isoformat()
    vistos = {k: v for k, v in vistos.items() if v >= limite}

    CARPETA.mkdir(exist_ok=True)
    if "claves_vistas" in datos:  # sin ellas (datos antiguos), mejor no crear un registro vacío
        VISTOS.write_text(json.dumps(vistos, indent=0, sort_keys=True), encoding="utf-8")
    ULTIMO.write_text(json.dumps({"fecha": fecha, "hasta": hasta.isoformat()}, indent=1), encoding="utf-8")
    return hasta
