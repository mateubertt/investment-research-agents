@echo off
cd /d "%~dp0"
title Screener LXIA - NO CERRAR ESTA VENTANA
echo Arrancando el screener... el navegador se abrira solo en unos segundos.
echo.
python app.py
echo.
echo El servidor se ha detenido. Si arriba hay un error, copialo y pasamelo.
pause
