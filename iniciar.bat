@echo off
title IBI CLAUSUS CRM
cd /d "%~dp0"
echo ========================================================
echo        INICIANDO IBI CLAUSUS CRM (LOCAL)
echo ========================================================
echo.
echo URL: http://127.0.0.1:8000/admin/
echo Usuario: admin
echo Clave: admin1234
echo.
echo Presiona Ctrl+C para detener el servidor.
echo ========================================================
echo.
call venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
pause
