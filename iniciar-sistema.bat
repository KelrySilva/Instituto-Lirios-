@echo off
rem Liga a API do sistema de gestao (Node + MySQL). O MySQL precisa estar rodando.
chcp 65001 >nul
cd /d "%~dp0server"
if not exist "node_modules" (
  echo Instalando dependencias do servidor...
  call npm install
)
start "API do sistema (nao feche esta janela)" cmd /k "npm start"
