"""Asigna prensa general a empresas, marca ruido, rutina y muros de pago, y quita duplicados."""
import re

from .config import Empresa
from .modelo import Noticia

# Etiquetas que excluyen una noticia de las "útiles" (se conservan en el JSON, marcadas).
DESCARTE = {"bufete", "rutina", "automatica"}

# Comunicados administrativos que se publican a diario y no aportan nada.
_RUTINA = re.compile(
    r"transaction in own shares|total voting rights|block ?listing|form 8\.[35]|"
    r"notification regarding unquoted|application for quotation|cleansing (notice|statement)|"
    r"notification of buy-?back|update.{0,5}buy-?back", re.I)

# Titulares generados automáticamente: movimientos de fondos en 13F, páginas de opciones o de
# cotización, "precio sube X% - ¿qué hacer?", conversores de criptomonedas…
_AUTOMATICA = re.compile(
    r"\b[A-Z]{1,5}\d{6}[CP]\d{8}\b|interactive stock chart|stock price, news, quote|quote & history|"
    r"\b(acquires|buys|purchases|sells|trims|lowers|raises|boosts|increases|decreases|cuts|reduces|grows|"
    r"takes|adds|initiates)( new)? (stake|position|holdings?|shares) (in|of)\b|"
    r"\bshares? (sold|bought|purchased|acquired) by\b|\b(stake|position|holdings?) (in .{1,60} )?"
    r"(raised|lowered|trimmed|boosted|increased|decreased|cut|reduced) by\b|short interest|"
    r"shares gap (up|down)|hits new (52-week|12-month)|sets new (52-week|12-month)|"
    r"(given|receives|earns|has) (an? )?(average|consensus) (recommendation|rating)|"
    r"- (here's why|here's what happened|what's next|time to buy|should you buy)\??$|^convert \d", re.I)


class Asignador:
    """Detecta qué empresas menciona un texto, por sus términos de búsqueda (sensible a mayúsculas)."""

    def __init__(self, empresas: list[Empresa]):
        self._patrones = {
            e.ticker: re.compile(r"(?<![\w&-])(" + "|".join(re.escape(t) for t in e.terminos) + r")(?![\w-])")
            for e in empresas}

    def empresas_en(self, texto: str, candidatas: list[str]) -> list[str]:
        return [t for t in candidatas if self._patrones[t].search(texto)]


def muro_pago(medio: str, medios_pago: dict) -> bool | str:
    if medio in medios_pago.get("total", []):
        return True
    if medio in medios_pago.get("parcial", []):
        return "parcial"
    return False


def marcar(noticias: list[Noticia], ruido: dict) -> None:
    """Añade las etiquetas 'bufete' (anuncio de demanda colectiva), 'rutina' y 'automatica'
    (titular generado automáticamente o medio de baja calidad)."""
    bufetes = ruido["bufetes_demandas"]
    titulares = re.compile("|".join(map(re.escape, bufetes["patrones_titular"])), re.I)
    emisores = re.compile("|".join(map(re.escape, bufetes["patrones_emisor"])), re.I)
    baja_calidad = set(ruido["medios_baja_calidad"])
    for n in noticias:
        if titulares.search(n.titular) or emisores.search(f"{n.titular} {n.extracto}"):
            n.etiquetas.append("bufete")
        elif _RUTINA.search(n.titular):
            n.etiquetas.append("rutina")
        elif n.nivel >= 3 and (n.medio in baja_calidad or _AUTOMATICA.search(n.titular)):
            n.etiquetas.append("automatica")


def _normalizar(titular: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", titular.lower()).split())[:90]


def deduplicar(noticias: list[Noticia]) -> list[Noticia]:
    """Por empresa, se queda con la versión de mejor nivel de cada noticia (mismo titular o mismo
    enlace) y anota en ella en qué otras fuentes apareció: es una señal de relevancia."""
    conservadas: list[Noticia] = []
    indice: dict[tuple, Noticia] = {}
    for n in sorted(noticias, key=lambda n: (n.nivel, n.fecha)):
        claves = [(n.ticker, "t", _normalizar(n.titular)), (n.ticker, "u", n.url)]
        original = next((indice[k] for k in claves if k in indice), None)
        if original is not None:
            otra = n.medio or n.fuente
            if otra and f"tambien:{otra}" not in original.etiquetas:
                original.etiquetas.append(f"tambien:{otra}")
            continue
        conservadas.append(n)
        for k in claves:
            indice[k] = n
    return conservadas
