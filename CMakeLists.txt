# Mikser Studio's build: each module in src/ is a library with its Catch2 test program in tests/, and
# src/app/ builds the program mikser-studio. docs/development.md gives the presets and the commands.
cmake_minimum_required(VERSION 4.2)
project(MikserStudio
    VERSION 0.0.0
    DESCRIPTION "A multimedia studio you share with AI agents. Create and edit video, sound, images and more, with the AI services you choose, local or online."
    LANGUAGES CXX)

# Mikser Studio builds with free compilers only.
if(NOT CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
    message(FATAL_ERROR
        "Mikser Studio builds with GCC or Clang, and the C++ compiler is ${CMAKE_CXX_COMPILER_ID}. "
        "On Windows, configure from MSYS2's UCRT64 environment, as docs/development.md describes.")
endif()

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
# The code uses no C++ modules; scanning for them adds GCC flags that clang-tidy rejects.
set(CMAKE_CXX_SCAN_FOR_MODULES OFF)

list(APPEND CMAKE_MODULE_PATH "${PROJECT_SOURCE_DIR}/cmake")
include(MikserStudioCompilerOptions)
include(MikserStudioModule)

# Only the release's build sets it: it makes the installed app, Mikser Studio, instead of Mikser Studio Dev.
option(MIKSERSTUDIO_INSTALLED_APP "Build the installed app, which only the release build does" OFF)

# Both come from the system's packages, MSYS2's on Windows and Ubuntu's on Linux, so each has one version.
find_package(Qt6 6.10 REQUIRED COMPONENTS Core)
find_package(Catch2 3.7 REQUIRED)
include(Catch)

enable_testing()

add_subdirectory(src/core)
add_subdirectory(src/platform)
add_subdirectory(src/app)
