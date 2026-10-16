cmake_minimum_required(VERSION 3.20.0)

find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(openref_alif_e3_benchmark)

get_filename_component(OPENREF_ROOT "${CMAKE_CURRENT_LIST_DIR}/../../../../.." ABSOLUTE)

target_sources(app PRIVATE
    ${OPENREF_ROOT}/firmware/common/openref_audio_link.c
    ${OPENREF_ROOT}/firmware/audio_processor/common/openref_audio_capture.c
    ${OPENREF_ROOT}/firmware/audio_processor/common/openref_audio_playout.c
    ${OPENREF_ROOT}/firmware/audio_processor/common/openref_audio_mixer.c
    ${OPENREF_ROOT}/firmware/audio_processor/common/openref_audio_pipeline.c
    ${OPENREF_ROOT}/firmware/audio_processor/common/openref_audio_runtime.c
    ${OPENREF_ROOT}/firmware/audio_processor/benchmark/openref_audio_benchmark.c
    ${CMAKE_CURRENT_LIST_DIR}/openref_alif_e3_lc3.c
    ${CMAKE_CURRENT_LIST_DIR}/openref_alif_e3_benchmark.c)

target_include_directories(app PRIVATE
    ${OPENREF_ROOT}/firmware/common
    ${OPENREF_ROOT}/firmware/audio_processor/common
    ${OPENREF_ROOT}/firmware/audio_processor/benchmark
    ${CMAKE_CURRENT_LIST_DIR})
