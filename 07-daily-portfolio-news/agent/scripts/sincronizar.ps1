# Descarga de GitHub los informes nuevos a la carpeta informes/ de este proyecto.
# Lo ejecuta la tarea programada "Noticiario LXIA" al iniciar sesión en Windows y cada día a las 9:00.
$ErrorActionPreference = "Continue"
$repo = Split-Path -Parent $PSScriptRoot
$log = Join-Path $repo "sincronizacion.log"

Set-Location $repo
$hora = Get-Date -Format "yyyy-MM-dd HH:mm"
$salida = git pull --ff-only 2>&1 | Out-String
Add-Content -Path $log -Value "[$hora] $($salida.Trim())" -Encoding utf8
