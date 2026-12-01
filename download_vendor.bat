@echo off
chcp 65001 >nul
title Download Vendor Assets - Offline Markdown Renderer
color 0B
cd /d "%~dp0"

set VENDOR=web\static\vendor
if not exist "%VENDOR%" mkdir "%VENDOR%"
if not exist "%VENDOR%\markdown-it" mkdir "%VENDOR%\markdown-it"

echo ============================================================
echo   Downloading offline Markdown renderer assets
echo ============================================================
echo.

REM === 1) markdown-it (UMD) ===================================
echo [1/3] Downloading markdown-it...
curl -L -o "%VENDOR%\markdown-it\markdown-it.min.js" ^
  "https://cdn.jsdelivr.net/npm/markdown-it@14.1.0/dist/markdown-it.min.js"
if errorlevel 1 goto :err

REM === 2) KaTeX (complete with fonts, auto-render) =============
echo.
echo [2/3] Downloading KaTeX zip (includes js + css + fonts + auto-render)...
if exist "%VENDOR%\katex" rmdir /s /q "%VENDOR%\katex"
curl -L -o "%VENDOR%\katex.zip" ^
  "https://github.com/KaTeX/KaTeX/releases/download/v0.16.11/katex.zip"
if errorlevel 1 goto :err

echo     Extracting KaTeX...
powershell -NoProfile -Command ^
  "Expand-Archive -Path '%VENDOR%\katex.zip' -DestinationPath '%VENDOR%\_katex_tmp' -Force"
if errorlevel 1 goto :err

move "%VENDOR%\_katex_tmp\katex" "%VENDOR%\katex" >nul
rmdir /s /q "%VENDOR%\_katex_tmp"
del "%VENDOR%\katex.zip"

echo     KaTeX files extracted:
dir /b "%VENDOR%\katex\katex.min.js" >nul 2>&1
if errorlevel 1 (
    echo     [ERROR] katex.min.js not found after extraction.
    goto :err
)
if not exist "%VENDOR%\katex\fonts" (
    echo     [ERROR] fonts folder not found after extraction.
    goto :err
)

REM === 3) Verify ==============================================
echo.
echo [3/3] Verifying files...
set OK=1
if not exist "%VENDOR%\markdown-it\markdown-it.min.js" set OK=0
if not exist "%VENDOR%\katex\katex.min.js"          set OK=0
if not exist "%VENDOR%\katex\katex.min.css"         set OK=0
if not exist "%VENDOR%\katex\contrib\auto-render.min.js" set OK=0
if not exist "%VENDOR%\katex\fonts\KaTeX_Main-Regular.woff2" set OK=0

if "%OK%"=="0" (
    echo     [ERROR] One or more files are missing.
    goto :err
)

echo.
echo ============================================================
echo   DONE. All vendor assets are in place:
echo       %VENDOR%\markdown-it\markdown-it.min.js
echo       %VENDOR%\katex\katex.min.js
echo       %VENDOR%\katex\katex.min.css
echo       %VENDOR%\katex\contrib\auto-render.min.js
echo       %VENDOR%\katex\fonts\  (all KaTeX fonts)
echo ============================================================
echo.
pause
exit /b 0

:err
echo.
echo [FAILED] See error above. Nothing else to do.
pause
exit /b 1