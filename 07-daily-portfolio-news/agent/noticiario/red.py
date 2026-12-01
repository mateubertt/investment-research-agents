"""Peticiones HTTP con plazo total, un reintento y como mucho 2 conexiones simultáneas por dominio.

El plazo total importa: algunos servidores envían bytes muy despacio y un timeout normal de
requests (que es por lectura) no los corta nunca.
"""
import os
import socket
import threading
import time
from urllib.parse import urlparse

import requests
import urllib3.util.connection

# Solo IPv4. Con IPv6 anunciado pero sin ruta (como en la red local de desarrollo), urllib3 prueba
# cada dirección IPv6 hasta agotar el timeout antes de pasar a IPv4: ~80 s por petición a Google.
urllib3.util.connection.allowed_gai_family = lambda: socket.AF_INET

UA_NAVEGADOR = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")
# La SEC exige un User-Agent "Nombre contacto" (con paréntesis devuelve 403). Su política pide un email.
UA_SEC = f"NoticiarioLXIA/0.1 {os.environ.get('SEC_CONTACTO') or 'research-bot'}"

# Cabeceras de un navegador normal: varios cortafuegos anti-bot (los de las webs de inversores, por
# ejemplo) rechazan con 403 las peticiones que solo traen User-Agent.
_CABECERAS_NAVEGADOR = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/rss+xml,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,es;q=0.8",
}

_MAX_BYTES = 10_000_000
# Conexiones simultáneas por dominio. Google News responde 503 si recibe varias a la vez desde las
# IP de un centro de datos (la nube de la rutina), así que va de una en una.
_LIMITE_DOMINIO = {"news.google.com": 1}
_ESPERAS_REINTENTO = (4, 12, 30)  # segundos antes de cada reintento por 429/5xx
_semaforos: dict[str, threading.BoundedSemaphore] = {}
_candado = threading.Lock()


def _semaforo(url: str) -> threading.BoundedSemaphore:
    dominio = urlparse(url).netloc
    with _candado:
        return _semaforos.setdefault(dominio, threading.BoundedSemaphore(_LIMITE_DOMINIO.get(dominio, 2)))


def _descargar(metodo: str, url: str, ua: str, plazo: float, cabeceras: dict | None, **kw) -> requests.Response:
    inicio = time.monotonic()
    base = _CABECERAS_NAVEGADOR if ua == UA_NAVEGADOR else {}
    r = requests.request(metodo, url, headers={"User-Agent": ua, **base, **(cabeceras or {})},
                         timeout=(8, 15), stream=True, **kw)
    partes, total = [], 0
    for trozo in r.iter_content(65536):
        partes.append(trozo)
        total += len(trozo)
        if time.monotonic() - inicio > plazo:
            r.close()
            raise requests.Timeout(f"plazo total de {plazo:.0f}s superado")
        if total > _MAX_BYTES:
            break
    r._content = b"".join(partes)
    return r


def pedir(url: str, *, metodo: str = "GET", ua: str = UA_NAVEGADOR, plazo: float = 30,
          cabeceras: dict | None = None, **kw) -> requests.Response:
    """GET/POST que lanza excepción si falla. Reintenta los errores de red una vez y las respuestas
    de saturación (429/5xx) hasta tres veces, esperando cada vez más."""
    error_red = False
    for intento in range(len(_ESPERAS_REINTENTO) + 1):
        try:
            with _semaforo(url):
                r = _descargar(metodo, url, ua, plazo, cabeceras, **kw)
        except (requests.ConnectionError, requests.Timeout):
            if error_red:
                raise
            error_red = True
            time.sleep(2)
            continue
        if r.status_code in (429, 500, 502, 503, 504) and intento < len(_ESPERAS_REINTENTO):
            time.sleep(_ESPERAS_REINTENTO[intento])
            continue
        r.raise_for_status()
        return r
    r.raise_for_status()
    return r
