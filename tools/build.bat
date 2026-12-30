@echo off
rem usage: tools\build.bat <name of the folder in methods> [jobs]
rem Fetches the dependencies, configures with Ninja and MSVC, and builds the Release configuration.
setlocal
set ROOT=%~dp0..
set PM_PACKAGES_ROOT=%ROOT%\packman
set J=%2
if "%J%"=="" set J=8
cd /d "%ROOT%\methods\%1" || exit /b 1
for /f "usebackq delims=" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -version [17.0^,18.0^) -products * -property installationPath`) do set VS=%%i
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 2
if not exist external\packman\deps call "%CD%\setup.bat" || exit /b 3
rem The photon mapping programs are configured without CUDA: a helper that the renderers do not use is incompatible with CUDA 13.
set X=
if "%1"=="ReSTIR-FG" set X=-DCMAKE_CUDA_COMPILER=NOTFOUND
if "%1"=="Guided-ReSTIR-FG-Plus" set X=-DCMAKE_CUDA_COMPILER=NOTFOUND
set CM=tools\.packman\cmake\bin\cmake.exe
%CM% --preset windows-ninja-msvc -DCMAKE_SYSTEM_VERSION=10.0.22621.0 %X% || exit /b 4
rem -k 0: targets that are not needed (tests, samples) may fail without stopping the build
%CM% --build build\windows-ninja-msvc --config Release -j %J% -- -k 0 -w dupbuild=warn
set B=build\windows-ninja-msvc\bin\Release
if not exist %B%\Mogwai.exe exit /b 5
rem This prototype ships a C++ runtime older than the compiler; the runtime of the system is used instead.
if "%1"=="conditional-restir" for %%f in (msvcp140.dll vcruntime140.dll) do if exist %B%\%%f move /y %B%\%%f %B%\%%f.bundled >nul
echo BUILD_OK %1
