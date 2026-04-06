@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\2019\Community\VC\Auxiliary\Build\vcvars64.bat"
cd /d C:\Users\Asus\Desktop\project\QuantEdge\engine
rd /s /q build
mkdir build
cmake -S . -B build -G "Visual Studio 16 2019" -A x64 -DPYTHON_EXECUTABLE="C:\Users\Asus\Desktop\project\QuantEdge\.venv\Scripts\python.exe" -Dpybind11_DIR="C:\Users\Asus\Desktop\project\QuantEdge\.venv\Lib\site-packages\pybind11\share\cmake\pybind11" -DTALIB_INCLUDE="C:\ta-lib\c\include" -DTALIB_LIB="C:\ta-lib\c\lib\ta_libc_cdr.lib"
cmake --build build --config Release
copy /Y build\Release\quantedge_engine*.pyd ..\
copy /Y build\Release\quantedge_engine*.pyd ..\.venv\Lib\site-packages\
