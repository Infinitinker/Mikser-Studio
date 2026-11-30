# The warnings and sanitizers of Mikser Studio's own targets, the one place that gives them:
# mikserstudio_target_options(<target>) on each target of ours. Third-party code never gets them.

option(MIKSERSTUDIO_WARNINGS_AS_ERRORS "Make the compiler's warnings in Mikser Studio's own code errors" OFF)
set(MIKSERSTUDIO_SANITIZERS "" CACHE STRING "The sanitizers to build with, such as address;undefined")

# Each warning works in both GCC and Clang, since clang-tidy reads the same flags as Clang and fails on
# one it does not know. Left out: GCC's -Wuseless-cast, -Wlogical-op, -Wduplicated-cond and
# -Wduplicated-branches, which Clang does not know; and -Weffc++, whose rules predate C++11 and fight
# Qt's idioms.
function(mikserstudio_target_options target)
    target_compile_options(${target} PRIVATE
        -Wall -Wextra -Wpedantic -Wshadow -Wnon-virtual-dtor -Woverloaded-virtual -Wold-style-cast
        -Wcast-align -Wcast-qual -Wconversion -Wsign-conversion -Wnull-dereference -Wimplicit-fallthrough
        -Wformat=2 -Wundef -Wdouble-promotion)
    if(MIKSERSTUDIO_WARNINGS_AS_ERRORS)
        target_compile_options(${target} PRIVATE -Werror)
    endif()
    # Without -fno-sanitize-recover=all, UndefinedBehaviorSanitizer only prints, and the test passes.
    if(MIKSERSTUDIO_SANITIZERS)
        list(JOIN MIKSERSTUDIO_SANITIZERS "," sanitizers)
        set(flags -fsanitize=${sanitizers} -fno-sanitize-recover=all -fno-omit-frame-pointer)
        target_compile_options(${target} PRIVATE ${flags})
        target_link_options(${target} PRIVATE ${flags})
    endif()
endfunction()
