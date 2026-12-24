cmake_minimum_required(VERSION 3.16)
project(focus_dynamics VERSION 1.2.0 LANGUAGES CXX)

# Runtime headers are a build dependency only; compiled plugins embed the code.
# An explicit DSPLab_DIR/CMAKE_PREFIX_PATH supports a Python-free C++ install.
find_package(DSPLab CONFIG QUIET)
if(NOT DSPLab_FOUND)
  find_package(Python3 COMPONENTS Interpreter REQUIRED)
  execute_process(COMMAND "${Python3_EXECUTABLE}" -c "from dsp_lab.cpp import cmake_dir; print(cmake_dir())"
    OUTPUT_VARIABLE _dsp_lab_cmake OUTPUT_STRIP_TRAILING_WHITESPACE RESULT_VARIABLE _dsp_lab_result)
  if(NOT _dsp_lab_result EQUAL 0)
    message(FATAL_ERROR "Install the pinned requirements-dsp-lab.txt or set DSPLab_DIR")
  endif()
  find_package(DSPLab CONFIG REQUIRED PATHS "${_dsp_lab_cmake}" NO_DEFAULT_PATH)
endif()

add_library(focus INTERFACE)
target_link_libraries(focus INTERFACE DSPLab::runtime)
target_include_directories(focus INTERFACE include)
target_compile_features(focus INTERFACE cxx_std_17)
# Match the measured DSP operation order in every C++ consumer.
target_compile_options(focus INTERFACE
  "$<$<COMPILE_LANG_AND_ID:CXX,GNU,Clang,AppleClang>:-ffp-contract=off>")
option(FOCUS_APPROXIMATE_CPU "Opt in to bounded-approximation CPU profile (MPC CPU/listening qualification pending)" OFF)
if(FOCUS_APPROXIMATE_CPU)
  target_compile_definitions(focus INTERFACE FOCUS_APPROXIMATE_CPU=1)
endif()
enable_testing()
add_executable(focus_cpu_approximation_contract tests/cpu_approximation_contract.cpp)
target_link_libraries(focus_cpu_approximation_contract PRIVATE focus)
target_compile_definitions(focus_cpu_approximation_contract PRIVATE FOCUS_APPROXIMATE_CPU=1)


find_package(Python3 COMPONENTS Interpreter REQUIRED)
execute_process(COMMAND "${Python3_EXECUTABLE}" -c "import dsp_lab"
  RESULT_VARIABLE FOCUS_DSP_LAB_IMPORT OUTPUT_QUIET ERROR_QUIET)
if(NOT FOCUS_DSP_LAB_IMPORT EQUAL 0)
  message(FATAL_ERROR "Install DSP Lab with ${Python3_EXECUTABLE} -m pip install -r ${CMAKE_CURRENT_SOURCE_DIR}/requirements-dsp-lab.txt")
endif()
function(focus_add_test name target)
  add_test(NAME ${name} COMMAND "${Python3_EXECUTABLE}"
    "${CMAKE_CURRENT_SOURCE_DIR}/scripts/audio_test.py" -- $<TARGET_FILE:${target}>)
endfunction()
focus_add_test(focus_cpu_approximation_contract focus_cpu_approximation_contract)
add_test(NAME focus_cpu_approximation_bounds COMMAND "${Python3_EXECUTABLE}"
  "${CMAKE_CURRENT_SOURCE_DIR}/tests/cpu_approximation.py"
  --output "${CMAKE_CURRENT_BINARY_DIR}/cpu-approximation.json")
add_test(NAME focus_audio_hygiene COMMAND "${Python3_EXECUTABLE}"
  "${CMAKE_CURRENT_SOURCE_DIR}/scripts/check_no_audio.py")
add_test(NAME focus_audio_lifecycle COMMAND "${Python3_EXECUTABLE}" -m unittest discover
  -s "${CMAKE_CURRENT_SOURCE_DIR}/tests" -p test_audio_lifecycle.py)
