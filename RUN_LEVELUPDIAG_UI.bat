@echo off
setlocal
set "PY=%~dp0..\Consolidation-2.9\Runtime\Scripts\pythonw.exe"
if not exist "%PY%" (
 echo Runtime Pythonw Klinik introuvable: %PY%
 exit /b 2
)
start "LevelUpDiag-Klinik" "%PY%" "%~dp0LevelUpDiag-Klinik.pyw"
