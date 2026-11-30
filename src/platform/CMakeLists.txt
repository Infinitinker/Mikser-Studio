# platform: the code that differs by system, behind small interfaces. So far it holds the standard
# streams.
mikserstudio_add_module(platform
    SOURCES StandardStreams.cpp
    TESTS StandardStreamsTests.cpp)

# The tests start stream-writer with pipes for its streams, as an MCP client starts the program. On
# Windows it is a window program, as mikser-studio is.
add_executable(stream-writer WIN32 "${PROJECT_SOURCE_DIR}/tests/platform/stream-writer/main.cpp")
target_include_directories(stream-writer PRIVATE "${PROJECT_SOURCE_DIR}/tests")
target_link_libraries(stream-writer PRIVATE MikserStudio::Platform)
mikserstudio_target_options(stream-writer)
target_link_libraries(mikserstudio-platform-tests PRIVATE Qt6::Core)
target_compile_definitions(mikserstudio-platform-tests PRIVATE STREAM_WRITER="$<TARGET_FILE:stream-writer>")
add_dependencies(mikserstudio-platform-tests stream-writer)
