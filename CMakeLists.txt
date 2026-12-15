cmake_minimum_required(VERSION 3.16)
project(focus_dynamics VERSION 0.1.0 LANGUAGES CXX)
add_library(focus INTERFACE)
target_include_directories(focus INTERFACE include)
target_compile_features(focus INTERFACE cxx_std_17)
enable_testing()
add_executable(focus_test tests/dynamics.cpp)
target_link_libraries(focus_test PRIVATE focus)
add_test(NAME focus_test COMMAND focus_test)


add_executable(focus_render tools/render.cpp)
target_link_libraries(focus_render PRIVATE focus)
