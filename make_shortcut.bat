@echo off
chcp 65001 >nul
title Create Shortcut - Book Translator AI
color 0A

set "SCRIPT_DIR=%~dp0"
set "TARGET=%SCRIPT_DIR%start.bat"
set "ICON=%SCRIPT_DIR%icon.ico"
set "SHORTCUT=%USERPROFILE%\Desktop\Book Translator AI.lnk"

echo ============================================================
echo   Creating Desktop Shortcut for Book Translator AI
echo ============================================================
echo.

if not exist "%TARGET%" (
    echo [ERROR] start.bat not found next to this file.
    echo Expected: %TARGET%
    pause
    exit /b 1
)

if not exist "%ICON%" (
    echo [WARN] icon.ico not found at: %ICON%
    echo        Shortcut will be created without a custom icon.
    echo.
    powershell -NoProfile -Command ^
      "$ws = New-Object -ComObject WScript.Shell; " ^
      "$s = $ws.CreateShortcut('%SHORTCUT%'); " ^
      "$s.TargetPath = '%TARGET%'; " ^
      "$s.WorkingDirectory = '%SCRIPT_DIR%'; " ^
      "$s.Description = 'Book Translator AI - Web UI'; " ^
      "$s.Save()"
) else (
    powershell -NoProfile -Command ^
      "$ws = New-Object -ComObject WScript.Shell; " ^
      "$s = $ws.CreateShortcut('%SHORTCUT%'); " ^
      "$s.TargetPath = '%TARGET%'; " ^
      "$s.WorkingDirectory = '%SCRIPT_DIR%'; " ^
      "$s.IconLocation = '%ICON%'; " ^
      "$s.Description = 'Book Translator AI - Web UI'; " ^
      "$s.Save()"
)

if errorlevel 1 (
    echo.
    echo [ERROR] Failed to create shortcut.
    pause
    exit /b 1
)

echo.
echo [OK] Shortcut created on Desktop:
echo      Book Translator AI
echo      (double-click it to launch with your custom icon)
echo.
pause