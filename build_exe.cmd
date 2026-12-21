@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" python -m venv .venv
"%PY%" -m pip install -r requirements-build.txt || exit /b 1
"%PY%" -c "import platform,sys; sys.exit(platform.machine().upper() != 'AMD64' or sys.maxsize < 2**32)" || exit /b 1
"%PY%" -m unittest discover -v || exit /b 1
"%PY%" -m PyInstaller --noconfirm --clean --windowed --icon "%CD%\src\assets\icon.ico" --add-data "%CD%\src\assets\icon.ico;assets" --onefile --distpath dist --noupx --log-level WARN --name "My Typing Text" --paths "%CD%" --specpath build src\main.py || exit /b 1
echo Build selesai: dist\My Typing Text.exe
