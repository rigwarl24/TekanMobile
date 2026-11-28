@echo off
chcp 65001 >nul
rem ─────────────────────────────────────────────────────────────────────────
rem  Демо TekanMobile в интернете через Cloudflare Tunnel (двойной клик).
rem  Открывает 3 окна: MySQL (если не запущен), сайт и туннель.
rem  Ссылку https://....trycloudflare.com ищите в окне «TekanMobile tunnel».
rem  Сайт доступен, пока открыты эти окна и включён компьютер.
rem  При каждом запуске ссылка новая — отправляйте владельцу свежую.
rem ─────────────────────────────────────────────────────────────────────────
cd /d "%~dp0.."

set "XAMPP=C:\Program Files\Xampp"
set "CF=C:\Program Files (x86)\cloudflared\cloudflared.exe"

rem 1. MySQL: запускаем, только если порт 3306 ещё не слушается
netstat -ano | findstr /R /C:":3306 .*LISTENING" >nul
if errorlevel 1 (
  echo Запускаю MySQL...
  start "MySQL" /min cmd /c ""%XAMPP%\mysql_start.bat""
  timeout /t 6 /nobreak >nul
) else (
  echo MySQL уже работает.
)

rem 2. Сайт: запускаем, только если порт 5000 ещё свободен
netstat -ano | findstr /R /C:":5000 .*LISTENING" >nul
if errorlevel 1 (
  echo Запускаю сайт...
  start "TekanMobile site" cmd /k ".venv\Scripts\python.exe -m flask --app app.py run --port 5000"
  timeout /t 4 /nobreak >nul
) else (
  echo Сайт уже работает на порту 5000.
)

rem 3. Туннель: в этом окне появится ссылка https://....trycloudflare.com
start "TekanMobile tunnel" cmd /k ""%CF%" tunnel --no-autoupdate --url http://localhost:5000"

echo.
echo Готово. Ссылка для владельца появится в окне "TekanMobile tunnel"
echo (строка вида https://....trycloudflare.com). Чтобы остановить демо, закройте окна.
pause
