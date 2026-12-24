@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem Start in the arrival hall. Pause while light samples accumulate.
set "AQUAFIN_PATH_TRACED=1"
if not defined AQUAFIN_VIEW set "AQUAFIN_VIEW=HotelLobbyCam"
call "%~dp0Open_AquaFin_Isaac_5_1.cmd"
exit /b %errorlevel%

