@echo off
rem Papyrus reader for Windows 10 and 11: double-click, choose the sites.tsv you downloaded from the Papyrus Explorer, and wait.
rem It installs everything in %LOCALAPPDATA%\PapyrusReader. To uninstall, delete that folder.
setlocal
title Papyrus reader
set "APP=%LOCALAPPDATA%\PapyrusReader"
set "UV_PYTHON_INSTALL_DIR=%APP%\python"
set "UV_CACHE_DIR=%APP%\cache"
set "PYTHONUTF8=1"
set "SITES=%~f1"
if "%~1"=="" for /f "usebackq delims=" %%F in (`powershell -NoProfile -STA -Command "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Add-Type -AssemblyName System.Windows.Forms; $d=New-Object Windows.Forms.OpenFileDialog; $d.Title='Choose your sites.tsv'; $d.Filter='Sites (*.tsv)|*.tsv'; if($d.ShowDialog() -eq 'OK'){$d.FileName}"`) do set "SITES=%%F"
if not exist "%SITES%" echo No sites.tsv was chosen.& goto end
for %%F in ("%SITES%") do set "OUT=%%~dpFpapyrus_results"
if not exist "%APP%" mkdir "%APP%"
cd /d "%APP%"

if exist installed.txt goto run
echo Installing. Only the first time; it downloads from 1 to 4 GB...
curl.exe -fL --retry 3 -o uv.zip https://github.com/astral-sh/uv/releases/download/0.11.32/uv-x86_64-pc-windows-msvc.zip || goto failed
"%SystemRoot%\System32\tar.exe" -xf uv.zip || goto failed
uv.exe venv --clear --seed --python 3.12 env || goto failed
uv.exe pip install --python env --torch-backend=auto torch torchvision numpy pillow || goto failed
echo done> installed.txt

:run
curl.exe -fsSL --retry 3 -o read_sites.new https://raw.githubusercontent.com/miguelvb/vesuvius-sheet-neighbours/main/explorer_reader/read_sites.py && move /y read_sites.new read_sites.py >nul
if not exist read_sites.py goto failed
env\Scripts\python.exe -u read_sites.py "%SITES%" --out "%OUT%" --save-sheets "%OUT%\sheets" --work reader_files %READ_OPTIONS%
if errorlevel 1 goto failed
echo.
echo Your pictures are in %OUT%
if not defined NO_PAUSE start "" "%OUT%"
goto end

:failed
echo.
echo It did not finish. Open this file again to go on where it stopped. If it fails again, copy the text above to
echo https://github.com/miguelvb/vesuvius-sheet-neighbours/issues
if defined NO_PAUSE exit /b 1
:end
if not defined NO_PAUSE pause
