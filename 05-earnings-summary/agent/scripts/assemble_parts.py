"""Une ficheros parciales de un subagente en uno solo.

Uso: python scripts/assemble_parts.py data/UBER/work/calls_history.json data/UBER/work/calls_history_part1.json data/UBER/work/calls_history_part2.json ...
Las claves escalares se toman del primer fichero que las tenga; las listas con la misma clave se concatenan.
"""
import json, sys
from pathlib import Path

out, parts = Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]]
merged = {}
for p in parts:
    d = json.load(open(p, encoding="utf-8"))
    for k, v in d.items():
        if isinstance(v, list) and isinstance(merged.get(k), list):
            merged[k] += v
        elif k not in merged:
            merged[k] = v
json.dump(merged, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(out, {k: (len(v) if isinstance(v, list) else type(v).__name__) for k, v in merged.items()})
