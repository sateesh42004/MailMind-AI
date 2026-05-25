@echo off
cd /d "C:\Users\nsath\OneDrive\Desktop\Email_summariser\backend"
set PYTHONPATH=..
python -m uvicorn main:app --port 8000
