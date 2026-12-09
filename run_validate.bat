@echo off
rem Windows caller of data_validate -- /!\ keep synced with run_validate.sh. Don't delete.
rem %1 = data_validate folder, the rest are named arguments, see run_validator.py's run_command
rem
rem Needs %1\.venv with the `canoa-data-validate` pip package (pip install -e . in the clone).
rem For Windows dev without data_validate use run_fake_validate.bat (ValidateProcessConfig.USE_FAKE_VALIDATOR).
setlocal
rem goto instead of ( ) blocks: a folder like "Program Files (x86)" would break a block
if not exist "%~1\" goto no_folder
set "DV_EXE=%~1\.venv\Scripts\canoa-data-validate.exe"
if not exist "%DV_EXE%" goto no_exe

rem pass %2..%n untouched: cut %1 off the raw command line (cmd has no "$@").
rem No per-argument parsing here: Python quotes the args as "\"name\"", which cmd can't tokenize,
rem but canoa-data-validate.exe (C runtime rules) reads them back right.
set "DV_ARGS=%*"
call set "DV_ARGS=%%DV_ARGS:*%1=%%"
rem run from the data_validate folder, as run_validate.sh does (it writes .config/store.locale in the cwd)
cd /d "%~1"
set "PYTHONIOENCODING=utf-8"
"%DV_EXE%" %DV_ARGS%
exit /b %ERRORLEVEL%

:no_folder
echo data_validate folder [%~1] not found. 1>&2
exit /b 1

:no_exe
echo canoa-data-validate not found in [%~1\.venv], install it there or use the fake validator. 1>&2
exit /b 1
