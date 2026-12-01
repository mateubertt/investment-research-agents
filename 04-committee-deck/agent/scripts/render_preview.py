"""Renderiza cada lamina de un .pptx a PNG con PowerPoint (instancia propia, solo lectura).

Uso: python render_preview.py <deck.pptx> <carpeta_salida> [laminas, ej. 2,9,19]

Sirve para revisar a ojo lo que el control automatico no ve (etiquetas que chocan,
espacios vacios, graficos ilegibles). No modifica el archivo.
"""
import os
import sys

import pythoncom
import win32com.client


def main():
    src, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    only = {int(x) for x in sys.argv[3].split(",")} if len(sys.argv) > 3 else None
    os.makedirs(out, exist_ok=True)
    pythoncom.CoInitialize()
    pp = win32com.client.DispatchEx("PowerPoint.Application")
    try:
        pres = pp.Presentations.Open(src, True, False, False)  # ReadOnly, Untitled, WithWindow
        n = pres.Slides.Count
        for i in range(1, n + 1):
            if only and i not in only:
                continue
            pres.Slides(i).Export(os.path.join(out, f"s{i:02d}.png"), "PNG", 1600, 900)
        pres.Close()
        print(f"{n} láminas; PNG en {out}")
    finally:
        pp.Quit()
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    main()
