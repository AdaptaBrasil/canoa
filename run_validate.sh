#!/bin/bash
# Translated by Copilot 2024.06.27 from run_validate.bat (mgd)
#   and again in 2024.07.29
#   mgd 2024-07-27 v2 (param1: data_validate folder)
#   mgd 2025-11-24 v3 (call a pip package)
#   2026-12-01 v3.1 exit code of data_validate returned to Canoa; stop if the folder or venv is missing
# Equipe da Canoa -- 2024
#
# /!\ Keep synced with run_validate.bat
# ----------------------------------
# Change to the data_validate folder
cd "$1" || { echo "data_validate folder [$1] not found." >&2; exit 1; }
shift
echo "Activating data_validate environment in Linux..."
source .venv/bin/activate || { echo "Virtual environment not found." >&2; exit 1; }
echo "Running data_validate..."
canoa-data-validate "$@"
exit_code=$?  # data_validate's own, before deactivate/echo overwrite $?
echo "Deactivating data_validate environment..."
deactivate
echo "Returning to Canoa with code [$exit_code]."
exit $exit_code
# eof
