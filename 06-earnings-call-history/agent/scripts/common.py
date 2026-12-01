"""Utilidades compartidas por los scripts del agente de historial de conference calls.

Rutas, carga de .env, sesion HTTP con User-Agent para SEC, y helpers de
periodos fiscales (trimestres) que usan varios scripts.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import requests

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUTPUTS = ROOT / "outputs"
SKILL = ROOT / ".claude" / "skills" / "call-history"

if load_dotenv:
    load_dotenv(ROOT / ".env")

SEC_UA = os.environ.get("SEC_USER_AGENT", "LXIA Research mateubert1@gmail.com")


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def ticker_dir(ticker: str) -> Path:
    d = DATA / ticker.upper()
    d.mkdir(parents=True, exist_ok=True)
    return d


def read_json(path: Path, default=None):
    if not path.exists():
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=str)


def session(sec: bool = False) -> requests.Session:
    s = requests.Session()
    if sec:
        s.headers.update({"User-Agent": SEC_UA, "Accept-Encoding": "gzip, deflate"})
    else:
        s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) LXIA-research-bot/1.0"})
    return s


def get(s: requests.Session, url: str, retries: int = 3, sleep: float = 0.4, **kw) -> requests.Response:
    """GET con reintentos y pausa (SEC limita a ~10 req/s)."""
    last = None
    for i in range(retries):
        try:
            r = s.get(url, timeout=60, **kw)
            if r.status_code == 429:
                time.sleep(2 + i * 2)
                continue
            r.raise_for_status()
            time.sleep(sleep)
            return r
        except requests.RequestException as e:  # noqa: PERF203
            last = e
            time.sleep(1 + i)
    raise RuntimeError(f"GET failed after {retries} tries: {url}: {last}")


# ---------------------------------------------------------------------------
# Periodos fiscales
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FiscalQuarter:
    fy: int        # ejercicio fiscal (por convencion, el ano en que TERMINA el ejercicio)
    q: int         # 1..4
    end: date      # fecha aproximada de fin de trimestre (ultimo dia del mes)

    @property
    def label(self) -> str:
        return f"{self.fy}Q{self.q}"          # formato Alpha Vantage: 2025Q3

    @property
    def human(self) -> str:
        return f"Q{self.q} FY{self.fy}"

    def prev(self) -> "FiscalQuarter":
        if self.q == 1:
            return FiscalQuarter(self.fy - 1, 4, _month_end(_shift_months(self.end, -3)))
        return FiscalQuarter(self.fy, self.q - 1, _month_end(_shift_months(self.end, -3)))


def _shift_months(d: date, n: int) -> date:
    y, m = divmod(d.month - 1 + n, 12)
    return date(d.year + y, m + 1, 1)


def _month_end(d: date) -> date:
    nxt = _shift_months(d, 1)
    return nxt - timedelta(days=1)


def parse_fye(fye: str | None) -> int:
    """SEC devuelve fiscalYearEnd como 'MMDD' (ej. '0926'). Devuelve el mes (1..12)."""
    if not fye or not re.fullmatch(r"\d{4}", str(fye)):
        return 12
    return int(str(fye)[:2])


def fiscal_quarter_of(d: date, fye_month: int = 12) -> FiscalQuarter:
    """Trimestre fiscal al que pertenece la fecha d, con ejercicio terminando en fye_month."""
    start_month = fye_month % 12 + 1
    offset = (d.month - start_month) % 12
    q = offset // 3 + 1
    fy = d.year if d.month <= fye_month else d.year + 1
    # fin del trimestre: start_month + q*3 - 1
    qe_month_index = (start_month - 1 + q * 3 - 1) % 12
    qe_year = d.year + ((d.month - 1 + (qe_month_index - (d.month - 1))) // 12 if False else 0)
    # calcular el ano del fin de trimestre de forma robusta
    months_to_end = (qe_month_index - (d.month - 1)) % 12
    qe = _month_end(_shift_months(date(d.year, d.month, 1), months_to_end))
    return FiscalQuarter(fy, q, qe)


def last_completed_quarters(n: int, fye_month: int = 12, today: date | None = None) -> list[FiscalQuarter]:
    """Los n trimestres fiscales ya terminados, del mas reciente al mas antiguo."""
    today = today or date.today()
    cur = fiscal_quarter_of(today, fye_month)
    # el trimestre actual no ha terminado -> empezamos en el anterior
    q = cur.prev()
    out = []
    for _ in range(n):
        out.append(q)
        q = q.prev()
    return out


def parse_period(text: str, fye_month: int = 12) -> FiscalQuarter | None:
    """Acepta '2025Q3', 'Q3 2025', 'Q3 FY2025', 'Q3FY25', '3Q25', 'FY2025' (-> Q4)."""
    t = text.upper().replace(" ", "")
    m = re.fullmatch(r"(\d{4})Q([1-4])", t) or re.fullmatch(r"Q([1-4])(?:FY)?(\d{2,4})", t) or re.fullmatch(r"([1-4])Q(?:FY)?(\d{2,4})", t)
    fy_only = re.fullmatch(r"FY(\d{2,4})", t)
    if m:
        a, b = m.groups()
        if len(a) == 4:
            fy, q = int(a), int(b)
        else:
            q, fy = int(a), int(b)
    elif fy_only:
        fy, q = int(fy_only.group(1)), 4
    else:
        return None
    if fy < 100:
        fy += 2000
    # fecha fin aproximada
    start_month = fye_month % 12 + 1
    qe_month_index = (start_month - 1 + q * 3 - 1) % 12
    year = fy if (qe_month_index + 1) <= fye_month else fy - 1
    end = _month_end(date(year, qe_month_index + 1, 1))
    return FiscalQuarter(fy, q, end)


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
