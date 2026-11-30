@echo off
chcp 936 >nul
cd /d "%~dp0"
echo 正在更新天津动态数据，请稍候...
"D:\MOSS\comfy\venv\Scripts\python.exe" scraper_tj_events.py
"D:\MOSS\comfy\venv\Scripts\python.exe" scraper_weather.py`r`n"D:\MOSS\comfy\venv\Scripts\python.exe" scraper_bili.py
"D:\MOSS\comfy\venv\Scripts\python.exe" build_ui.py
echo 更新完成，正在打开软件...
start "" "D:\MOSS\comfy\venv\Scripts\pythonw.exe" "%~dp0app.py"
timeout /t 3 >nul

