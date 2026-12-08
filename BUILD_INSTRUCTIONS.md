# Build Instructions — Tamil Lyrics PPT Maker (Windows 10 / 11)

## Option 1: One-Click Local Build on Windows
1. Extract `Tamil_Lyrics_PPT_Maker.zip` to a folder on your Windows 10/11 PC (e.g., `C:\TamilLyricsPPTMaker`).
2. Ensure **Python 3.10 or 3.11** is installed (check "Add Python to PATH" during setup).
3. Double-click **`build_windows.bat`**.
   - It automatically creates a virtual environment, installs all dependencies (`PySide6`, `python-pptx`, `fastapi`, `uvicorn`, `websockets`, `qrcode`, `Pillow`, `pyinstaller`), runs the full `pytest` verification suite, and packages **`dist\TamilLyricsPPTMaker\TamilLyricsPPTMaker.exe`**.
4. *(Optional)* Install **Inno Setup 6** (free from `jrsoftware.org`) and re-run `build_windows.bat` (or run `ISCC.exe installer.iss`) to generate the complete Windows installer:
   - **`dist_installer\TamilLyricsPPTMaker_Setup.exe`** (includes Desktop Shortcut, Start Menu icon, `.tlppt` project file association, and uninstaller).

## Option 2: Automated Cloud Build via GitHub Actions (No Local Python Needed)
1. Push the extracted folder to any GitHub repository.
2. Open the **Actions** tab and run **Build Windows EXE & Installer**.
3. Download both ready-to-run artifacts:
   - `TamilLyricsPPTMaker-Portable-Windows` (`TamilLyricsPPTMaker.exe` + all bundled DLLs)
   - `TamilLyricsPPTMaker-Setup-Installer` (`TamilLyricsPPTMaker_Setup.exe`)

## Running Directly from Source (Development)
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Notes on Custom Fonts
- To bundle `Bamini.ttf` or custom Tamil fonts inside the EXE, copy the `.ttf`/`.otf` files into `assets/fonts/` before running `build_windows.bat`.
- Users can also import any `.ttf` or `.otf` font at runtime via **Slide Designer → + Font** or **Settings → Import Custom TTF / OTF Font**.
