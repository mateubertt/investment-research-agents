"""Indexa los transcripts disponibles de una compania y prepara el plan de calls del documento.

Uso:
    python scripts/calls_index.py UBER                    # ultimas 12 calls (3 anos), la mas reciente en profundidad "full"
    python scripts/calls_index.py UBER --calls 13 --full 1
    python scripts/calls_index.py UBER --since 2023Q3     # desde ese trimestre fiscal hasta el mas reciente

Para cada transcript en data/{T}/transcripts/*.md calcula: palabras totales, palabras de prepared remarks
y de Q&A, participantes (management y analistas), fecha de la call (si aparece en el texto o esta en
call_dates.json) y la reaccion de la accion (price_reactions.json, si existe).

Salida: data/{T}/calls_index.json  (lo consumen los subagentes y build_pdf.py --assemble)
        tabla resumen por stderr
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import date, datetime, timedelta

from common import FiscalQuarter, last_completed_quarters, log, parse_period, read_json, ticker_dir, write_json

SPEAKER_RE = re.compile(r"^\*\*(.+?)\*\*(?:\s*\((.*?)\))?(?:\s*\[sent[^\]]*\])?\s*$")
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
DATE_RE = re.compile(r"\b(January|February|March|April|May|June|July|August|September|October|November|December)"
                     r"\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d{2})\b")
MGMT_RE = re.compile(r"chief|officer|\bceo\b|\bcfo\b|\bcoo\b|\bcto\b|president|chairman|founder|head of|investor relations|"
                     r"treasurer|\bvp\b|vice|general counsel|director", re.I)
QA_START_RE = re.compile(r"question[- ]and[- ]answer|first question|our first question|we will now begin the q|"
                         r"open (?:the|up the) (?:call|line|lines)|\bq&a\b", re.I)


def parse_segments(text: str) -> list[dict]:
    """Transcript markdown -> [{speaker, role, text}]. Tolera transcripts sin cabeceras ** (inbox/TIKR)."""
    segs, cur = [], None
    for ln in text.splitlines():
        m = SPEAKER_RE.match(ln.strip())
        if m:
            if cur:
                segs.append(cur)
            cur = {"speaker": m.group(1).strip(), "role": (m.group(2) or "").strip(), "text": ""}
        elif cur is not None:
            cur["text"] += ln + "\n"
    if cur:
        segs.append(cur)
    if not segs:
        # formato TIKR/plano: "Nombre - Cargo" o "Nombre (Cargo)" en linea propia seguido de parrafo
        plain = re.compile(r"^([A-Z][A-Za-z.'\- ]{2,40})\s*[-–(]\s*([A-Za-z&,.' \-]{2,60})\)?\s*$")
        for ln in text.splitlines():
            m = plain.match(ln.strip())
            if m:
                if cur:
                    segs.append(cur)
                cur = {"speaker": m.group(1).strip(), "role": m.group(2).strip(), "text": ""}
            elif cur is not None:
                cur["text"] += ln + "\n"
        if cur:
            segs.append(cur)
    return segs


def words(s: str) -> int:
    return len(re.findall(r"\S+", s or ""))


def qa_boundary(segs: list[dict]) -> int:
    """Indice del primer segmento del Q&A (el Operator que abre las preguntas). len(segs) si no hay Q&A."""
    seen_mgmt = False
    for i, s in enumerate(segs):
        is_op = s["speaker"].lower().startswith("operator")
        if not is_op:
            seen_mgmt = True
        if is_op and seen_mgmt and QA_START_RE.search(s["text"]):
            return i
    # sin operador (algunos transcripts lo omiten): primer interlocutor que no es management ni operador
    for i, s in enumerate(segs):
        if i > 0 and not s["speaker"].lower().startswith("operator") and s["role"] and not MGMT_RE.search(s["role"]):
            return i
    for i, s in enumerate(segs):
        if QA_START_RE.search(s["text"]) and i > 0:
            return i
    return len(segs)


def participants(segs: list[dict], qa_i: int) -> dict:
    mgmt, analysts, seen = [], [], set()
    for i, s in enumerate(segs):
        name = s["speaker"]
        if name.lower().startswith("operator") or name in seen:
            continue
        seen.add(name)
        if i < qa_i or MGMT_RE.search(s["role"] or ""):
            mgmt.append({"name": name, "role": s["role"] or "Management"})
        else:
            analysts.append({"name": name, "firm": s["role"] or "n.d."})
    return {"management": mgmt, "analysts": analysts}


def human_label(q: FiscalQuarter, fye_month: int) -> str:
    return f"{q.q}T {q.fy}" if fye_month == 12 else f"{q.q}T FY{q.fy}"


def guess_date(text: str, q: FiscalQuarter, call_dates: list[str]) -> tuple[str | None, str]:
    m = DATE_RE.search(text[:5000])
    if m:
        d = date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))
        if q.end + timedelta(days=5) <= d <= q.end + timedelta(days=120):
            return d.isoformat(), "transcript"
    lo, hi = q.end + timedelta(days=10), q.end + timedelta(days=95)
    for s in call_dates or []:
        try:
            d = datetime.strptime(s, "%Y-%m-%d").date()
        except ValueError:
            continue
        if lo <= d <= hi:
            return d.isoformat(), "call_dates.json"
    return None, "n.d."


def reaction_for(dt: str | None, reactions: dict | None) -> dict:
    if not dt or not reactions:
        return {}
    for r in reactions.get("reactions", []):
        if r.get("event") == dt:
            return {"reaction_1d_pct": r.get("reaction_1d_pct"), "reaction_5d_pct": r.get("reaction_5d_pct"),
                    "timing": r.get("timing")}
    return {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--calls", type=int, help="numero de calls a incluir (por defecto years*4)")
    ap.add_argument("--years", type=int, default=3)
    ap.add_argument("--since", help="trimestre fiscal inicial, ej. 2023Q3")
    ap.add_argument("--full", type=int, default=1, help="cuantas calls (las mas recientes) van en profundidad 'full'")
    a = ap.parse_args()

    t = a.ticker.upper()
    d = ticker_dir(t)
    comp = read_json(d / "company.json", {})
    fye = comp.get("fiscal_year_end_month") or 12
    call_dates = read_json(d / "call_dates.json", [])
    reactions = read_json(d / "price_reactions.json")
    tr_dir = d / "transcripts"
    files = {f.stem: f for f in tr_dir.glob("*.md")} if tr_dir.exists() else {}
    if not files:
        log(f"No hay transcripts en {tr_dir}. Ejecuta fetch_transcripts.py / import_from_bot.py / ingest_inbox.py")
        return 1

    avail = [(parse_period(k, fye), k) for k in files]
    avail = sorted(((q, k) for q, k in avail if q), key=lambda x: (x[0].fy, x[0].q))
    latest = avail[-1][0]
    n = a.calls or a.years * 4
    if a.since:
        since = parse_period(a.since, fye)
        wanted = []
        q = latest
        while q and (q.fy, q.q) >= (since.fy, since.q):
            wanted.append(q)
            q = q.prev()
    else:
        wanted, q = [], latest
        for _ in range(n):
            wanted.append(q)
            q = q.prev()

    calls, missing = [], []
    for i, q in enumerate(wanted):
        key = next((k for qq, k in avail if (qq.fy, qq.q) == (q.fy, q.q)), None)
        if not key:
            missing.append({"id": q.label, "label": human_label(q, fye)})
            continue
        text = files[key].read_text(encoding="utf-8", errors="replace")
        segs = parse_segments(text)
        qi = qa_boundary(segs)
        w_prep = sum(words(s["text"]) for s in segs[:qi])
        w_qa = sum(words(s["text"]) for s in segs[qi:])
        dt, dsrc = guess_date(text, q, call_dates)
        n_q = sum(1 for s in segs[qi:] if not s["speaker"].lower().startswith("operator")
                  and not MGMT_RE.search(s["role"] or "") and s["speaker"] not in {m["name"] for m in participants(segs, qi)["management"]})
        calls.append({
            "id": q.label, "label": human_label(q, fye), "file": f"transcripts/{files[key].name}",
            "quarter_end": q.end.isoformat(), "date": dt, "date_source": dsrc,
            "words": words(text), "words_prepared": w_prep, "words_qa": w_qa, "analyst_turns": n_q,
            "participants": participants(segs, qi),
            "depth": "full" if i < a.full else "medium",
            **reaction_for(dt, reactions),
        })

    out = {"ticker": t, "company": comp.get("name"), "fye_month": fye, "generated": date.today().isoformat(),
           "range": {"from": calls[-1]["label"] if calls else None, "to": calls[0]["label"] if calls else None},
           "calls": calls, "missing": missing}
    write_json(d / "calls_index.json", out)

    log(f"{t}: {len(calls)} calls indexadas, {len(missing)} faltan  ({out['range']['from']} -> {out['range']['to']})")
    log(f"  {'call':<9}{'fecha':<12}{'palabras':>9}{'prep.':>7}{'Q&A':>7}{'turnos':>7}  {'prof.':<7}{'reac.1d':>8}  management")
    for c in calls:
        mg = ", ".join(f"{m['name'].split()[-1]} ({m['role'][:12]})" for m in c["participants"]["management"][:3])
        r1 = c.get("reaction_1d_pct")
        log(f"  {c['label']:<9}{c['date'] or 'n.d.':<12}{c['words']:>9,}{c['words_prepared']:>7,}{c['words_qa']:>7,}"
            f"{c['analyst_turns']:>7}  {c['depth']:<7}{(f'{r1:+.1f}%' if r1 is not None else ''):>8}  {mg}")
    for m in missing:
        log(f"  {m['label']:<9}FALTA transcript ({m['id']}): fetch_transcripts.py --quarters {m['id']} o inbox/")
    print(d / "calls_index.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
