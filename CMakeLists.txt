cmake_minimum_required(VERSION 3.16)
project(Shisima LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(raylib QUIET)
if(NOT raylib_FOUND)
    find_path(RAYLIB_INCLUDE_DIR raylib.h)
    find_library(RAYLIB_LIBRARY raylib)
    if(RAYLIB_INCLUDE_DIR AND RAYLIB_LIBRARY)
        set(raylib_FOUND TRUE)
        add_library(raylib UNKNOWN IMPORTED)
        set_target_properties(raylib PROPERTIES IMPORTED_LOCATION "${RAYLIB_LIBRARY}")
        target_include_directories(raylib INTERFACE "${RAYLIB_INCLUDE_DIR}")
    endif()
endif()

set(SHISIMA_SOURCES
    src/main.cpp
    src/game.cpp
    src/board.cpp
    src/ai.cpp
    src/assets.cpp
    src/ui.cpp
)
if(WIN32)
    list(APPEND SHISIMA_SOURCES assets/shisima.rc)
endif()

add_executable(shisima ${SHISIMA_SOURCES})

target_include_directories(shisima PRIVATE src)

if(raylib_FOUND)
    target_link_libraries(shisima PRIVATE raylib)
else()
    message(FATAL_ERROR "raylib not found")
endif()

if(WIN32)
    target_link_libraries(shisima PRIVATE winmm gdi32 opengl32)
endif()
