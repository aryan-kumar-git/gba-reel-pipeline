#!/bin/zsh
# Run a .jsx in After Effects and wait for it. Usage: run_ae.sh /abs/script.jsx
# Set AE_APP if your version differs, e.g. AE_APP="Adobe After Effects 2026".
AE_APP="${AE_APP:-Adobe After Effects 2027}"
osascript -e "with timeout of 1800 seconds" -e "tell application \"$AE_APP\" to DoScriptFile \"$1\"" -e "end timeout"
