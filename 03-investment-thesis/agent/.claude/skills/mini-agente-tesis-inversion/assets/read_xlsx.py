"""
read_xlsx.py — vuelca un .xlsx a texto plano sin dependencias.

Uso:
    python read_xlsx.py libro.xlsx            # imprime todas las hojas
    python read_xlsx.py libro.xlsx "Hoja1"    # solo una hoja

Sirve para que el agente pueda leer modelos/entregas del gestor en Excel.
No evalúa fórmulas: devuelve el último valor calculado guardado por Excel.
Formato de salida: TSV por hoja, con la referencia de celda en la 1a columna
solo cuando ayuda (celdas dispersas). Filas densas se imprimen como tabla.
"""
from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}


def _col_to_idx(ref: str) -> int:
    letters = "".join(c for c in ref if c.isalpha())
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch.upper()) - 64)
    return n - 1


def _shared_strings(z: zipfile.ZipFile) -> list[str]:
    try:
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
    except KeyError:
        return []
    out = []
    for si in root.findall("m:si", NS):
        out.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    return out


def _sheet_map(z: zipfile.ZipFile) -> list[tuple[str, str]]:
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    rid_to_target = {
        rel.get("Id"): rel.get("Target")
        for rel in rels
    }
    out = []
    for sh in wb.find("m:sheets", NS):
        name = sh.get("name")
        rid = sh.get("{%s}id" % NS["r"])
        target = rid_to_target.get(rid, "")
        if not target.startswith("xl/"):
            target = "xl/" + target.lstrip("/")
        out.append((name, target))
    return out


def dump_sheet(z: zipfile.ZipFile, path: str, sst: list[str]) -> list[list[str]]:
    root = ET.fromstring(z.read(path))
    data = root.find("m:sheetData", NS)
    rows: list[list[str]] = []
    for row in data.findall("m:row", NS):
        cells: dict[int, str] = {}
        for c in row.findall("m:c", NS):
            ref = c.get("r", "")
            ci = _col_to_idx(ref) if ref else len(cells)
            t = c.get("t")
            v = c.find("m:v", NS)
            is_ = c.find("m:is", NS)
            if t == "s" and v is not None:
                val = sst[int(v.text)] if v.text and int(v.text) < len(sst) else ""
            elif t == "inlineStr" and is_ is not None:
                val = "".join(x.text or "" for x in is_.iter("{%s}t" % NS["m"]))
            elif v is not None:
                val = v.text or ""
            else:
                val = ""
            cells[ci] = val.replace("\t", " ").replace("\n", " ")
        width = (max(cells) + 1) if cells else 0
        rows.append([cells.get(i, "") for i in range(width)])
    return rows


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    src = Path(sys.argv[1])
    only = sys.argv[2] if len(sys.argv) > 2 else None
    with zipfile.ZipFile(src) as z:
        sst = _shared_strings(z)
        for name, path in _sheet_map(z):
            if only and name != only:
                continue
            print(f"\n===== SHEET: {name} =====")
            rows = dump_sheet(z, path, sst)
            # recorta filas/columnas totalmente vacías al final
            while rows and not any(rows[-1]):
                rows.pop()
            for i, r in enumerate(rows, 1):
                if any(r):
                    print(f"{i}\t" + "\t".join(r))


if __name__ == "__main__":
    main()
