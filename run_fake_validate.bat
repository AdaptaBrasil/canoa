@echo off
rem cSpell:ignore nopdf
rem fake data_validate for Windows dev -- production runs run_validate.sh (real validator). Don't delete.
rem %5 = output folder, see run_validator.py's run_command
rem modes (validator_version tells them apart in user_data_files):
rem   0.0.0-fake   "tests": 1, with pdf  => validated = true
rem   0.0.0-fail   "tests": 0, with pdf  => validated = false, error 0
rem   0.0.0-nopdf  "tests": 1, no pdf    => validated = false, error 268
rem fake_report.pdf: a real one-page PDF (~700 bytes, submit.py rejects reports under 200),
rem copied with this batch to data_tunnel by check.py
copy /y "%~dp0fake_report.pdf" "%~5\data_report.pdf" > nul
echo ^<{"data_validate": {"version": "0.0.0-fake", "report": {"errors": 0, "warnings": 0, "tests": 1}}}^>
exit /b 0
