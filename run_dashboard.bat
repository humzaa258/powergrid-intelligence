@echo off
rem Double-click to install (first time only) and start the dashboard
cd /d "%~dp0"
if not exist .venv (
  py -3 -m venv .venv || python -m venv .venv
  .venv\Scripts\python -m pip install --upgrade pip
)
.venv\Scripts\python -m pip install -q -r requirements.txt
.venv\Scripts\python -m streamlit run app.py --server.address localhost
pause
