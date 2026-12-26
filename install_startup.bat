@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "STARTUP_BAT=%STARTUP_DIR%\ArduinoClock.bat"

if not exist "%SCRIPT_DIR%start_clock.vbs" (
  echo Could not find start_clock.vbs next to this installer.
  pause
  exit /b 1
)

if not exist "%SCRIPT_DIR%pc_clock.py" (
  echo Could not find pc_clock.py next to this installer.
  pause
  exit /b 1
)

if not exist "%STARTUP_DIR%" mkdir "%STARTUP_DIR%"

rem Remove old startup entries to avoid running two scripts.
if exist "%STARTUP_DIR%\Arduino Uptime.lnk" del "%STARTUP_DIR%\Arduino Uptime.lnk"
if exist "%STARTUP_DIR%\ArduinoUptime.bat" del "%STARTUP_DIR%\ArduinoUptime.bat"

(
  echo @echo off
  echo start "" wscript.exe "%SCRIPT_DIR%start_clock.vbs"
) > "%STARTUP_BAT%"

if errorlevel 1 (
  echo Could not create the startup runner.
  pause
  exit /b 1
)

echo.
echo Startup runner created: %STARTUP_BAT%
echo Python will restart automatically if it stops.
echo Log file: %SCRIPT_DIR%pc_clock.log
echo Restart Windows or sign out and back in for automatic startup.
pause
