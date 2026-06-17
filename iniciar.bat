@echo off
chcp 65001 >nul
title CantinaCamp
cd /d "%~dp0"

echo ============================================
echo            CantinaCamp  🏕️
echo ============================================
echo.

REM ---------- 1) Backend: ambiente Python ----------
cd backend
if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Preparando o servidor ^(primeira vez, pode demorar^)...
    python -m venv .venv
    if errorlevel 1 (
        echo ERRO: Python nao encontrado. Instale o Python 3.11+ e marque "Add to PATH".
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)
cd ..

REM ---------- 2) Frontend: build (so na primeira vez) ----------
if not exist "frontend\dist\index.html" (
    echo [2/3] Montando a interface ^(primeira vez, precisa de internet^)...
    cd frontend
    call npm install
    if errorlevel 1 (
        echo ERRO: Node.js nao encontrado. Instale o Node.js 18+ e rode novamente.
        pause
        exit /b 1
    )
    call npm run build
    cd ..
)

REM ---------- 3) Inicia o servidor (serve interface + API) ----------
echo [3/3] Iniciando...
echo.
echo   Abra no navegador:   http://localhost:8000
echo.
echo   Outros quiosques na mesma rede Wi-Fi usam o IP deste PC,
echo   ex: http://192.168.0.10:8000  (descubra com "ipconfig").
echo.
echo   Feche esta janela para encerrar.
echo ============================================

start "" /b cmd /c "timeout /t 3 >nul & start http://localhost:8000"

cd backend
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000

pause