add_test(NAME focus_vst3_packaging COMMAND "${Python3_EXECUTABLE}" -m unittest discover
  -s "${CMAKE_CURRENT_SOURCE_DIR}/tests" -p test_vst3_packaging.py)
add_executable(focus_render scripts/render.cpp)
target_link_libraries(focus_render PRIVATE focus)
# Live contracts and sparse observed control anchors are the default suite.
add_executable(focus_test tests/live_dynamics.cpp)
target_link_libraries(focus_test PRIVATE focus)
focus_add_test(focus_test focus_test)
add_executable(focus_live_controls_test tests/live_controls_observed.cpp)
target_link_libraries(focus_live_controls_test PRIVATE focus)
focus_add_test(focus_live_controls_test focus_live_controls_test)

# Shared input-history and stale-feedback regressions have no vendor dependency.
add_executable(focus_control_delivery_test tests/control_delivery.cpp)
target_link_libraries(focus_control_delivery_test PRIVATE focus)
focus_add_test(focus_control_delivery_test focus_control_delivery_test)

# The archived Standard goldens encode a different engine and latency model.
# Opt in only with a separately frozen Standard include directory; never bind
# them to Live headers through the default focus interface target.
set(FOCUS_STANDARD_TEST_INCLUDE_DIR "" CACHE PATH "Frozen Standard 0.4.2 include directory for archived tests")
if(FOCUS_STANDARD_TEST_INCLUDE_DIR)
  if(NOT EXISTS "${FOCUS_STANDARD_TEST_INCLUDE_DIR}/focus/dynamics.hpp")
    message(FATAL_ERROR "FOCUS_STANDARD_TEST_INCLUDE_DIR must contain focus/dynamics.hpp")
  endif()
  foreach(standard_case IN ITEMS dynamics gain_clock_observed measured_reference_dynamics routing_observed)
    add_executable(focus_standard_${standard_case}_test "tests/archive/standard-0.4.2/${standard_case}.cpp")
    target_include_directories(focus_standard_${standard_case}_test PRIVATE "${FOCUS_STANDARD_TEST_INCLUDE_DIR}")
    target_compile_features(focus_standard_${standard_case}_test PRIVATE cxx_std_17)
    focus_add_test(focus_standard_${standard_case}_test focus_standard_${standard_case}_test)
  endforeach()
endif()

set(FOCUS_MPC_SDK_DIR "" CACHE PATH "Optional MPC Plugin SDK checkout for adapter parity tests")
if(FOCUS_MPC_SDK_DIR)
  add_executable(focus_gain_range_test tests/gain_range.cpp)
  target_include_directories(focus_gain_range_test PRIVATE "${FOCUS_MPC_SDK_DIR}/framework")
  target_link_libraries(focus_gain_range_test PRIVATE focus ${CMAKE_DL_LIBS})
  focus_add_test(focus_gain_range_test focus_gain_range_test)
  add_executable(focus_mpc_test tests/mpc_adapter.cpp)
  target_include_directories(focus_mpc_test PRIVATE "${FOCUS_MPC_SDK_DIR}/framework")
  target_link_libraries(focus_mpc_test PRIVATE focus ${CMAKE_DL_LIBS})
  focus_add_test(focus_mpc_test focus_mpc_test)
  if(UNIX)
    add_executable(focus_native_automation scripts/verify_native_automation.cpp)
    target_include_directories(focus_native_automation PRIVATE "${FOCUS_MPC_SDK_DIR}/framework")
    target_link_libraries(focus_native_automation PRIVATE focus ${CMAKE_DL_LIBS})
  endif()
endif()

option(FOCUS_BUILD_AUTOMATION_TOOLS "Build the core library for offline wrapper automation verification" OFF)
if(FOCUS_BUILD_AUTOMATION_TOOLS)
  add_library(focus_automation_core SHARED scripts/core_stream.cpp)
  target_link_libraries(focus_automation_core PRIVATE focus)
endif()

