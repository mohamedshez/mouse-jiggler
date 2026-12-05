#!/usr/bin/env zsh

SCRIPT_DIR=$(cd -- "$(dirname -- "$0")" && pwd)
python3 "$SCRIPT_DIR/main.py"
echo "Mouse jiggler started. Press Ctrl+C to stop."
