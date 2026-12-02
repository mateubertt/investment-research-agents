# -*- coding: utf-8 -*-
"""Convierte la tesis Markdown a HTML (estilo de los informes ONON/Crocs/TGLS/SFM) y a PDF con Chrome headless.
Uso: python scripts/md_to_pdf.py output/<work>/<TICKER>_tesis.md "Titulo del documento"
Requiere: pip install markdown; Chrome o Edge instalado."""
import markdown, pathlib, subprocess, sys, shutil

CSS = """
@page { size: A4; margin: 20mm 16mm 18mm 16mm; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", Arial, sans-serif; color: #171614; font-size: 10.3pt; line-height: 1.5; max-width: 100%; }
h1 { font-size: 18pt; color: #0b0b0b; border-bottom: 3px solid #2a78d6; padding-bottom: 8px; margin-top: 0; }
h2 { font-size: 14pt; color: #0b0b0b; border-bottom: 1.5px solid #e1e0d9; padding-bottom: 4px; margin-top: 28px; }
h3 { font-size: 12pt; color: #184f95; margin-top: 20px; }
h4 { font-size: 10.8pt; color: #52514e; margin-top: 14px; }
p { margin: 8px 0; text-align: justify; }
strong { color: #0b0b0b; } em { color: #3a3a38; }
blockquote { background: #f2f6fc; border-left: 4px solid #2a78d6; margin: 14px 0; padding: 10px 16px; border-radius: 0 4px 4px 0; font-size: 10pt; }
blockquote p { margin: 4px 0; }
table { border-collapse: collapse; width: 100%; margin: 10px 0 16px 0; font-size: 8.6pt; break-inside: avoid; }
th, td { border: 1px solid #d8d7d0; padding: 4px 6px; text-align: left; vertical-align: top; }
th { background: #eef3fb; color: #0b0b0b; font-weight: 600; }
tr:nth-child(even) td { background: #fafaf8; }
code { background: #f2f1ec; padding: 1px 4px; border-radius: 3px; font-size: 9pt; font-family: Consolas, monospace; }
pre { background: #1a1a19; color: #e7e6e1; padding: 12px 14px; border-radius: 6px; font-size: 7.6pt; white-space: pre-wrap; word-wrap: break-word; line-height: 1.45; break-inside: avoid; }
pre code { background: none; color: inherit; padding: 0; }
img { max-width: 100%; display: block; margin: 12px auto; break-inside: avoid; }
hr { border: none; border-top: 1.5px solid #e1e0d9; margin: 22px 0; }
a { color: #184f95; } ul, ol { margin: 6px 0; padding-left: 22px; } li { margin: 3px 0; }
"""

CHROME = [r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
          "/usr/bin/google-chrome", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]


def main(md_path, doc_title):
    md = pathlib.Path(md_path)
    body = markdown.markdown(md.read_text(encoding="utf-8"), extensions=["tables", "fenced_code", "sane_lists", "nl2br"])
    html = md.with_suffix(".html")
    html.write_text(f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>{doc_title}</title><style>{CSS}</style></head><body>{body}</body></html>', encoding="utf-8")
    pdf = md.with_suffix(".pdf")
    exe = next((c for c in CHROME if pathlib.Path(c).exists()), None) or shutil.which("chrome") or shutil.which("msedge")
    if not exe:
        print("HTML escrito; no se encontro Chrome/Edge para el PDF:", html); return
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf.resolve()}", html.resolve().as_uri()],
                   check=False, capture_output=True)
    print("PDF escrito en:", pdf)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "Tesis de inversión")
