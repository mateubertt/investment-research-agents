"""Importa a este proyecto lo que Resumen BOT LXIA ya descargo de una compania.

Uso:
    python scripts/import_from_bot.py UBER
    python scripts/import_from_bot.py UBER --bot-root "C:/ruta/Resumen BOT LXIA"

Copia (sin sobreescribir lo que ya exista aqui):
    data/{T}/transcripts/*.md       transcripts de las calls
    data/{T}/company.json           ficha de la compania (CIK, bolsa, cierre fiscal)
    data/{T}/call_dates.json        fechas de las calls (si el bot las tenia)
    data/{T}/price_reactions.json   reaccion de la accion a cada call (si existe)
    data/{T}/prices.csv             precios diarios (si existe)
y actualiza data/{T}/manifest.json.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from datetime import date
from pathlib import Path

from common import ROOT, log, read_json, ticker_dir, write_json

DEFAULT_BOT = ROOT.parent / "Resumen BOT LXIA"
SINGLE_FILES = ["company.json", "call_dates.json", "price_reactions.json", "prices.csv"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--bot-root", default=str(DEFAULT_BOT))
    ap.add_argument("--overwrite", action="store_true", help="sobreescribe transcripts ya presentes aqui")
    a = ap.parse_args()

    t = a.ticker.upper()
    src = Path(a.bot_root) / "data" / t
    if not src.exists():
        log(f"Resumen BOT no tiene datos de {t} ({src})")
        return 1
    dst = ticker_dir(t)
    copied, skipped = [], []

    for name in SINGLE_FILES:
        s, d = src / name, dst / name
        if s.exists() and (a.overwrite or not d.exists()):
            shutil.copy2(s, d)
            copied.append(name)

    s_tr = src / "transcripts"
    d_tr = dst / "transcripts"
    d_tr.mkdir(exist_ok=True)
    manifest = read_json(dst / "manifest.json", {})
    status = manifest.get("transcripts", {})
    if s_tr.exists():
        for f in sorted(s_tr.glob("*.md")):
            d = d_tr / f.name
            if d.exists() and not a.overwrite:
                skipped.append(f.name)
                continue
            shutil.copy2(f, d)
            copied.append(f"transcripts/{f.name}")
            label = f.stem
            status[label] = {**status.get(label, {}), "found": True, "file": f.name,
                             "source": "import:resumen-bot", "imported": date.today().isoformat()}
    manifest["transcripts"] = dict(sorted(status.items(), reverse=True))
    manifest["transcripts_found"] = sum(1 for v in status.values() if v.get("found"))
    write_json(dst / "manifest.json", manifest)

    for c in copied:
        log(f"  copiado  {c}")
    for s_ in skipped:
        log(f"  ya aqui  transcripts/{s_}")
    print(f"{len(copied)} ficheros importados de Resumen BOT para {t}; {len(skipped)} ya existian")
    return 0


if __name__ == "__main__":
    sys.exit(main())
