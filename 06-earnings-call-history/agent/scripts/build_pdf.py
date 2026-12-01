"""Ensambla data/{T}/calls.json y genera el PDF del historial de conference calls.

Uso:
    python scripts/build_pdf.py UBER --check-work          # valida data/UBER/work/*.json (salida de los subagentes)
    python scripts/build_pdf.py UBER --assemble            # work/*.json + evolution.json + calls_index.json -> calls.json
    python scripts/build_pdf.py UBER --validate            # valida calls.json y estima paginas
    python scripts/build_pdf.py UBER                       # genera outputs/UBER/{T}_CALLS_{desde}-{hasta}_{fecha}.pdf
    python scripts/build_pdf.py UBER --chronological       # calls de la mas antigua a la mas reciente (por defecto: reciente primero)
    python scripts/build_pdf.py UBER --html-only | --no-preview | --out ruta.pdf

Esquema de calls.json y de los ficheros de work: .claude/skills/call-history/references/schema.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

import markdown as mdlib
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup, escape

from common import OUTPUTS, SKILL, log, read_json, ticker_dir, write_json

TEMPLATES = SKILL / "templates"
WORK_KEYS = ["id", "label", "depth", "headline", "key_points", "prepared_remarks", "qa", "analyst_box"]
BOX_KEYS = ["tone", "evasions", "said_vs_done", "watch"]
BUDGET = {  # palabras (min, max) por profundidad; prepared/qa/total se ajustan ademas al tamano del transcript (budget_for)
    "full": {"total": (4200, 6500), "prepared": (1600, 2800), "qa": (1800, 3200), "box": (300, 600)},
    "medium": {"total": (1000, 1700), "prepared": (450, 800), "qa": (350, 750), "box": (120, 300)},
}
RATIO = {"full": (0.45, 0.80), "medium": (0.12, 0.35)}   # resumen / transcript original
FLOOR = {"full": 1800, "medium": 700}


def budget_for(depth: str, src: dict | None) -> dict:
    """Presupuesto efectivo: el fijo, recortado por lo que da de si el transcript (no se puede resumir 650
    palabras de prepared remarks en 1.600). El total minimo nunca baja de FLOOR."""
    b = {k: list(v) for k, v in BUDGET.get(depth, BUDGET["medium"]).items()}
    if not src:
        return b
    lo_r, hi_r = RATIO.get(depth, RATIO["medium"])
    for key, src_key in (("prepared", "words_prepared"), ("qa", "words_qa"), ("total", "words")):
        n = src.get(src_key) or 0
        if n:
            b[key][0] = min(b[key][0], max(int(n * lo_r), FLOOR[depth] if key == "total" else 60))
            b[key][1] = min(b[key][1], max(int(n * hi_r), b[key][0] + 100))
    return b
WORDS_PER_PAGE = 520
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


# ---------------------------------------------------------------------------
# filtros
# ---------------------------------------------------------------------------

def words(x) -> int:
    if x is None:
        return 0
    if isinstance(x, str):
        return len(re.findall(r"\S+", x))
    if isinstance(x, dict):
        return sum(words(v) for v in x.values())
    if isinstance(x, list):
        return sum(words(v) for v in x)
    return 0


def md(text) -> Markup:
    if not text:
        return Markup("")
    if isinstance(text, list):
        text = "\n".join(f"- {t}" for t in text)
    nl = chr(10)
    src, fixed = str(text).split(nl), []
    list_re = re.compile(r"\s*([-*+]|\d+\.)\s+")
    for i, ln in enumerate(src):
        if list_re.match(ln) and i > 0 and src[i - 1].strip() and not list_re.match(src[i - 1]):
            fixed.append("")
        fixed.append(ln)
    html = mdlib.markdown(nl.join(fixed), extensions=["tables", "sane_lists", "smarty"])
    return Markup(html)


INLINE_BOLD = re.compile(r"\*\*(.+?)\*\*")
INLINE_IT = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)")


def inline(text) -> Markup:
    if text is None:
        return Markup("")
    t = str(escape(str(text)))
    t = INLINE_BOLD.sub(r"<b>\1</b>", t)
    t = INLINE_IT.sub(r"<i>\1</i>", t)
    return Markup(t)


def fecha(iso) -> str:
    if not iso:
        return "fecha n.d."
    try:
        d = datetime.strptime(str(iso)[:10], "%Y-%m-%d").date()
    except ValueError:
        return str(iso)
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def pct(x, decimals=1) -> str:
    if x is None or x == "" or not isinstance(x, (int, float, str)):
        return "n.d."
    s = f"{float(x):+.{decimals}f}".replace(".", ",")
    return s + " %"


def num(x, decimals=0) -> str:
    if x is None:
        return "n.d."
    s = f"{float(x):,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s


def status_class(s: str) -> str:
    s = (s or "").lower()
    if s.startswith("cumpl"):
        return "ok"
    if s.startswith("parc"):
        return "part"
    if s.startswith("incumpl") or s.startswith("retir"):
        return "bad"
    return "pend"


# ---------------------------------------------------------------------------
# validacion
# ---------------------------------------------------------------------------

def check_call(c: dict, strict_budget: bool = False, src: dict | None = None) -> list[str]:
    p = []
    src = src or {k: c.get(k) for k in ("words", "words_prepared", "words_qa") if c.get(k)}
    tag = c.get("id") or c.get("label") or "?"
    for k in WORK_KEYS:
        if k not in c or c[k] in (None, "", [], {}):
            p.append(f"FALTA {tag}: campo '{k}'")
    if not isinstance(c.get("key_points"), list) or not 3 <= len(c.get("key_points") or []) <= 7:
        p.append(f"AVISO {tag}: key_points deberia tener 3-7 puntos (tiene {len(c.get('key_points') or [])})")
    for sp in c.get("prepared_remarks") or []:
        if not sp.get("blocks"):
            p.append(f"VACIO {tag}: prepared_remarks de {sp.get('speaker')} sin bloques")
        for b in sp.get("blocks") or []:
            if not b.get("text"):
                p.append(f"VACIO {tag}: bloque '{b.get('topic')}' sin texto")
    for i, q in enumerate(c.get("qa") or []):
        for k in ("analyst", "question", "answer"):
            if not q.get(k):
                p.append(f"VACIO {tag}: qa[{i}] sin '{k}'")
    box = c.get("analyst_box") or {}
    for k in BOX_KEYS:
        if k not in box:
            p.append(f"FALTA {tag}: analyst_box.{k}")
    if box.get("watch") is not None and not isinstance(box.get("watch"), list):
        p.append(f"FALTA {tag}: analyst_box.watch debe ser lista")
    # presupuesto de palabras
    depth = c.get("depth", "medium")
    b = budget_for(depth, src)
    w_prep = words(c.get("prepared_remarks"))
    w_qa = words(c.get("qa")) + words(c.get("qa_other"))
    w_box = words(box)
    w_tot = w_prep + w_qa + w_box + words(c.get("key_points")) + words(c.get("headline"))
    c["_words"] = {"prepared": w_prep, "qa": w_qa, "box": w_box, "total": w_tot, "pages": round(w_tot / WORDS_PER_PAGE, 1)}
    for name, val in (("prepared", w_prep), ("qa", w_qa), ("box", w_box), ("total", w_tot)):
        lo, hi = b[name]
        if val < lo:
            p.append(f"{'CORTO' if strict_budget else 'AVISO'} {tag} ({depth}): {name} {val} palabras < minimo {lo}")
        elif val > hi:
            p.append(f"AVISO {tag} ({depth}): {name} {val} palabras > maximo {hi}")
    for q in c.get("qa") or []:
        if "?" not in (q.get("question") or "") and len(q.get("question", "")) < 15:
            p.append(f"AVISO {tag}: pregunta de {q.get('analyst')} muy corta")
    # texto en espanol: senal barata de que no se dejo todo en ingles
    sample = " ".join(b.get("text", "") for sp in c.get("prepared_remarks") or [] for b in sp.get("blocks") or [])[:3000].lower()
    if sample and sum(sample.count(w) for w in (" el ", " la ", " de ", " que ", " los ")) < 10:
        p.append(f"AVISO {tag}: los prepared remarks no parecen estar en espanol")
    return p


def validate(rep: dict) -> list[str]:
    p = []
    meta = rep.get("meta") or {}
    for k in ("company", "ticker", "report_date", "headline", "n_calls"):
        if not meta.get(k):
            p.append(f"FALTA meta.{k}")
    if not rep.get("calls"):
        p.append("FALTA calls")
    ev = rep.get("evolution") or {}
    if not ev.get("themes"):
        p.append("FALTA evolution.themes")
    w_ev = words(ev)
    if w_ev and not 1200 <= w_ev <= 3200:
        p.append(f"AVISO evolution: {w_ev} palabras (objetivo 1.500-2.500)")
    total = w_ev
    for c in rep.get("calls") or []:
        p += check_call(c)
        total += c["_words"]["total"]
    rep["_pages_est"] = round(total / WORDS_PER_PAGE + 3, 0)
    p.append(f"INFO ~{total:,} palabras -> ~{int(rep['_pages_est'])} paginas estimadas")
    return p


# ---------------------------------------------------------------------------
# ensamblado
# ---------------------------------------------------------------------------

def assemble(t: str) -> dict:
    d = ticker_dir(t)
    idx = read_json(d / "calls_index.json")
    if not idx:
        raise SystemExit("Falta calls_index.json: ejecuta python scripts/calls_index.py " + t)
    comp = read_json(d / "company.json", {})
    ev = read_json(d / "work" / "evolution.json", {})
    svd = ev.get("said_vs_done_by_call", {}) if ev else {}
    calls = []
    for ic in idx["calls"]:
        wf = d / "work" / f"{ic['id']}.json"
        w = read_json(wf)
        if not w:
            log(f"  AVISO: falta work/{ic['id']}.json; la call {ic['label']} no entra en el documento")
            continue
        c = {**ic, **w}
        c.setdefault("participants", ic.get("participants"))
        if not c.get("participants") or not c["participants"].get("management"):
            c["participants"] = ic.get("participants")
        c["date"] = w.get("date") or ic.get("date")
        box = c.setdefault("analyst_box", {})
        if svd.get(ic["id"]):
            box["said_vs_done"] = svd[ic["id"]]
        calls.append(c)
    meta = {
        "company": comp.get("name") or idx.get("company") or t,
        "ticker": t,
        "exchange": comp.get("exchange") or "",
        "report_date": date.today().isoformat(),
        "n_calls": len(calls),
        "period_from": calls[-1]["label"] if calls else None,
        "period_to": calls[0]["label"] if calls else None,
        "headline": ev.get("headline", ""),
        "cover_intro": ev.get("cover_intro", ""),
        "missing": idx.get("missing", []),
    }
    sources = [{"label": c["label"], "file": c.get("file"), "provider": None} for c in calls]
    man = read_json(d / "manifest.json", {}).get("transcripts", {})
    for s_ in sources:
        s_["provider"] = (man.get(Path(s_["file"] or "").stem) or {}).get("source", "n.d.")
    rep = {"meta": meta, "evolution": {k: v for k, v in ev.items() if k not in ("headline", "cover_intro", "said_vs_done_by_call")},
           "calls": calls, "sources": sources}
    write_json(d / "calls.json", rep)
    return rep


# ---------------------------------------------------------------------------
# render
# ---------------------------------------------------------------------------

def build_html(rep: dict, chronological: bool) -> str:
    env = Environment(loader=FileSystemLoader(str(TEMPLATES)), autoescape=select_autoescape(["html"]))
    env.filters.update({"md": md, "inline": inline, "fecha": fecha, "pct": pct, "num": num, "status": status_class, "words": words})
    calls = list(rep["calls"])
    calls.sort(key=lambda c: c.get("quarter_end") or c["id"], reverse=not chronological)
    exec_re = re.compile(r"\b(CEO|CFO|Chief Executive|Chief Financial)\b", re.I)
    for i, c in enumerate(calls, 1):
        c["_n"] = i
        mg = (c.get("participants") or {}).get("management") or []
        short = [m["name"] for m in mg if exec_re.search(m.get("role") or "")]
        c["_mgmt_short"] = short[:2] or [m["name"] for m in mg[:2]]
    toc = rep.get("_toc_pages", {})
    return env.get_template("report.html").render(r=rep, meta=rep["meta"], calls=calls, ev=rep.get("evolution", {}),
                                                  toc=toc, today=date.today().isoformat(), n=len(calls))


def html_to_pdf(html_path: Path, pdf_path: Path, meta: dict) -> None:
    from playwright.sync_api import sync_playwright

    header = (
        '<div style="font-family:Georgia,serif;font-size:7.5px;color:#6b6f76;width:100%;padding:0 20mm;'
        'display:flex;justify-content:space-between;border-bottom:0.5px solid #cfd3d9;padding-bottom:3px;">'
        f'<span>{meta.get("company", "")} ({meta.get("ticker", "")})</span>'
        f'<span>Historial de conference calls · {meta.get("period_from", "")} – {meta.get("period_to", "")}</span></div>'
    )
    footer = (
        '<div style="font-family:Georgia,serif;font-size:7px;color:#6b6f76;width:100%;padding:0 20mm;'
        'display:flex;justify-content:space-between;">'
        '<span>Resumen generado por un agente de IA a partir de los transcripts; verificar citas y cifras con la fuente.</span>'
        '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>'
    )
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page()
        page.goto(html_path.resolve().as_uri(), wait_until="load")
        page.emulate_media(media="print")
        page.pdf(path=str(pdf_path), format="A4", print_background=True, prefer_css_page_size=False,
                 display_header_footer=True, header_template=header, footer_template=footer,
                 margin={"top": "18mm", "bottom": "16mm", "left": "20mm", "right": "20mm"})
        b.close()


def toc_pages(pdf_path: Path, anchors: list[str]) -> dict:
    import pymupdf as fitz

    out = {}
    with fitz.open(pdf_path) as doc:
        for i, page in enumerate(doc, 1):
            txt = page.get_text("text")
            if "ÍNDICE DEL DOCUMENTO" in txt or i == 1:
                continue
            for a in anchors:
                if a not in out and a in txt:
                    out[a] = i
    return out


def previews(pdf_path: Path, out_dir: Path, dpi: int = 60) -> int:
    import pymupdf as fitz

    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.glob("page-*.png"):
        f.unlink()
    with fitz.open(pdf_path) as doc:
        for i, page in enumerate(doc, 1):
            page.get_pixmap(dpi=dpi).save(out_dir / f"page-{i:02d}.png")
        return len(doc)


def anchors_for(rep: dict) -> list[str]:
    return ["Evolución del discurso"] + [f"Conference call {c['label']}" for c in rep["calls"]] + ["Fuentes y nota metodológica"]


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--check-work", action="store_true")
    ap.add_argument("--assemble", action="store_true")
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--chronological", action="store_true")
    ap.add_argument("--html-only", action="store_true")
    ap.add_argument("--no-preview", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    t = a.ticker.upper()
    d = ticker_dir(t)

    if a.check_work:
        files = sorted((d / "work").glob("*.json")) if (d / "work").exists() else []
        files = [f for f in files if f.stem != "evolution"]
        if not files:
            log("No hay ficheros en work/")
            return 1
        bad = 0
        idx = {c["id"]: c for c in (read_json(d / "calls_index.json", {}) or {}).get("calls", [])}
        for f in files:
            try:
                c = json.loads(f.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                log(f"  {f.name}: JSON invalido ({e})")
                bad += 1
                continue
            probs = check_call(c, strict_budget=True, src=idx.get(f.stem))
            w = c.get("_words", {})
            b = budget_for(c.get("depth", "medium"), idx.get(f.stem))
            log(f"  {f.name:<14}{c.get('depth', '?'):<7}{w.get('total', 0):>6} palabras ~{w.get('pages', 0):>4} pag  "
                f"prep {w.get('prepared', 0)} / qa {w.get('qa', 0)} / box {w.get('box', 0)}  qa={len(c.get('qa') or [])}"
                f"   objetivo total {b['total'][0]}-{b['total'][1]}")
            for p in probs:
                log("      " + p)
            if any(p.startswith(("FALTA", "VACIO", "CORTO")) for p in probs):
                bad += 1
        ev = d / "work" / "evolution.json"
        if ev.exists():
            e = read_json(ev, {})
            log(f"  evolution.json: {words({k: v for k, v in e.items() if k != 'said_vs_done_by_call'})} palabras, "
                f"{len(e.get('themes') or [])} temas, {len(e.get('promises') or [])} promesas, "
                f"said_vs_done para {len(e.get('said_vs_done_by_call') or {})} calls")
        else:
            log("  evolution.json: FALTA")
        log(f"{len(files) - bad}/{len(files)} ficheros de call correctos")
        return 1 if bad else 0

    if a.assemble:
        rep = assemble(t)
        log(f"calls.json ensamblado: {len(rep['calls'])} calls")
    else:
        rep = read_json(d / "calls.json")
        if rep is None:
            log("Falta calls.json: ejecuta con --assemble")
            return 2

    probs = validate(rep)
    for p in probs:
        log("  " + p)
    hard = [p for p in probs if p.startswith(("FALTA", "VACIO"))]
    if a.validate:
        return 1 if hard else 0
    if hard:
        log("Errores de esquema; corrige y repite.")
        return 1

    meta = rep["meta"]
    out_dir = OUTPUTS / t
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = re.sub(r"[^A-Za-z0-9]+", "", f"{meta.get('period_from', '')}") + "-" + re.sub(r"[^A-Za-z0-9]+", "", f"{meta.get('period_to', '')}")
    pdf_path = Path(a.out) if a.out else out_dir / f"{t}_CALLS_{rng}_{meta['report_date']}.pdf"
    html_path = pdf_path.with_suffix(".html")

    html_path.write_text(build_html(rep, a.chronological), encoding="utf-8")
    if a.html_only:
        print(html_path)
        return 0
    log("  render PDF (pasada 1)...")
    html_to_pdf(html_path, pdf_path, meta)
    pages = toc_pages(pdf_path, anchors_for(rep))
    if pages:
        rep["_toc_pages"] = pages
        html_path.write_text(build_html(rep, a.chronological), encoding="utf-8")
        log("  render PDF (pasada 2, indice paginado)...")
        html_to_pdf(html_path, pdf_path, meta)
    if not a.no_preview:
        n = previews(pdf_path, out_dir / "preview")
        log(f"  {n} paginas; previews en {out_dir / 'preview'}")
    print(pdf_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
