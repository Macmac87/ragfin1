@echo off
echo ========================================
echo    RAGFIN1 - Iniciando servidor
echo ========================================
echo.

REM Activar entorno virtual
call venv\Scripts\activate.bat

REM Configurar TEST_MODE
set TEST_MODE=true

REM Iniciar servidor
echo Iniciando RAGFIN1 en modo TEST...
echo API estara disponible en: http://localhost:8000
echo Docs interactivas en: http://localhost:8000/docs
echo.
echo Presiona Ctrl+C para detener
echo.

python main.py

pause
