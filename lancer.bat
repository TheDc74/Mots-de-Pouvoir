@echo off
rem Double-clique ce fichier : il prepare tout la 1re fois, puis lance le jeu.
rem Options : lancer.bat --modele=tiny   (plus rapide)    lancer.bat --sans-voix   (clavier seulement)
cd /d "%~dp0"
if not exist .venv (
    echo Premiere installation, patience quelques minutes...
    python -m venv .venv
    .venv\Scripts\python -m pip install --upgrade pip
    .venv\Scripts\python -m pip install -r requirements.txt
)
.venv\Scripts\python jeu.py %*
if errorlevel 1 pause
