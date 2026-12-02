"""Carga portfolio.yaml y fuentes.yaml en objetos fáciles de recorrer."""
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "config"

# Sufijos societarios que se quitan del nombre para buscarlo en prensa ("Uber Technologies" se queda igual,
# "Coursera, Inc." pasa a "Coursera").
_SUFIJOS = re.compile(r",?\s+(Inc\.?|Corp\.?|Corporation|Holdings?|Group|plc|N\.V\.|Ltd\.?|Limited|AG|Co\.?)$", re.I)

# Moneda por bolsa, para mostrar los precios.
MONEDA = {"NYSE": "USD", "NASDAQ": "USD", "NYSE American": "USD", "Euronext Amsterdam": "EUR",
          "ASX": "AUD", "TSX": "CAD", "TSXV": "CAD", "LSE": "GBp"}

# Bolsas de EE.UU.: solo para estas hay feeds por ticker de Seeking Alpha y Nasdaq.
BOLSAS_EEUU = {"NYSE", "NASDAQ", "NYSE American"}


@dataclass
class Empresa:
    ticker: str
    nombre: str
    bolsa: str
    yahoo: str
    sector: str
    es_posicion: bool
    posicion: str        # ticker de la posición de la cartera a la que pertenece
    terminos: list[str]  # nombres con los que se busca en prensa
    google: str          # consulta para Google News
    en_titular: re.Pattern  # algún nombre debe aparecer en el titular de un agregador para aceptarlo
    prensa_es: bool      # buscar también en Google News en español (Chile)
    fuentes: dict        # su entrada en fuentes.yaml → empresas

    @property
    def moneda(self) -> str:
        return MONEDA.get(self.bolsa, "")

    @property
    def cotiza_en_eeuu(self) -> bool:
        return self.bolsa in BOLSAS_EEUU


def _empresa(d: dict, posicion: str, es_posicion: bool, fuentes: dict) -> Empresa:
    if "buscar" in d:
        terminos = list(d["buscar"])
    else:
        terminos = list(dict.fromkeys([_SUFIJOS.sub("", d["name"]).strip(), *d.get("aliases", [])]))
    google = d.get("google") or f'"{terminos[0]}"'
    # Sin distinguir mayúsculas: los agregadores ya filtran por la consulta; esto quita lo que solo
    # menciona la empresa en el cuerpo (casinos que aceptan PayPal, noticias genéricas del cobre…).
    nombres = {*terminos, *d.get("aliases", []), *re.findall(r'"([^"]+)"', google)}
    if len(d["ticker"]) >= 3:  # B, T, EE, CS o AU coincidirían con casi cualquier titular
        nombres.add(d["ticker"])
    en_titular = re.compile(r"(?<![\w-])(" + "|".join(sorted(map(re.escape, nombres), key=len, reverse=True)) + r")(?![\w-])", re.I)
    return Empresa(ticker=d["ticker"], nombre=d["name"], bolsa=d["exchange"], yahoo=d["yahoo"], sector=d.get("sector", ""),
                   es_posicion=es_posicion, posicion=posicion, terminos=terminos,
                   google=google, en_titular=en_titular, prensa_es=bool(d.get("prensa_es")),
                   fuentes=fuentes["empresas"].get(d["ticker"], {}))


def cargar() -> tuple[list[Empresa], dict]:
    """Devuelve (empresas, fuentes): primero cada posición y a continuación sus competidores."""
    portfolio = yaml.safe_load((CONFIG / "portfolio.yaml").read_text(encoding="utf-8"))
    fuentes = yaml.safe_load((CONFIG / "fuentes.yaml").read_text(encoding="utf-8"))
    empresas = []
    for p in portfolio["positions"]:
        empresas.append(_empresa(p, p["ticker"], True, fuentes))
        empresas.extend(_empresa(c, p["ticker"], False, fuentes) for c in p["competitors"])
    return empresas, fuentes
