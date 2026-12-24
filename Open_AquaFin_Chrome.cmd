@echo off
setlocal EnableExtensions DisableDelayedExpansion
if not exist "%~dp0index.html" (
  echo AquaFin needs index.html in the same folder as this launcher.
  pause
  exit /b 1
)
for %%G in ("%ProgramFiles%\Google\Chrome\Application\chrome.exe" "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe") do (
  if exist "%%~G" (
    start "" "%%~G" "%~dp0index.html"
    exit /b 0
  )
)
start "" "%~dp0index.html"
