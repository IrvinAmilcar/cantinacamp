@echo off
chcp 65001 >nul
title CantinaCamp - Demonstracao
cd /d "%~dp0backend"

echo ============================================
echo   CantinaCamp - rodando demonstracao...
echo   (cenario completo, em reais, sem mexer
echo    nos dados reais - usa banco temporario)
echo ============================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo Primeira execucao: preparando o ambiente...
    python -m venv .venv
    if errorlevel 1 (
        echo ERRO: Python nao encontrado. Instale o Python 3.11+ e marque "Add to PATH".
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

".venv\Scripts\python.exe" demo.py
echo.
pause
