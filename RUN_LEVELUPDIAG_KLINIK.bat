@echo off
setlocal
set "PY=%~dp0..\Consolidation-2.9\Runtime\Scripts\python.exe"
if not exist "%PY%" (
 echo Runtime Klinik introuvable: %PY%
 exit /b 2
)
set "TARGET=%~1"
if "%TARGET%"=="" set "TARGET=%~dp0..\Consolidation-2.9\Klinik-2.9.1"
set "CAMPAIGN=%~2"
if "%CAMPAIGN%"=="" set "CAMPAIGN=release"
"%PY%" -B "%~dp0levelupdiag.py" --target "%TARGET%" run "%CAMPAIGN%"
exit /b %ERRORLEVEL%
