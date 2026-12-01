"""Estructura común de todo lo que recogen las fuentes."""
from dataclasses import asdict, dataclass, field
from datetime import datetime

# Tipos de noticia
REGULADOR = "regulador"    # nivel 1: hecho relevante o documento oficial
COMPANIA = "compania"      # nivel 2: nota de prensa de la empresa
PRENSA = "prensa"          # nivel 3: medio de comunicación
AGREGADOR = "agregador"    # nivel 4: agregador o análisis
DIRECTIVOS = "directivos"  # operación de un directivo (Form 4, AFM, Appendix 3Y, PDMR)


@dataclass
class Noticia:
    ticker: str
    titular: str
    url: str
    fecha: datetime          # con zona horaria
    fuente: str              # id de la fuente en fuentes.yaml (sec_edgar, wsj_markets…)
    nivel: int
    tipo: str
    medio: str = ""          # medio original, p. ej. "Reuters" cuando llega vía Google News
    extracto: str = ""       # texto tal cual lo da la fuente; nunca generado
    muro_pago: bool | str = False
    solo_fecha: bool = False  # la fuente no da hora, solo día
    # Identificador estable para fuentes sin fecha de publicación fiable (AFM, webs leídas en HTML):
    # se filtran por "no visto antes" en lugar de por fecha, para no repetirlas día tras día.
    clave: str = ""
    etiquetas: list[str] = field(default_factory=list)
    # Detalle estructurado cuando la fuente lo da. En operaciones de directivos: sentido (compra,
    # venta, otra), persona, cargo, acciones, importe, moneda y si va bajo plan 10b5-1.
    datos: dict = field(default_factory=dict)

    def a_dict(self) -> dict:
        d = asdict(self)
        d["fecha"] = self.fecha.isoformat()
        return d
