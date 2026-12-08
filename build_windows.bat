@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo   Tamil Lyrics PPT Maker - Windows EXE & Installer Builder
echo ============================================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.10+ is not installed or not in PATH.
    echo Download Python from https://www.python.org/downloads/windows/
    pause
    exit /b 1
)

echo [1/4] Creating isolated build virtual environment...
if not exist ".build_venv" (
    python -m venv .build_venv
)
call .build_venv\Scripts\activate.bat

echo [2/4] Installing required dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Dependency installation failed.
    pause
    exit /b 1
)

echo [3/4] Running automated test suite...
set QT_QPA_PLATFORM=offscreen
pytest -v
if errorlevel 1 (
    echo [ERROR] Tests failed. Fix errors before packaging.
    pause
    exit /b 1
)

echo [4/4] Packaging TamilLyricsPPTMaker.exe with PyInstaller...
pyinstaller --clean --noconfirm TamilLyricsPPTMaker.spec
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed.
    pause
    exit /b 1
)

echo.
echo [SUCCESS] Windows executable built at:
echo   dist\TamilLyricsPPTMaker\TamilLyricsPPTMaker.exe
echo.

REM Build Windows Installer if Inno Setup is installed
set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if exist "%ISCC%" (
    echo [BONUS] Inno Setup detected! Building Windows Installer...
    "%ISCC%" installer.iss
    echo [SUCCESS] Installer built in: dist_installer\TamilLyricsPPTMaker_Setup.exe
) else (
    echo [INFO] To build a Windows Setup Installer (.exe with Desktop Shortcut),
    echo        install Inno Setup 6 (https://jrsoftware.org/isinfo.php) and run:
    echo        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
)

echo.
pause
