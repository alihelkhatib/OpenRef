#include "openref_prototype1_target.h"

#include <stddef.h>
#include <string.h>

static bool set_voice(void *context, bool enabled)
{
    openref_prototype1_target_t *target = context;
    return target->hal.set_voice_uplink(target->hal.context, enabled);
}

static bool set_playback(void *context, bool enabled)
{
    openref_prototype1_target_t *target = context;
    return target->hal.set_playback(target->hal.context, enabled);
}

static bool set_network(void *context, bool enabled)
{
    openref_prototype1_target_t *target = context;
    return target->hal.set_network_control_tx(target->hal.context, enabled);
}

static bool hal_valid(openref_prototype1_hal_t hal)
{
    return hal.sample_inputs != NULL && hal.set_voice_uplink != NULL &&
        hal.set_playback != NULL && hal.set_network_control_tx != NULL &&
        hal.configure_watchdog != NULL && hal.feed_watchdog != NULL;
}

static bool force_safe(openref_prototype1_hal_t hal)
{
    bool voice_safe = hal.set_voice_uplink(hal.context, false);
    bool playback_safe = hal.set_playback(hal.context, false);
    bool network_safe = hal.set_network_control_tx(hal.context, false);
    return voice_safe && playback_safe && network_safe;
}

bool openref_prototype1_target_init(
    openref_prototype1_target_t *target,
    const openref_prototype1_target_config_t *config,
    openref_prototype1_hal_t hal,
    uint64_t now_ms)
{
    if (target == NULL || config == NULL || !hal_valid(hal) ||
        config->hardware_watchdog_timeout_ms == 0u) {
        return false;
    }
    for (uint8_t task = 0u; task < OPENREF_PROTOTYPE1_TASK_COUNT; task++) {
        if (config->task_timeout_ms[task] == 0u) {
            return false;
        }
    }
    memset(target, 0, sizeof(*target));
    target->hal = hal;
    if (!force_safe(hal)) {
        return false;
    }

    openref_safety_gate_backend_t gates = {
        set_voice, set_playback, set_network, target,
    };
    if (!openref_system_runtime_init(
            &target->system, &config->startup, gates, now_ms)) {
        return false;
    }

    openref_watchdog_gate_config_t watchdog_config;
    memset(&watchdog_config, 0, sizeof(watchdog_config));
    watchdog_config.required_mask =
        (uint8_t)((1u << OPENREF_PROTOTYPE1_TASK_COUNT) - 1u);
    watchdog_config.startup_grace_ms = config->watchdog_startup_grace_ms;
    for (uint8_t task = 0u; task < OPENREF_PROTOTYPE1_TASK_COUNT; task++) {
        watchdog_config.task_timeout_ms[task] = config->task_timeout_ms[task];
    }
    openref_watchdog_backend_t watchdog_backend = {
        hal.configure_watchdog, hal.feed_watchdog, hal.context,
    };
    if (!openref_watchdog_driver_init(
            &target->watchdog, &watchdog_config, watchdog_backend,
            config->hardware_watchdog_timeout_ms, now_ms)) {
        (void)force_safe(hal);
        return false;
    }
    target->initialized = true;
    return true;
}

bool openref_prototype1_target_report_progress(
    openref_prototype1_target_t *target,
    openref_prototype1_task_t task,
    uint64_t now_ms)
{
    if (target == NULL || !target->initialized || target->feed_inhibited ||
        task < OPENREF_PROTOTYPE1_TASK_AUDIO ||
        task >= OPENREF_PROTOTYPE1_TASK_COUNT) {
        return false;
    }
    return openref_watchdog_driver_report(
        &target->watchdog, (uint8_t)task, now_ms);
}

bool openref_prototype1_target_tick(
    openref_prototype1_target_t *target,
    uint64_t now_ms)
{
    if (target == NULL || !target->initialized || target->feed_inhibited) {
        return false;
    }
    openref_prototype1_inputs_t sampled;
    memset(&sampled, 0, sizeof(sampled));
    if (!target->hal.sample_inputs(target->hal.context, &sampled)) {
        target->sample_failures++;
        target->feed_inhibited = true;
        (void)force_safe(target->hal);
        return false;
    }
    sampled.safety.watchdog_healthy = target->watchdog.gate.healthy &&
        !target->watchdog.fault_latched;
    target->inputs = sampled;
    target->cycles++;
    if (!openref_system_runtime_tick(
            &target->system, &sampled.startup, &sampled.safety, now_ms)) {
        target->feed_inhibited = true;
        return false;
    }
    if (!openref_watchdog_driver_report(
            &target->watchdog, OPENREF_PROTOTYPE1_TASK_CONTROL, now_ms)) {
        target->feed_inhibited = true;
        (void)force_safe(target->hal);
        return false;
    }
    if (!openref_watchdog_driver_tick(&target->watchdog, now_ms) &&
        (target->watchdog.fault_latched ||
         target->watchdog.gate.last_fault_mask != 0u)) {
        target->inputs.safety.watchdog_healthy = false;
        (void)openref_system_runtime_tick(
            &target->system, &target->inputs.startup,
            &target->inputs.safety, now_ms);
        target->feed_inhibited = true;
        return false;
    }
    return true;
}
