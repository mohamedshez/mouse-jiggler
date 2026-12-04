@echo off
rem Build the Windows app into dist\MouseJiggler\MouseJiggler.exe
rem Run this on Windows from the repository folder.
python -m pip install -r requirements-build.txt || exit /b 1
python -m PyInstaller --noconfirm --clean --windowed --name MouseJiggler ^
  --icon assets\mouse-icon.ico --add-data "assets;assets" main.py || exit /b 1
echo.
echo Built dist\MouseJiggler\MouseJiggler.exe
