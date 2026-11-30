# app: the program mikser-studio, a window program on Windows in every build, debug too, so a start from
# the desktop opens no console (docs/architecture.md, "Processes").
qt_add_executable(mikser-studio WIN32 main.cpp)
target_link_libraries(mikser-studio PRIVATE MikserStudio::Core MikserStudio::Platform)
mikserstudio_target_options(mikser-studio)

# The program's tests start it with pipes for its streams, as an MCP client does.
add_executable(mikserstudio-app-tests "${PROJECT_SOURCE_DIR}/tests/app/ProgramTests.cpp")
target_link_libraries(mikserstudio-app-tests PRIVATE Qt6::Core Catch2::Catch2WithMain)
target_compile_definitions(mikserstudio-app-tests PRIVATE MIKSER_STUDIO="$<TARGET_FILE:mikser-studio>")
mikserstudio_target_options(mikserstudio-app-tests)
add_dependencies(mikserstudio-app-tests mikser-studio)
catch_discover_tests(mikserstudio-app-tests)
