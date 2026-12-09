#!/bin/bash
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo 'Install Python 3.11 or later from https://www.python.org/downloads/ first.'
  read -r -p 'Press Enter to close...'; exit 1
fi
python3 start_fixlanka.py
code=$?
if [ "$code" -ne 0 ]; then read -r -p 'Press Enter to close...'; fi
exit "$code"
