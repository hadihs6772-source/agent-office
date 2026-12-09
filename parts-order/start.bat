@echo off
chcp 65001 >nul
title Parts Order Server
cd /d "%~dp0"
git pull --rebase --autostash
node server.js
pause
