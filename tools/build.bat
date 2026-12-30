@echo off
rem Builds one program in the Release configuration. usage: tools\build.bat <folder in methods> [jobs]
setlocal
set ROOT=%~dp0..
set PM_PACKAGES_ROOT=%ROOT%\packman
set JOBS=%2
if "%JOBS%"=="" set JOBS=8
cd /d "%ROOT%\methods\%1" || exit /b 1

rem Visual Studio 2022
set VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe
set QUERY=-version "[17.0,18.0)" -products * -property installationPath
for /f "usebackq delims=" %%i in (`call "%VSWHERE%" %QUERY%`) do set VS=%%i
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 2

rem Dependencies
if not exist external\packman\deps call "%CD%\setup.bat" || exit /b 3

rem Both photon mapping programs are built without CUDA: a helper that they do not use fails with CUDA 13.
set OPTIONS=
if "%1"=="ReSTIR-FG" set OPTIONS=-DCMAKE_CUDA_COMPILER=NOTFOUND
if "%1"=="Guided-ReSTIR-FG-Plus" set OPTIONS=-DCMAKE_CUDA_COMPILER=NOTFOUND
set CMAKE=tools\.packman\cmake\bin\cmake.exe
%CMAKE% --preset windows-ninja-msvc -DCMAKE_SYSTEM_VERSION=10.0.22621.0 %OPTIONS% || exit /b 4

rem -k 0: targets that are not needed (tests, samples) may fail without stopping the build
%CMAKE% --build build\windows-ninja-msvc --config Release -j %JOBS% -- -k 0 -w dupbuild=warn
set BIN=build\windows-ninja-msvc\bin\Release
if not exist %BIN%\Mogwai.exe exit /b 5

rem conditional-restir contains a C++ runtime older than the compiler; that of the system is used instead.
if "%1"=="conditional-restir" for %%f in (msvcp140.dll vcruntime140.dll) do (
    if exist %BIN%\%%f move /y %BIN%\%%f %BIN%\%%f.bundled >nul
)
echo BUILD_OK %1
