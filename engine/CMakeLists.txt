cmake_minimum_required(VERSION 3.18)
project(quantedge_engine)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(MSVC)
    set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
    add_compile_options(/O2 /MT)
else()
    add_compile_options(-O3 -march=native)
endif()

# pybind11 -- install via: pip install pybind11
find_package(pybind11 REQUIRED)

# TA-Lib -- install via system package or source build
find_library(TALIB_LIB ta_lib REQUIRED)
find_path(TALIB_INCLUDE ta-lib/ta_libc.h REQUIRED)

pybind11_add_module(quantedge_engine
    src/indicators.cpp
    src/signals.cpp
    src/backtester.cpp
    src/bindings.cpp
)

target_include_directories(quantedge_engine PRIVATE
    include/
    ${TALIB_INCLUDE}
)

target_link_libraries(quantedge_engine PRIVATE ${TALIB_LIB})
