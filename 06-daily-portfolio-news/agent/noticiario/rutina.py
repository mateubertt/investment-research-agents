"""Pasos de control de la rutina diaria en GitHub Actions.

    python -m noticiario.rutina toca [--forzar]   # ¿hay que generar el informe ahora? (salida para $GITHUB_OUTPUT)
    python -m noticiario.rutina cerrar AAAA-MM-DD # el informe se publicó: avanzar el estado

GitHub programa los cron en UTC y Chile cambia de horario, así que la rutina se lanza a las 11:00 y
a las 12:00 UTC: una de las dos cae a las 8:00 en Chile. Esta comprobación descarta la que llega antes
de las 8:00 y la que llega cuando el informe del día ya está hecho.
"""
import sys
from datetime import datetime

from . import estado, ventana


def toca(ahora: datetime, forzar: bool = False) -> tuple[bool, str]:
    hoy = ahora.date()
    ultimo = estado.ultimo_hasta()
    if forzar:
        return True, "ejecución manual forzada"
    if not ventana.es_dia_habil(hoy):
        return False, f"no es día hábil ({ventana.festivo(hoy) or 'fin de semana'})"
    if ahora.time() < ventana.HORA_INFORME:
        return False, "todavía no son las 8:00 en Chile (la otra ejecución programada lo hará)"
    if ultimo is not None and ultimo.astimezone(ventana.TZ).date() == hoy:
        return False, "el informe de hoy ya está publicado"
    return True, "día hábil, después de las 8:00 y sin informe todavía"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    if orden == "toca":
        ahora = datetime.now(ventana.TZ)
        si, motivo = toca(ahora, "--forzar" in sys.argv)
        print(f"toca={'true' if si else 'false'}")
        print(f"fecha={ahora.date().isoformat()}")
        print(f"motivo={motivo}")
    elif orden == "cerrar" and len(sys.argv) > 2:
        hasta = estado.cerrar(sys.argv[2])
        print(f"Estado actualizado: el próximo informe cubrirá desde {hasta:%d/%m %H:%M}.")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
