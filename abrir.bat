@echo off
title Catalogo Ole
python "%~dp0servidor.py"
if errorlevel 1 pause
