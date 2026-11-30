# core: commands, events, jobs and agreement, the instance, the data folder and the logger, on Qt Core.
# So far it holds the instance.
mikserstudio_add_module(core
    SOURCES Instance.cpp
    LIBRARIES Qt6::Core
    TESTS InstanceTests.cpp)

# The build's own answer to "is this a release build", as 0 or 1; the tests check the constant against it.
set(installed_app MIKSERSTUDIO_INSTALLED_APP=$<BOOL:${MIKSERSTUDIO_INSTALLED_APP}>)
target_compile_definitions(mikserstudio-core PRIVATE ${installed_app})
target_compile_definitions(mikserstudio-core-tests PRIVATE ${installed_app})
