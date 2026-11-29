@echo off
rem Liga o assistente Lirio e abre o chat no navegador.
rem Pre-requisitos: pasta lirio\.venv criada e lirio\.env com a GROQ_API_KEY (veja lirio\README.md).
chcp 65001 >nul
cd /d "%~dp0lirio"

if not exist ".venv\Scripts\python.exe" (
  echo [ERRO] Ambiente do Lirio nao encontrado. Rode antes, dentro da pasta lirio:
  echo        py -m venv .venv ^&^& .venv\Scripts\activate ^&^& pip install -e ".[dev]"
  pause
  exit /b 1
)
if not exist ".env" (
  echo [ERRO] Falta o arquivo lirio\.env. Copie lirio\.env.example para lirio\.env e preencha a GROQ_API_KEY.
  pause
  exit /b 1
)

echo Ligando o Lirio... (a primeira vez demora; aguarde "Lirio no ar")
start "Lirio (nao feche esta janela)" cmd /k ".venv\Scripts\python.exe -m lirio servir"

rem espera a base carregar e abre o chat
timeout /t 25 /nobreak >nul
start "" "http://localhost:8000"
