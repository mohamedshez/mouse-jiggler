#!/bin/sh
# Build the macOS app into dist/MouseJiggler.app
# Run this on a Mac from the repository folder.
set -e
python3 -m pip install -r requirements-build.txt
python3 -m PyInstaller --noconfirm --clean --windowed --name MouseJiggler \
  --icon assets/mouse-icon.ico --add-data "assets:assets" \
  --osx-bundle-identifier com.mohamedshez.mousejiggler main.py
echo
echo "Built dist/MouseJiggler.app"
