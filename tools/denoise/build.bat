@echo off
rem Builds dn.dll (OptiX 8.0 temporal denoiser and a port of Falcor's SVGF pass). Requires the CUDA Toolkit.
for /f "usebackq delims=" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -version [17.0^,18.0^) -products * -property installationPath`) do set VS=%%i
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
cd /d %~dp0
"%CUDA_PATH%\bin\nvcc.exe" -O2 -std=c++17 -shared -o dn.dll dn.cu -I"..\..\external\optix-dev\include" -ladvapi32
echo EXIT %ERRORLEVEL%
