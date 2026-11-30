@echo off
chcp 936 >nul
cd /d "%~dp0"
"D:\MOSS\comfy\venv\Scripts\python.exe" scraper_weibo.py >> weibo.log 2>&1
"D:\MOSS\comfy\venv\Scripts\python.exe" build_ui.py >> weibo.log 2>&1
