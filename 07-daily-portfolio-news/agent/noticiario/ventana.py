"""Calendario del informe: días hábiles y periodo que cubre cada ejecución.

Se publica de lunes a viernes a las 8:00 (Chile), salvo festivos de Chile o de la bolsa de EE.UU.
Cada informe cubre desde el final del anterior, así que el lunes recoge el fin de semana y el día
después de un festivo recoge también el festivo.
"""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import holidays

TZ = ZoneInfo("America/Santiago")
HORA_INFORME = time(8, 0)
MAX_DIAS = 10  # si algo falló durante mucho tiempo, no recoger más de 10 días de golpe


def festivo(d: date) -> str | None:
    """Nombre del festivo (Chile o NYSE) o None."""
    return (holidays.Chile(years=d.year).get(d)
            or holidays.financial_holidays("NYSE", years=d.year).get(d))


def es_dia_habil(d: date) -> bool:
    return d.weekday() < 5 and festivo(d) is None


def calcular(ahora: datetime, anterior: datetime | None) -> tuple[datetime, datetime]:
    """Periodo [desde, hasta). Sin informe anterior: desde las 8:00 del día hábil previo."""
    hasta = ahora.astimezone(TZ)
    if anterior is None:
        d = hasta.date() - timedelta(days=1)
        while not es_dia_habil(d):
            d -= timedelta(days=1)
        anterior = datetime.combine(d, HORA_INFORME, TZ)
    desde = max(anterior.astimezone(TZ), hasta - timedelta(days=MAX_DIAS))
    return desde, hasta
