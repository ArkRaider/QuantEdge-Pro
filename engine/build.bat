@echo off
set "VSWHERE=C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe"
for /f "usebackq tokens=*" %%i in (`"%VSWHERE%" -latest -property installationPath`) do set "VS_PATH=%%i"

if "%VS_PATH%"=="" (
    echo Visual Studio 2019 not found via vswhere.
    REM Fallback to standard 2019 Community path
    set "VS_PATH=C:\Program Files (x86)\Microsoft Visual Studio\2019\Community"
)

call "%VS_PATH%\VC\Auxiliary\Build\vcvars64.bat"

cd /d C:\Users\Asus\Desktop\project\QuantEdge\engine
rd /s /q build
mkdir build

cmake -S . -B build -G "Visual Studio 16 2019" -A x64 -DPYTHON_EXECUTABLE="C:\Users\Asus\Desktop\project\QuantEdge\.venv\Scripts\python.exe" -DPython_EXECUTABLE="C:\Users\Asus\Desktop\project\QuantEdge\.venv\Scripts\python.exe" -Dpybind11_DIR="C:\Users\Asus\Desktop\project\QuantEdge\.venv\Lib\site-packages\pybind11\share\cmake\pybind11" -DTALIB_INCLUDE="C:\ta-lib\c\include" -DTALIB_LIB="C:\ta-lib\c\lib\ta_libc_cdr.lib"
if errorlevel 1 exit /b 1

cmake --build build --config Release
if errorlevel 1 exit /b 1

copy /Y build\Release\quantedge_engine*.pyd ..\
echo BUILDSUCCESS
