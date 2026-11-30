@echo off
chcp 936 >nul
cd /d "%~dp0"
"D:\MOSS\comfy\venv\Scripts\python.exe" scraper_tj_events.py >> update.log 2>&1
"D:\MOSS\comfy\venv\Scripts\python.exe" scraper_weather.py >> update.log 2>&1`r`n"D:\MOSS\comfy\venv\Scripts\python.exe" scraper_bili.py >> update.log 2>&1 >> update.log 2>&1
"D:\MOSS\comfy\venv\Scripts\python.exe" build_ui.py >> update.log 2>&1

