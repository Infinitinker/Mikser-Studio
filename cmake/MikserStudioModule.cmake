# Declares a module: mikserstudio_add_module(<module> SOURCES <files> [LIBRARIES <libraries>]
# [TESTS <files>]), called from src/<module>/CMakeLists.txt.
#
# It builds the module's library, mikserstudio-<module>, named MikserStudio::<Module> (core becomes
# MikserStudio::Core), from SOURCES in src/<module>/, linked to LIBRARIES. Its headers are included by
# their path from src/ ("core/Instance.h"). TESTS, in tests/<module>/, make the module's Catch2 test
# program, mikserstudio-<module>-tests, whose test cases ctest runs; the headers in tests/ are included
# by their path from tests/, the same way. The module's CMakeLists.txt may give that target more.

function(mikserstudio_add_module module)
    cmake_parse_arguments(PARSE_ARGV 1 arg "" "" "SOURCES;LIBRARIES;TESTS")
    string(SUBSTRING ${module} 0 1 first)
    string(SUBSTRING ${module} 1 -1 rest)
    string(TOUPPER ${first} first)
    set(library mikserstudio-${module})

    add_library(${library} STATIC ${arg_SOURCES})
    add_library(MikserStudio::${first}${rest} ALIAS ${library})
    target_include_directories(${library} PUBLIC "${PROJECT_SOURCE_DIR}/src")
    target_link_libraries(${library} PUBLIC ${arg_LIBRARIES})
    mikserstudio_target_options(${library})

    if(arg_TESTS)
        list(TRANSFORM arg_TESTS PREPEND "${PROJECT_SOURCE_DIR}/tests/${module}/")
        add_executable(${library}-tests ${arg_TESTS})
        target_include_directories(${library}-tests PRIVATE "${PROJECT_SOURCE_DIR}/tests")
        target_link_libraries(${library}-tests PRIVATE ${library} Catch2::Catch2WithMain)
        mikserstudio_target_options(${library}-tests)
        catch_discover_tests(${library}-tests)
    endif()
endfunction()
