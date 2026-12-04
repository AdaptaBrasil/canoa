#!/bin/bash
# cSpell:ignore nopdf
# fake data_validate for dev without the validator -- the real one is run_validate.sh. Don't delete.
# /!\ Keep synced with run_fake_validate.bat
# $5 = output folder, see run_validator.py's run_command
# modes (validator_version tells them apart in user_data_files):
#   0.0.0-fake   "tests": 1, with pdf  => validated = true
#   0.0.0-fail   "tests": 0, with pdf  => validated = false, error 0
#   0.0.0-nopdf  "tests": 1, no pdf    => validated = false, error 268
# fake_report.pdf: a real one-page PDF (~700 bytes, submit.py rejects reports under 200),
# copied with this script to data_tunnel by check.py
cp "$(dirname "$0")/fake_report.pdf" "$5/data_report.pdf"
echo '<{"data_validate": {"version": "0.0.0-fake", "report": {"errors": 0, "warnings": 0, "tests": 1}}}>'
exit 0
# eof
