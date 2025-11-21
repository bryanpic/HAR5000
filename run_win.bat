@echo off
echo Checking dependencies...
pip install -r requirements.txt
python -m playwright install chromium

echo Starting Application...
python main.py
pause

