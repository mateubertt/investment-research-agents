"""Fusiona las salidas de los subagentes (data/{T}/work/*.json) en data/{T}/report.json.

Uso:
    python scripts/merge_work.py UBER --meta data/UBER/work/meta.json
    python scripts/merge_work.py UBER --keep-cover      # conserva cover/analyst_view ya escritos en report.json

Que hace:
    - Lee work/results.json, transcript.json, calls_history.json, sector.json, news.json (los que existan).
    - Renumera las fuentes locales de cada fichero a una lista global S1..Sn (primarias primero) y reescribe
      todas las citas [Sn] de los textos.
    - Ensambla las secciones del esquema (report-schema.md). sector.json alimenta results.sector_context y
      peers_table; news.json alimenta timeline, events, market_context.
    - Deja cover y analyst_view como placeholders (los escribe el coordinador) salvo --keep-cover.
    - Imprime gaps y anomalies de todos los subagentes.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

from common import log, read_json, ticker_dir, write_json

ORDER = ["results", "transcript", "calls_history", "sector", "news"]
CITE_TOKEN = re.compile(r"\[(S\d+(?:\s*,\s*S\d+)*)([^\]]*)\]")




_NOISE = ("8-k", "8 k", "ex-99.1", "ex 99 1", "exhibit 99.1", "ex-99.2", "ex 99 2", "exhibit 99.2", "form", "inc.", "inc", "nota de prensa",
          "press release", "sec", "(", ")", ":", ",", "de la", "del", "the")


def _title_key(title: str) -> str:
    """Clave de deduplicacion: minusculas, sin ruido ('8-K EX-99.1', 'Inc.', 'nota de prensa'), primeros 50 caracteres."""
    t = title.lower()
    for n in _NOISE:
        t = t.replace(n, " ")
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    return t[:50]

def rewrite_cites(obj, mapping: dict[str, str]):
    if isinstance(obj, str):
        def repl(m):
            ids = [x.strip() for x in m.group(1).split(",")]
            new = [mapping.get(i, i) for i in ids]
            return "[" + ", ".join(new) + m.group(2) + "]"
        return CITE_TOKEN.sub(repl, obj)
    if isinstance(obj, list):
        return [rewrite_cites(x, mapping) for x in obj]
    if isinstance(obj, dict):
        return {k: rewrite_cites(v, mapping) for k, v in obj.items()}
    return obj


def md_join(*parts):
    return "\n\n".join(p for p in parts if p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ticker")
    ap.add_argument("--meta", help="JSON con meta (y opcionalmente cover/analyst_view/charts extra)")
    ap.add_argument("--keep-cover", action="store_true")
    a = ap.parse_args()
    t = a.ticker.upper()
    d = ticker_dir(t)
    work = {}
    for k in ORDER:
        full = d / "work" / f"{k}.json"
        parts = sorted((d / "work").glob(f"{k}_part*.json"), key=lambda x: int(re.findall(r"part(\d+)", x.name)[0]))
        if parts and (not full.exists() or max(x.stat().st_mtime for x in parts) > full.stat().st_mtime):
            merged = {}
            for part in parts:
                for kk, vv in (read_json(part) or {}).items():
                    if isinstance(vv, list) and isinstance(merged.get(kk), list):
                        merged[kk] += vv
                    elif kk not in merged:
                        merged[kk] = vv
            write_json(full, merged)
            log(f"  {k}: ensamblado desde {len(parts)} partes")
        work[k] = read_json(full)
    for k, v in work.items():
        log(f"  {k}: {'OK' if v else 'FALTA'}")

    # --- fuentes globales ---
    sources, seen = [], {}
    maps: dict[str, dict[str, str]] = {}
    for k in ORDER:
        w = work.get(k)
        if not w:
            continue
        maps[k] = {}
        for s in w.get("sources", []):
            if not s.get("title"):
                s["title"] = s.get("name") or s.get("description") or f"Fuente {s.get('id')} ({k})"
            title_key = _title_key(s.get("title") or "")
            url_key = (s.get("url") or "").strip().lower().rstrip("/")
            hit = seen.get("t:" + title_key) or (seen.get("u:" + url_key) if url_key and not url_key.startswith("data/") else None)
            if hit:
                maps[k][s["id"]] = hit
                continue
            new_id = f"S{len(sources) + 1}"
            seen["t:" + title_key] = new_id
            if url_key:
                seen["u:" + url_key] = new_id
            maps[k][s["id"]] = new_id
            sources.append({**s, "id": new_id})
        work[k] = rewrite_cites({kk: vv for kk, vv in w.items() if kk != "sources"}, maps[k])

    R, T, H, S, N = (work.get(k) or {} for k in ORDER)
    prev = read_json(d / "report.json", {}) if a.keep_cover else {}
    extra = read_json(Path(a.meta), {}) if a.meta else {}

    # --- timeline: resultados + noticias, ordenada ---
    timeline = list(R.get("timeline", [])) + list(N.get("timeline", []))
    seen_t = set()
    tl = []
    for e in timeline:
        key = (e.get("date"), (e.get("title") or "")[:40].lower())
        if key in seen_t:
            continue
        seen_t.add(key)
        tl.append(e)
    tl.sort(key=lambda e: e.get("date") or "")

    events = md_join(R.get("events"),
                     ("#### Hechos relevantes fuera de la nota de prensa\n\n" + N["events"]) if N.get("events") else None,
                     ("#### Regulatorio y legal\n\n" + N["regulatory_or_legal"]) if N.get("regulatory_or_legal") else None)
    if N.get("post_period"):
        events = md_join(events, "#### Hechos posteriores al periodo (hasta la fecha del informe)\n\n" + "\n".join(
            f"- **{e.get('date')}** · {e.get('title')}. {e.get('detail', '')}" for e in N["post_period"]))

    sector = md_join(S.get("sector_context"),
                     ("#### Vehículos autónomos: mapa competitivo\n\n" + S["av_landscape"]) if S.get("av_landscape") else None,
                     ("#### Read-across de los peers\n\n" + S["peer_readacross"]) if S.get("peer_readacross") else None)

    market = md_join(T.get("market_context"), N.get("market_context"))
    if N.get("sell_side_reactions"):
        market = md_join(market, "#### Reacciones del sell-side publicadas\n\n" + "\n".join(
            f"- **{r.get('firm')}** ({r.get('date')}): {r.get('summary')} [{r.get('source')}]" if r.get("source") else
            f"- **{r.get('firm')}** ({r.get('date')}): {r.get('summary')}" for r in N["sell_side_reactions"]))

    charts = []
    for k in ORDER:
        charts += (work.get(k) or {}).get("charts", []) or []
    charts += extra.get("charts", [])

    rep = {
        "meta": {**extra.get("meta", {}), **({"report_date": date.today().isoformat()} if "report_date" not in extra.get("meta", {}) else {})},
        "cover": prev.get("cover") or extra.get("cover") or {"headline": "", "subheadline": "", "stance": {"label": "", "tone": "neutral"}, "kpis": [], "bullets": []},
        "results": {
            "summary": R.get("summary", ""), "kpi_table": R.get("kpi_table"), "segments": R.get("segments", ""),
            "segments_table": R.get("segments_table"), "timeline": tl, "events": events,
            "capital_allocation": R.get("capital_allocation", ""), "capital_table": R.get("capital_table"),
            "sector_context": sector, "peers_table": S.get("peers_table"), "risks": R.get("risks", []),
            "watch_next": R.get("watch_next", []), "notes": R.get("notes", ""),
        },
        "transcript": {
            "key_messages": T.get("key_messages", ""),
            "quotes": ([{"who": q.get("speaker"), "role": ", ".join(x for x in (q.get("role"), q.get("section")) if x), "text": q.get("text")}
                        for q in H.get("latest_call_extracts", [])] or T.get("quotes", [])),
            "subtext": T.get("subtext", ""),
            "tone_table": T.get("tone_table"), "qa": T.get("qa", []), "risk_vectors": T.get("risk_vectors", ""),
            "market_context": market, "watch_validate": T.get("watch_validate", ""),
        },
        "calls_history": {
            "intro": H.get("intro", ""), "guidance_table": H.get("guidance_table"), "themes_table": H.get("themes_table"),
            "scorecard": H.get("scorecard", ""), "calls": H.get("calls", []),
            "themes": H.get("themes", []), "threads": H.get("threads", []), "coherence_table": H.get("coherence_table"),
            "recurring_questions": H.get("recurring_questions", []),
        },
        "analyst_view": prev.get("analyst_view") or extra.get("analyst_view") or {"stance": "", "thesis_impact": "", "positives": [], "negatives": [], "stance_text": "", "what_would_change": "", "open_questions": []},
        "charts": charts,
        "sources": sources,
        "_work_meta": {
            "key_numbers": R.get("key_numbers"), "tone": T.get("tone"), "keywords": T.get("keywords"),
            "recurring_questions": H.get("recurring_questions"),
            "gaps": {k: (work.get(k) or {}).get("gaps") for k in ORDER},
            "anomalies": {k: (work.get(k) or {}).get("anomalies") for k in ORDER},
        },
    }
    write_json(d / "report.json", rep)
    log(f"  {len(sources)} fuentes globales, {len(charts)} charts, {len(tl)} hitos, {len(rep['transcript']['qa'])} Q&A, {len(rep['calls_history']['themes'])} temas / {len(rep['calls_history']['calls'])} fichas")
    for k in ORDER:
        w = work.get(k) or {}
        if w.get("gaps"):
            log(f"  GAPS {k}: " + " | ".join(str(g) for g in w["gaps"]))
        if w.get("anomalies"):
            log(f"  ANOMALIES {k}: " + " | ".join(str(g) for g in w["anomalies"]))
    print(d / "report.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