option(FOCUS_BUILD_PLUGIN "Build the desktop VST3 with IDX-compatible audio controls" OFF)
option(FOCUS_EXPERIMENTAL_I100_FEEDBACK "Enable the unreleased fresh-instance, integer-Hz I100 desktop experiment" OFF)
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
    PRODUCT_NAME "Focus DX"
    COPY_PLUGIN_AFTER_BUILD FALSE)
  # juce_add_plugin registers the factory manifest step before this finalizer.
  if(APPLE)
    get_target_property(focus_manifest_step FocusDynamics _JUCE_VST3_MANIFEST_STEP_ADDED)
    if(NOT focus_manifest_step)
      message(FATAL_ERROR "Focus requires JUCE VST3 manifest generation before finalization")
    endif()
    add_custom_command(TARGET FocusDynamics_VST3 POST_BUILD
      COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/scripts/finalize_macos_vst3.py"
        --bundle "$<TARGET_BUNDLE_DIR:FocusDynamics_VST3>"
        --build-output "${CMAKE_CURRENT_BINARY_DIR}/FocusDynamics_artefacts"
        --version "${PROJECT_VERSION}"
      COMMENT "Validate and ad-hoc sign the completed owned Focus VST3"
      VERBATIM)
  endif()
  target_sources(FocusDynamics PRIVATE plugin/processor.cpp)
  target_compile_definitions(FocusDynamics PUBLIC
    JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
  target_link_libraries(FocusDynamics PRIVATE focus juce::juce_audio_utils
    PUBLIC juce::juce_recommended_config_flags)
  if(FOCUS_EXPERIMENTAL_I100_FEEDBACK)
    message(WARNING "Experimental desktop feedback is enabled for integer-Hz profiles. General VST3 state/lifecycle, uninterrupted feedback-history restoration, concurrent VST3 writers, other hosts and MPC hardware remain unqualified.")
    foreach(feedback_target IN ITEMS FocusDynamics FocusDynamics_VST3)
      target_include_directories(${feedback_target} PRIVATE
        "${CMAKE_CURRENT_SOURCE_DIR}/plugin/i100"
        "${FOCUS_JUCE_SOURCE_DIR}/modules/juce_audio_processors_headless/format_types/VST3_SDK")
      target_compile_definitions(${feedback_target} PRIVATE
        FOCUS_I090_PRIVATE_HYPOTHESIS_DIRECT_PERFORM_EDIT=1
        FOCUS_I090_DECLARE_FRESH_INTEGER_PROFILE=1
        FOCUS_I093_ENABLE_FREQ_EGRESS=1)
      target_compile_options(${feedback_target} PRIVATE
        "$<$<CXX_COMPILER_ID:GNU,Clang,AppleClang>:-ffp-contract=off>"
        "$<$<CXX_COMPILER_ID:GNU,Clang,AppleClang>:-fno-fast-math>")
    endforeach()
  endif()
  include(cmake/FocusExactVST3.cmake)
  focus_enable_exact_vst3(FocusDynamics_VST3 "${CMAKE_CURRENT_SOURCE_DIR}" "${FOCUS_JUCE_SOURCE_DIR}")
  # The Output layout/state implementation is common to both desktop delivery
  # paths; this console test loads actual Processor state without opening an editor.
  juce_add_console_app(FocusGainRangeDesktopTest PRODUCT_NAME "Focus gain range checks")
  target_sources(FocusGainRangeDesktopTest PRIVATE tests/desktop_gain_range.cpp)
  target_compile_definitions(FocusGainRangeDesktopTest PRIVATE
    JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0 JUCE_VST3_CAN_REPLACE_VST2=0)
  target_link_libraries(FocusGainRangeDesktopTest PRIVATE focus juce::juce_audio_utils)
  focus_add_test(focus_desktop_gain_range FocusGainRangeDesktopTest)
endif()

find_package(Threads REQUIRED)
if(TARGET focus_mpc_test)
  target_link_libraries(focus_mpc_test PRIVATE Threads::Threads)
endif()
if(FOCUS_MPC_SDK_DIR)
  foreach(delivery_case IN ITEMS native_control_delivery native_control_restore native_control_cut)
    add_executable(focus_${delivery_case}_test "tests/${delivery_case}.cpp")
    target_include_directories(focus_${delivery_case}_test PRIVATE "${FOCUS_MPC_SDK_DIR}/framework")
    target_link_libraries(focus_${delivery_case}_test PRIVATE focus Threads::Threads ${CMAKE_DL_LIBS})
    focus_add_test(focus_${delivery_case}_test focus_${delivery_case}_test)
  endforeach()
  target_compile_definitions(focus_native_control_cut_test PRIVATE FOCUS_NATIVE_CONTROL_CUT_TEST=1)
endif()
option(FOCUS_BUILD_SKIN_PREVIEW "Build the native skin renderer" OFF)
if(FOCUS_BUILD_PLUGIN AND FOCUS_BUILD_SKIN_PREVIEW)
  juce_add_console_app(FocusSkinPreview PRODUCT_NAME "FocusSkinPreview")
  target_sources(FocusSkinPreview PRIVATE mpc-skin/scripts/preview_mpc_skin.cpp)
  target_compile_definitions(FocusSkinPreview PRIVATE JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0)
  target_link_libraries(FocusSkinPreview PRIVATE focus juce::juce_gui_basics)
endif()

if(FOCUS_MPC_SDK_DIR)
  add_executable(focus_meter_publication_test tests/meter_publication.cpp)
  target_include_directories(focus_meter_publication_test PRIVATE "${FOCUS_MPC_SDK_DIR}/framework")
  target_link_libraries(focus_meter_publication_test PRIVATE focus Threads::Threads ${CMAKE_DL_LIBS})
  focus_add_test(focus_meter_publication_test focus_meter_publication_test)
  add_executable(focus_spectrum_publication_test tests/spectrum_publication.cpp)
  target_include_directories(focus_spectrum_publication_test PRIVATE "${FOCUS_MPC_SDK_DIR}/framework")
  target_link_libraries(focus_spectrum_publication_test PRIVATE focus Threads::Threads ${CMAKE_DL_LIBS})
  focus_add_test(focus_spectrum_publication_test focus_spectrum_publication_test)
  add_executable(focus_onepage_test tests/onepage_adapter.cpp)
  target_include_directories(focus_onepage_test PRIVATE "${FOCUS_MPC_SDK_DIR}/framework")
  target_link_libraries(focus_onepage_test PRIVATE focus Threads::Threads ${CMAKE_DL_LIBS})
  focus_add_test(focus_onepage_test focus_onepage_test)
endif()

add_executable(focus_spectrum_display_test tests/spectrum_display.cpp)
target_link_libraries(focus_spectrum_display_test PRIVATE focus)
focus_add_test(focus_spectrum_display_test focus_spectrum_display_test)

add_executable(focus_spectrum_memory_test tests/spectrum_memory.cpp)
target_link_libraries(focus_spectrum_memory_test PRIVATE focus Threads::Threads)
focus_add_test(focus_spectrum_memory_test focus_spectrum_memory_test)

add_executable(focus_live_knee_transition_test tests/live_knee_transition_observed.cpp)
target_link_libraries(focus_live_knee_transition_test PRIVATE focus)
focus_add_test(focus_live_knee_transition_test focus_live_knee_transition_test)

add_executable(focus_live_stability_test tests/live_stability.cpp)
target_link_libraries(focus_live_stability_test PRIVATE focus)
focus_add_test(focus_live_stability_test focus_live_stability_test)

# Optional deterministic regression against the real MPC SDK and wrapper.
if(FOCUS_MPC_SDK_DIR)
  add_executable(focus_quickmatch_notifications_test tests/quickmatch_notifications.cpp)
  target_include_directories(focus_quickmatch_notifications_test PRIVATE "${FOCUS_MPC_SDK_DIR}/framework")
  target_link_libraries(focus_quickmatch_notifications_test PRIVATE focus Threads::Threads ${CMAKE_DL_LIBS})
  focus_add_test(focus_quickmatch_notifications_test focus_quickmatch_notifications_test)

  add_executable(focus_priority_target_publication_test tests/priority_target_publication.cpp)
  target_include_directories(focus_priority_target_publication_test PRIVATE "${FOCUS_MPC_SDK_DIR}/framework")
  target_link_libraries(focus_priority_target_publication_test PRIVATE focus Threads::Threads ${CMAKE_DL_LIBS})
  focus_add_test(focus_priority_target_publication_test focus_priority_target_publication_test)
endif()

# Procedural recent-history Quick Match regression; future errors are diagnostic.
add_executable(focus_live_quickmatch_test tests/live_quickmatch.cpp)
target_link_libraries(focus_live_quickmatch_test PRIVATE focus)
focus_add_test(focus_live_quickmatch_test focus_live_quickmatch_test)

add_executable(focus_quickmatch_neutral_test tests/quickmatch_neutral.cpp)
target_link_libraries(focus_quickmatch_neutral_test PRIVATE focus)
focus_add_test(focus_quickmatch_neutral_test focus_quickmatch_neutral_test)

# Static MPC editing-curve geometry and owned-kernel shape, no reference audio.
add_executable(focus_priority_low_extension_test tests/priority_low_extension.cpp)
target_link_libraries(focus_priority_low_extension_test PRIVATE focus)
focus_add_test(focus_priority_low_extension_test focus_priority_low_extension_test)

add_executable(focus_priority_visible_profile_test tests/priority_visible_profile.cpp)
target_link_libraries(focus_priority_visible_profile_test PRIVATE focus)
focus_add_test(focus_priority_visible_profile_test focus_priority_visible_profile_test)

add_executable(focus_priority_control_display_test tests/priority_control_display.cpp)
target_link_libraries(focus_priority_control_display_test PRIVATE focus)
focus_add_test(focus_priority_control_display_test focus_priority_control_display_test)
add_test(NAME focus_priority_control_geometry COMMAND "${Python3_EXECUTABLE}" -m unittest discover
  -s "${CMAKE_CURRENT_SOURCE_DIR}/mpc-skin/tests" -p test_priority_control_geometry.py)

add_test(NAME focus_mpc_build_recipe COMMAND "${Python3_EXECUTABLE}" -m unittest discover
  -s "${CMAKE_CURRENT_SOURCE_DIR}/tests" -p test_mpc_build_recipe.py)

# Native widget bindings, calibrated scales and touch routing need no SDK.
add_test(NAME focus_native_controls COMMAND "${Python3_EXECUTABLE}" -m unittest discover
  -s "${CMAKE_CURRENT_SOURCE_DIR}/mpc-skin/tests" -p test_native_controls.py)
add_test(NAME focus_onepage_skin COMMAND "${Python3_EXECUTABLE}" -m unittest discover
  -s "${CMAKE_CURRENT_SOURCE_DIR}/mpc-skin/tests" -p test_onepage_skin.py)
add_test(NAME focus_native_focus COMMAND "${Python3_EXECUTABLE}" -m unittest discover
  -s "${CMAKE_CURRENT_SOURCE_DIR}/mpc-skin/tests" -p test_native_focus.py)

# Diagnostic target only: normal plugin builds retain no timing hooks.
if(FOCUS_MPC_SDK_DIR)
  add_executable(focus_cpu_profile_test tests/cpu_profile.cpp)
  target_compile_definitions(focus_cpu_profile_test PRIVATE FOCUS_CPU_PROFILE=1 FOCUS_CPU_PROFILE_TAG="test-wrapper")
  target_include_directories(focus_cpu_profile_test PRIVATE "${FOCUS_MPC_SDK_DIR}/framework")
  target_link_libraries(focus_cpu_profile_test PRIVATE focus Threads::Threads ${CMAKE_DL_LIBS})
  add_test(NAME focus_cpu_profile COMMAND "${Python3_EXECUTABLE}"
    "${CMAKE_CURRENT_SOURCE_DIR}/tests/run_cpu_profile_test.py" $<TARGET_FILE:focus_cpu_profile_test>)
endif()
