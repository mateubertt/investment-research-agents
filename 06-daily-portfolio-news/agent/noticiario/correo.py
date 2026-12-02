"""Envía por correo el último informe: el PDF adjunto y el resumen (estado/correo.html) en el cuerpo.

Lo ejecuta .github/workflows/enviar-informe.yml cuando la rutina sube un PDF nuevo. Solo usa la
biblioteca estándar, así que no hace falta instalar dependencias.

Dos formas de envío, según qué variables de entorno haya:
    RESEND_API_KEY   clave de resend.com. Sin dominio propio, Resend envía desde onboarding@resend.dev
                     y solo a la dirección con la que se registró la cuenta.
    GMAIL_USUARIO y GMAIL_CLAVE_APP
                     Gmail por SMTP con una contraseña de aplicación (requiere verificación en 2 pasos).
    CORREO_DESTINO   destinatario.

Uso: python3 -m noticiario.correo [AAAA-MM-DD]
"""
import base64
import json
import os
import re
import smtplib
import sys
import urllib.request
from email.message import EmailMessage
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _contenido(fecha: str) -> tuple[str, str, Path]:
    """(asunto, html, ruta del PDF) del informe de `fecha`."""
    pdf = RAIZ / "informes" / fecha[:7] / f"{fecha}.pdf"
    cuerpo = RAIZ / "estado" / "correo.html"
    html = cuerpo.read_text(encoding="utf-8") if cuerpo.exists() else ""
    titulo = re.search(r"<title>(.*?)</title>", html, re.S)
    asunto = titulo.group(1).replace("&amp;", "&").strip() if titulo else f"Noticiario LXIA {fecha}"
    return asunto, html or f"<p>Adjunto el Noticiario LXIA del {fecha}.</p>", pdf


def _por_resend(clave: str, destino: str, asunto: str, html: str, pdf: Path) -> None:
    datos = {"from": "Noticiario LXIA <onboarding@resend.dev>", "to": [destino], "subject": asunto, "html": html,
             "attachments": [{"filename": f"Noticiario LXIA {pdf.stem}.pdf",
                              "content": base64.b64encode(pdf.read_bytes()).decode()}]}
    peticion = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(datos).encode(), method="POST",
                                      headers={"Authorization": f"Bearer {clave}", "Content-Type": "application/json",
                                               "User-Agent": "NoticiarioLXIA/1.0"})
    with urllib.request.urlopen(peticion, timeout=60) as r:
        print("Resend:", r.status, r.read().decode()[:200])


def _por_gmail(usuario: str, clave: str, destino: str, asunto: str, html: str, pdf: Path) -> None:
    msg = EmailMessage()
    msg["Subject"] = asunto
    msg["From"] = f"Noticiario LXIA <{usuario}>"
    msg["To"] = destino
    msg.set_content(f"Adjunto el Noticiario LXIA del {pdf.stem}.")
    msg.add_alternative(html, subtype="html")
    msg.add_attachment(pdf.read_bytes(), maintype="application", subtype="pdf", filename=f"Noticiario LXIA {pdf.stem}.pdf")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as smtp:
        smtp.login(usuario, clave.replace(" ", ""))  # Google la muestra en grupos de 4
        smtp.send_message(msg)


def enviar(fecha: str) -> None:
    asunto, html, pdf = _contenido(fecha)
    destino = os.environ.get("CORREO_DESTINO") or os.environ.get("GMAIL_USUARIO", "")
    if os.environ.get("RESEND_API_KEY"):
        _por_resend(os.environ["RESEND_API_KEY"], destino, asunto, html, pdf)
    elif os.environ.get("GMAIL_CLAVE_APP"):
        _por_gmail(os.environ["GMAIL_USUARIO"], os.environ["GMAIL_CLAVE_APP"], destino, asunto, html, pdf)
    else:
        sys.exit("Falta RESEND_API_KEY o GMAIL_CLAVE_APP: no hay forma de enviar el correo.")
    print(f"Enviado a {destino}: {asunto}")


def main() -> None:
    if len(sys.argv) > 1:
        fecha = sys.argv[1]
    else:  # el último informe publicado
        fecha = json.loads((RAIZ / "estado" / "ultimo_informe.json").read_text(encoding="utf-8"))["fecha"]
    enviar(fecha)


if __name__ == "__main__":
    main()
