@echo off
setlocal EnableExtensions DisableDelayedExpansion
title Signature Model Yacht - NVIDIA Isaac Sim 5.1
rem Override ISAAC_SIM_51 if the standalone distribution has moved.
if not defined ISAAC_SIM_51 set "ISAAC_SIM_51=C:\Omniverse\isaac-sim-standalone-5.1.0-windows-x86_64"
set "KIT=%ISAAC_SIM_51%\kit\kit.exe"
set "APP=%ISAAC_SIM_51%\apps\isaacsim.exp.full.kit"
if not exist "%KIT%" goto :noKit
if not exist "%APP%" goto :noKit
if not exist "%~dp0Signature_Model_Yacht_Dubai.usdc" goto :noStage
if not exist "%~dp0signature\show.py" goto :noStage
if not exist "%~dp0Materials\SignatureSky.hdr" goto :noStage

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
echo Opening the Signature Model Yacht and Dubai ride in Isaac Sim 5.1...
start "AquaFin-USD" /D "%~dp0" "%KIT%" "%APP%" ^
    --portable-root "%AF%\voyage" --/app/settings/persistent=false ^
    --/app/player/useFixedTimeStepping=false --/app/player/playEveryFrame=false --/app/player/minFrameRate=8 --/app/asyncRendering=false --/app/renderer/waitIdle=false --/app/hydraEngine/waitIdle=false ^
    --/app/runLoops/main/rateLimitUseBusyLoop=true --/app/runLoops/present/rateLimitEnabled=false ^
    --/app/runLoops/rendering_0/rateLimitEnabled=false --/app/runLoops/rendering_1/rateLimitEnabled=false ^
    --/app/runLoops/main/rateLimitEnabled=true --/app/runLoops/main/rateLimitFrequency=60 ^
    --/app/extensions/registryEnabled=false --/app/useFabricSceneDelegate=false ^
    --/renderer/multiGpu/enabled=false --/app/vulkan=false ^
    --exec "%~dp0signature\show.py"
if errorlevel 1 goto :failed
exit /b 0

:noKit
echo Isaac Sim 5.1 was not found at "%ISAAC_SIM_51%".
echo Set ISAAC_SIM_51 to the folder containing kit and apps.
goto :failed
:noStage
echo Keep this launcher beside Signature_Model_Yacht_Dubai.usdc and the signature and Materials folders.
goto :failed
:noFolder
echo Cannot create the local runtime folder "%AF%".
:failed
pause
exit /b 1
