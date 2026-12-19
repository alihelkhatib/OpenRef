#ifndef OPENREF_PROTOTYPE1_TARGET_H
#define OPENREF_PROTOTYPE1_TARGET_H

#include <stdbool.h>
#include <stdint.h>

#include "openref_system_runtime.h"
#include "openref_watchdog_driver.h"

typedef enum {
    OPENREF_PROTOTYPE1_TASK_CONTROL = 0,
    OPENREF_PROTOTYPE1_TASK_AUDIO = 1,
    OPENREF_PROTOTYPE1_TASK_RADIO = 2,
    OPENREF_PROTOTYPE1_TASK_COUNT = 3
} openref_prototype1_task_t;

typedef struct {
    openref_startup_inputs_t startup;
    openref_safety_inputs_t safety;
} openref_prototype1_inputs_t;

typedef bool (*openref_prototype1_sample_fn)(
    void *context,
    openref_prototype1_inputs_t *inputs);
typedef bool (*openref_prototype1_set_gate_fn)(void *context, bool enabled);

typedef struct {
    openref_prototype1_sample_fn sample_inputs;
    openref_prototype1_set_gate_fn set_voice_uplink;
    openref_prototype1_set_gate_fn set_playback;
    openref_prototype1_set_gate_fn set_network_control_tx;
    openref_watchdog_configure_fn configure_watchdog;
    openref_watchdog_feed_fn feed_watchdog;
    void *context;
} openref_prototype1_hal_t;

typedef struct {
    openref_startup_config_t startup;
    uint32_t watchdog_startup_grace_ms;
    uint32_t task_timeout_ms[OPENREF_PROTOTYPE1_TASK_COUNT];
    uint32_t hardware_watchdog_timeout_ms;
} openref_prototype1_target_config_t;

typedef struct {
    openref_prototype1_hal_t hal;
    openref_system_runtime_t system;
    openref_watchdog_driver_t watchdog;
    openref_prototype1_inputs_t inputs;
    uint32_t sample_failures;
    uint32_t cycles;
    bool feed_inhibited;
    bool initialized;
} openref_prototype1_target_t;

bool openref_prototype1_target_init(
    openref_prototype1_target_t *target,
    const openref_prototype1_target_config_t *config,
    openref_prototype1_hal_t hal,
    uint64_t now_ms);

bool openref_prototype1_target_report_progress(
    openref_prototype1_target_t *target,
    openref_prototype1_task_t task,
    uint64_t now_ms);

bool openref_prototype1_target_tick(
    openref_prototype1_target_t *target,
    uint64_t now_ms);

#endif
