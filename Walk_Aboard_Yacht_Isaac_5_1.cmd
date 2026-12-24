@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "AQUAFIN_VIEW=YachtSaloonCam"
call "%~dp0Open_AquaFin_Isaac_5_1.cmd"
exit /b %errorlevel%
