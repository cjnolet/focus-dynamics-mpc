cmake_minimum_required(VERSION 3.16)
project(focus_dynamics VERSION 0.4.2 LANGUAGES CXX)
add_library(focus INTERFACE)
target_include_directories(focus INTERFACE include)
target_compile_features(focus INTERFACE cxx_std_17)
enable_testing()
add_executable(focus_render tools/render.cpp)
target_link_libraries(focus_render PRIVATE focus)
add_executable(focus_test tests/dynamics.cpp)
target_link_libraries(focus_test PRIVATE focus)
add_test(NAME focus_test COMMAND focus_test)
add_executable(focus_gain_clock_test tests/gain_clock_observed.cpp)
target_link_libraries(focus_gain_clock_test PRIVATE focus)
add_test(NAME focus_gain_clock_test COMMAND focus_gain_clock_test)
add_executable(focus_measured_dynamics_test tests/measured_reference_dynamics.cpp)
target_link_libraries(focus_measured_dynamics_test PRIVATE focus)
add_test(NAME focus_measured_dynamics_test COMMAND focus_measured_dynamics_test)
add_executable(focus_routing_observed_test tests/routing_observed.cpp)
target_link_libraries(focus_routing_observed_test PRIVATE focus)
add_test(NAME focus_routing_observed_test COMMAND focus_routing_observed_test)

set(FOCUS_MPC_SDK_DIR "" CACHE PATH "Optional MPC Plugin SDK checkout for adapter parity tests")
if(FOCUS_MPC_SDK_DIR)
  add_executable(focus_mpc_test tests/mpc_adapter.cpp)
  target_include_directories(focus_mpc_test PRIVATE "${FOCUS_MPC_SDK_DIR}/framework")
  target_link_libraries(focus_mpc_test PRIVATE focus ${CMAKE_DL_LIBS})
  add_test(NAME focus_mpc_test COMMAND focus_mpc_test)
  if(UNIX)
    add_executable(focus_native_automation tools/verify_native_automation.cpp)
    target_include_directories(focus_native_automation PRIVATE "${FOCUS_MPC_SDK_DIR}/framework")
    target_link_libraries(focus_native_automation PRIVATE focus ${CMAKE_DL_LIBS})
  endif()
endif()

option(FOCUS_BUILD_AUTOMATION_TOOLS "Build the core library for offline wrapper automation verification" OFF)
if(FOCUS_BUILD_AUTOMATION_TOOLS)
  add_library(focus_automation_core SHARED tools/core_stream.cpp)
  target_link_libraries(focus_automation_core PRIVATE focus)
endif()

option(FOCUS_BUILD_PLUGIN "Build the desktop VST3 with IDX-compatible audio controls" OFF)
set(FOCUS_JUCE_SOURCE_DIR "" CACHE PATH "Path to a JUCE 8 checkout")
if(FOCUS_BUILD_PLUGIN)
  enable_language(C)
  if(NOT FOCUS_JUCE_SOURCE_DIR)
    message(FATAL_ERROR "Set FOCUS_JUCE_SOURCE_DIR to a JUCE 8 checkout")
  endif()
  add_subdirectory("${FOCUS_JUCE_SOURCE_DIR}" "${CMAKE_BINARY_DIR}/JUCE" EXCLUDE_FROM_ALL)
  juce_add_plugin(FocusDynamics
    COMPANY_NAME "FreqHeads"
    BUNDLE_ID "audio.freqheads.focusdynamics"
    PLUGIN_MANUFACTURER_CODE Freq
    PLUGIN_CODE Fdyn
    FORMATS VST3
    PRODUCT_NAME "FOCUS Dynamics"
    COPY_PLUGIN_AFTER_BUILD FALSE)
  target_sources(FocusDynamics PRIVATE plugin/processor.cpp)
  target_compile_definitions(FocusDynamics PUBLIC
    JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
  target_link_libraries(FocusDynamics PRIVATE focus juce::juce_audio_utils
    PUBLIC juce::juce_recommended_config_flags)
endif()
