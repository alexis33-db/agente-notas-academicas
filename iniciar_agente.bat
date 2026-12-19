@echo off
title Agente de notas - traza
cd /d "%~dp0"
"C:\Users\Alexi\OneDrive\Documents\Laboratorio\.venv\Scripts\python.exe" -m streamlit run app.py --server.port 8510
pause
