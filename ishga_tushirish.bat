@echo off
chcp 65001 >nul
rem Bosim Baraka: serverni va ngrok tunnelini alohida oynalarda ishga tushiradi.
cd /d "%~dp0"

rem Avval tizimdagi ngrok (Microsoft Store versiyasi - token shunda sozlangan), bo'lmasa android-tools dagisi
set NGROK=ngrok
where ngrok >nul 2>&1 || set NGROK=%USERPROFILE%\android-tools\ngrok\ngrok.exe

start "Bosim Baraka - server" cmd /k python server.py
timeout /t 2 /nobreak >nul
start "Bosim Baraka - ngrok" cmd /k ""%NGROK%" http 8000"

echo.
echo  Server va ngrok ishga tushdi.
echo  ngrok oynasidagi "Forwarding  https://....ngrok-free..." manzili - ilova va sayt manzili.
echo  To'xtatish uchun ikkala oynani yoping.
echo.
pause
