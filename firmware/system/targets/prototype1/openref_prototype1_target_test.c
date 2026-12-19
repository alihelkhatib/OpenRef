#include <assert.h>
#include <string.h>

#include "openref_prototype1_target.h"

typedef struct {
    openref_prototype1_inputs_t inputs;
    uint32_t configured_timeout_ms;
    uint32_t feeds;
    uint32_t safe_commands;
    bool voice;
    bool playback;
    bool network;
    bool fail_voice_enable;
    bool fail_safe_voice;
} fixture_t;

static bool sample_inputs(void *context, openref_prototype1_inputs_t *inputs)
{
    *inputs = ((fixture_t *)context)->inputs;
    return true;
}

static bool set_voice(void *context, bool enabled)
{
    fixture_t *fixture = context;
    if (!enabled) {
        fixture->safe_commands++;
        if (fixture->fail_safe_voice) {
            return false;
        }
    } else if (fixture->fail_voice_enable) {
        return false;
    }
    fixture->voice = enabled;
    return true;
}

static bool set_playback(void *context, bool enabled)
{
    fixture_t *fixture = context;
    if (!enabled) {
        fixture->safe_commands++;
    }
    fixture->playback = enabled;
    return true;
}

static bool set_network(void *context, bool enabled)
{
    fixture_t *fixture = context;
    if (!enabled) {
        fixture->safe_commands++;
    }
    fixture->network = enabled;
    return true;
}

static bool configure_watchdog(void *context, uint32_t timeout_ms)
{
    ((fixture_t *)context)->configured_timeout_ms = timeout_ms;
    return true;
}

static bool feed_watchdog(void *context)
{
    ((fixture_t *)context)->feeds++;
    return true;
}

static openref_prototype1_hal_t make_hal(fixture_t *fixture)
{
    openref_prototype1_hal_t hal = {
        sample_inputs, set_voice, set_playback, set_network,
        configure_watchdog, feed_watchdog, fixture,
    };
    return hal;
}

static openref_prototype1_target_config_t make_config(void)
{
    openref_prototype1_target_config_t config;
    memset(&config, 0, sizeof(config));
    config.startup.rail_timeout_ms = 100u;
    config.startup.processor_timeout_ms = 100u;
    config.watchdog_startup_grace_ms = 50u;
    config.task_timeout_ms[OPENREF_PROTOTYPE1_TASK_CONTROL] = 20u;
    config.task_timeout_ms[OPENREF_PROTOTYPE1_TASK_AUDIO] = 20u;
    config.task_timeout_ms[OPENREF_PROTOTYPE1_TASK_RADIO] = 20u;
    config.hardware_watchdog_timeout_ms = 100u;
    return config;
}

static void report_workers(openref_prototype1_target_t *target, uint64_t now_ms)
{
    assert(openref_prototype1_target_report_progress(
        target, OPENREF_PROTOTYPE1_TASK_AUDIO, now_ms));
    assert(openref_prototype1_target_report_progress(
        target, OPENREF_PROTOTYPE1_TASK_RADIO, now_ms));
}

static void test_startup_and_actuation_failure_are_fail_closed(void)
{
    fixture_t fixture;
    memset(&fixture, 0, sizeof(fixture));
    fixture.inputs.safety.watchdog_healthy = true;
    openref_prototype1_target_config_t config = make_config();
    openref_prototype1_target_t target;
    assert(openref_prototype1_target_init(
        &target, &config, make_hal(&fixture), 0u));
    assert(!fixture.voice && !fixture.playback && !fixture.network);
    assert(fixture.safe_commands == 6u);
    assert(fixture.configured_timeout_ms == 100u);
    assert(!openref_prototype1_target_report_progress(
        &target, OPENREF_PROTOTYPE1_TASK_CONTROL, 1u));

    fixture.inputs.startup.power_safe = true;
    report_workers(&target, 1u);
    assert(openref_prototype1_target_tick(&target, 1u));
    assert(fixture.feeds == 1u);
    assert(!fixture.voice && !fixture.playback && !fixture.network);

    fixture.inputs.startup.rails_good = true;
    report_workers(&target, 2u);
    assert(openref_prototype1_target_tick(&target, 2u));
    fixture.inputs.startup.authenticated_boot = true;
    fixture.inputs.startup.configuration_valid = true;
    fixture.inputs.startup.accessory_safe = true;
    fixture.inputs.startup.peer_healthy = true;
    report_workers(&target, 3u);
    assert(openref_prototype1_target_tick(&target, 3u));
    fixture.inputs.startup.crew_session_valid = true;
    report_workers(&target, 4u);
    assert(openref_prototype1_target_tick(&target, 4u));
    assert(fixture.voice && fixture.playback && fixture.network);

    fixture.inputs.safety.user_transmit_mute = true;
    report_workers(&target, 5u);
    assert(openref_prototype1_target_tick(&target, 5u));
    assert(!fixture.voice && fixture.playback && fixture.network);
    uint32_t feeds_before_failure = fixture.feeds;
    fixture.inputs.safety.user_transmit_mute = false;
    fixture.fail_voice_enable = true;
    report_workers(&target, 6u);
    assert(!openref_prototype1_target_tick(&target, 6u));
    assert(target.feed_inhibited);
    assert(fixture.feeds == feeds_before_failure);
    assert(!fixture.voice && !fixture.playback && !fixture.network);
    fixture.fail_voice_enable = false;
    assert(!openref_prototype1_target_tick(&target, 7u));
    assert(fixture.feeds == feeds_before_failure);
}

static void test_safe_state_must_be_confirmed(void)
{
    fixture_t fixture;
    memset(&fixture, 0, sizeof(fixture));
    fixture.voice = true;
    fixture.playback = true;
    fixture.network = true;
    fixture.fail_safe_voice = true;
    openref_prototype1_target_config_t config = make_config();
    openref_prototype1_target_t target;
    assert(!openref_prototype1_target_init(
        &target, &config, make_hal(&fixture), 0u));
    assert(!target.initialized);
}

int main(void)
{
    test_startup_and_actuation_failure_are_fail_closed();
    test_safe_state_must_be_confirmed();
    return 0;
}
