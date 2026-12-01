#!/usr/bin/env bash
# Cierra el informe de FECHA y lo sube a main. Lo ejecuta la rutina de la nube en su último paso.
#
# La identidad de git va en variables de entorno y no con "git config": en la rutina, "git config"
# pide un permiso que nadie puede dar y la ejecución se queda esperando sin publicar el informe.
#
# Uso: bash scripts/publicar.sh AAAA-MM-DD
set -euo pipefail
fecha="${1:?Falta la fecha (AAAA-MM-DD)}"
cd "$(dirname "$0")/.."

export GIT_AUTHOR_NAME="Noticiario LXIA" GIT_AUTHOR_EMAIL="mateubert1@gmail.com"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"

.venv/bin/python -m noticiario.rutina cerrar "$fecha"
git add informes/ estado/
git commit -q -m "Informe $fecha"
# Si main avanzó mientras tanto, se pone encima y se reintenta una vez.
git push -q origin HEAD:main || { git pull -q --rebase origin main && git push -q origin HEAD:main; }
echo "Publicado: informes/${fecha:0:7}/$fecha.pdf"
