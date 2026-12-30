@echo off
rem Builds dn.dll (OptiX 8.0 temporal denoiser and a port of Falcor's SVGF pass). Requires the CUDA Toolkit.
setlocal
cd /d %~dp0
set VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe
set QUERY=-version "[17.0,18.0)" -products * -property installationPath
for /f "usebackq delims=" %%i in (`call "%VSWHERE%" %QUERY%`) do set VS=%%i
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1

set INCLUDE_OPTIX=..\..\external\optix-dev\include
"%CUDA_PATH%\bin\nvcc.exe" -O2 -std=c++17 -shared -o dn.dll dn.cu -I"%INCLUDE_OPTIX%" -ladvapi32
echo EXIT %ERRORLEVEL%
