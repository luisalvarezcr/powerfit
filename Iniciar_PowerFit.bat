@echo off
title Power Fit - Sistema de Costos
cd /d "%~dp0app"

echo ============================================
echo   POWER FIT - Sistema de Costos
echo ============================================
echo.
echo Iniciando la aplicacion...
echo El navegador se abrira solo en unos segundos.
echo.
echo Para cerrar la aplicacion, cierre esta ventana.
echo ============================================
echo.

REM Detecta el comando de Python disponible (py o python)
set PY=py
where py >nul 2>nul
if errorlevel 1 set PY=python

%PY% --version >nul 2>nul
if errorlevel 1 (
    echo No se encontro Python en esta computadora.
    echo Instale Python desde https://www.python.org/downloads/ y vuelva a intentar.
    pause
    exit /b 1
)

REM Instala los componentes la primera vez, si faltan
%PY% -c "import streamlit, pandas, openpyxl, plotly" 2>nul
if errorlevel 1 (
    echo Instalando componentes necesarios por primera vez. Esto toma unos minutos...
    %PY% -m pip install streamlit pandas openpyxl plotly
)

REM Abre el navegador cuando la app ya este lista
start "" cmd /c "timeout /t 6 /nobreak >nul & start http://localhost:8501"

REM Lanza la app (la configuracion esta en app\.streamlit\config.toml)
%PY% -m streamlit run Inicio.py

pause
