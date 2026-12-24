@echo off
setlocal EnableExtensions DisableDelayedExpansion
title AquaFin-USD - NVIDIA Isaac Sim 5.1
rem Override ISAAC_SIM_51 if the standalone distribution has moved.
if not defined ISAAC_SIM_51 set "ISAAC_SIM_51=C:\Omniverse\isaac-sim-standalone-5.1.0-windows-x86_64"
set "KIT=%ISAAC_SIM_51%\kit\kit.exe"
set "APP=%ISAAC_SIM_51%\apps\isaacsim.exp.full.kit"
if not exist "%KIT%" goto :noKit
if not exist "%APP%" goto :noKit
if not exist "%~dp0Dubai_Waterfront_Resort_Twin.usda" if not exist "%~dp0Dubai_Waterfront_Resort_Twin.usdz" goto :noStage
if not exist "%~dp0generate_waterfront_isaac_sim.py" goto :noStage

rem Only this process and its children use these settings.
set "AF=%~dp0.isaac51"
set "TEMP=%AF%\temp"
set "TMP=%TEMP%"
if not exist "%TEMP%\" mkdir "%TEMP%"
if not exist "%AF%\session\" mkdir "%AF%\session"
if not exist "%TEMP%\" goto :noFolder
if not exist "%AF%\session\" goto :noFolder
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONNOUSERSITE=1"
set "CUDA_CACHE_PATH=%AF%\cuda"
set "WARP_CACHE_PATH=%AF%\warp"
set "TORCH_HOME=%AF%\torch"
set "MPLCONFIGDIR=%AF%\mpl"
set "XDG_CACHE_HOME=%AF%\cache"
set "NUMBA_CACHE_DIR=%AF%\numba"
set "AQUAFIN_OPEN_ISAAC51=1"
echo Opening the saved AquaFin resort in Isaac Sim 5.1...
start "AquaFin-USD" /D "%~dp0" "%KIT%" "%APP%" ^
    --portable-root "%AF%\islandview" --/app/settings/persistent=false ^
    --/app/asyncRendering=false --/app/renderer/waitIdle=true ^
    --/app/runLoops/main/rateLimitEnabled=true --/app/runLoops/main/rateLimitFrequency=60 ^
    --/app/extensions/registryEnabled=false --/app/useFabricSceneDelegate=false ^
    --/renderer/multiGpu/enabled=false --/app/vulkan=false ^
    --exec "%~dp0generate_waterfront_isaac_sim.py"
if errorlevel 1 goto :failed
exit /b 0

:noKit
echo Isaac Sim 5.1 was not found at "%ISAAC_SIM_51%".
echo Set ISAAC_SIM_51 to the folder containing kit and apps.
goto :failed
:noStage
echo Keep this launcher beside generate_waterfront_isaac_sim.py and the AquaFin USDA or USDZ.
goto :failed
:noFolder
echo Cannot create the local runtime folder "%AF%".
:failed
pause
exit /b 1
