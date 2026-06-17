@echo off
chcp 65001 >nul
title CantinaCamp - Servidor
cd /d "%~dp0backend"

echo ============================================
echo   CantinaCamp - iniciando o servidor...
echo ============================================
echo.

REM Cria o ambiente Python e instala dependencias na primeira execucao.
if not exist ".venv\Scripts\python.exe" (
    echo Primeira execucao: preparando o ambiente ^(pode demorar alguns minutos^)...
    python -m venv .venv
    if errorlevel 1 (
        echo.
        echo ERRO: Python nao encontrado. Instale o Python 3.11+ e marque "Add to PATH".
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

echo.
echo Servidor disponivel na rede local:
echo   - Neste computador:  http://localhost:8000
echo   - Documentacao API:  http://localhost:8000/docs
echo.
echo Para outros quiosques na mesma rede Wi-Fi, use o IP deste computador.
echo (descubra com o comando "ipconfig", ex: http://192.168.0.10:8000)
echo.
echo Feche esta janela para encerrar o servidor.
echo ============================================

REM Abre a documentacao no navegador apos um instante.
start "" /b cmd /c "timeout /t 3 >nul & start http://localhost:8000/docs"

REM --host 0.0.0.0 permite acesso dos outros quiosques na rede local.
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000

pause
