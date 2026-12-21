#include <assert.h>
#include <string.h>

#include "openref_prototype1_reva_board.h"

typedef struct {
    bool levels[8][16];
    uint32_t configured;
    uint32_t voice_calls;
    uint32_t network_calls;
    uint32_t watchdog_timeout_ms;
    uint32_t watchdog_feeds;
    bool voice_enabled;
    bool network_enabled;
    bool fail_write;
    bool rail_lost;
    openref_reva_pin_t fail_pin;
} fixture_t;

static bool configure_gpio(
    void *context,
    openref_reva_pin_t pin,
    openref_reva_gpio_mode_t mode,
    bool initial_high)
{
    fixture_t *fixture = context;
    assert(pin.port <= OPENREF_REVA_PORT_H && pin.index < 16u);
    assert(mode == OPENREF_REVA_GPIO_OUTPUT_OPEN_DRAIN ||
        mode == OPENREF_REVA_GPIO_OUTPUT_PUSH_PULL ||
        (mode == OPENREF_REVA_GPIO_INPUT && pin.port == OPENREF_REVA_PORT_C && pin.index == 1u));
    if (pin.port == OPENREF_REVA_PORT_D && pin.index == 1u) {
        assert(mode == OPENREF_REVA_GPIO_OUTPUT_PUSH_PULL);
        assert(!initial_high);
    }
    fixture->configured++;
    fixture->levels[pin.port][pin.index] = initial_high;
    return true;
}

static bool write_gpio(void *context, openref_reva_pin_t pin, bool high)
{
    fixture_t *fixture = context;
    if (fixture->fail_write && pin.port == fixture->fail_pin.port &&
        pin.index == fixture->fail_pin.index) {
        return false;
    }
    fixture->levels[pin.port][pin.index] = high;
    return true;
}

static bool read_gpio(void *context, openref_reva_pin_t pin, bool *high)
{
    fixture_t *fixture = context;
    *high = pin.port == OPENREF_REVA_PORT_C && pin.index == 1u ?
        !fixture->rail_lost : fixture->levels[pin.port][pin.index];
    return true;
}

static bool sample_inputs(void *context, openref_prototype1_inputs_t *inputs)
{
    (void)context;
    memset(inputs, 0, sizeof(*inputs));
    return true;
}

static bool set_voice(void *context, bool enabled)
{
    fixture_t *fixture = context;
    fixture->voice_calls++;
    fixture->voice_enabled = enabled;
    return true;
}

static bool set_network(void *context, bool enabled)
{
    fixture_t *fixture = context;
    fixture->network_calls++;
    fixture->network_enabled = enabled;
    return true;
}

static bool configure_watchdog(void *context, uint32_t timeout_ms)
{
    ((fixture_t *)context)->watchdog_timeout_ms = timeout_ms;
    return true;
}

static bool feed_watchdog(void *context)
{
    ((fixture_t *)context)->watchdog_feeds++;
    return true;
}

static openref_prototype1_reva_backend_t make_backend(fixture_t *fixture)
{
    openref_prototype1_reva_backend_t backend = {
        configure_gpio,
        write_gpio,
        read_gpio,
        sample_inputs,
        set_voice,
        set_network,
        configure_watchdog,
        feed_watchdog,
        fixture,
    };
    return backend;
}

static bool level(fixture_t *fixture, openref_reva_pin_t pin)
{
    return fixture->levels[pin.port][pin.index];
}

static void test_boot_state_and_hal_mapping(void)
{
    fixture_t fixture;
    memset(&fixture, 0, sizeof(fixture));
    openref_prototype1_reva_board_t board;
    assert(openref_prototype1_reva_board_init(
        &board, make_backend(&fixture)));
    assert(board.initialized);
    assert(fixture.configured == 7u);
    assert(!level(&fixture, OPENREF_REVA_PIN_CODEC_RESET_N));
    assert(!level(&fixture, OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N));
    assert(level(&fixture, OPENREF_REVA_PIN_AUD_REQ_N));
    assert(level(&fixture, OPENREF_REVA_PIN_RADIO_RESET_REQ_N));
    assert(!level(&fixture, OPENREF_REVA_PIN_AUDIO_CAPTURE_READY));
    assert(!level(&fixture, OPENREF_REVA_PIN_PLAYBACK_COMMIT));
    assert(!fixture.voice_enabled && !fixture.network_enabled);

    openref_prototype1_hal_t hal;
    assert(openref_prototype1_reva_make_hal(&board, &hal));
    assert(hal.set_voice_uplink(hal.context, true));
    assert(!hal.set_playback(hal.context, true));
    assert(!board.playback_enabled);
    assert(openref_prototype1_reva_codec_set_reset_released(&board, true));
    assert(!hal.set_playback(hal.context, true));
    assert(openref_prototype1_reva_codec_set_configuration_valid(
        &board, true));
    assert(hal.set_playback(hal.context, true));
    assert(hal.set_network_control_tx(hal.context, true));
    assert(fixture.voice_enabled && fixture.network_enabled);
    assert(level(&fixture, OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N));
    assert(board.voice_enabled && board.playback_enabled &&
        board.network_tx_enabled);
    assert(hal.configure_watchdog(hal.context, 500u));
    assert(hal.feed_watchdog(hal.context));
    assert(fixture.watchdog_timeout_ms == 500u);
    assert(fixture.watchdog_feeds == 1u);

    assert(openref_prototype1_reva_codec_set_configuration_valid(
        &board, false));
    assert(!board.playback_enabled);
    assert(!level(&fixture, OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N));
    assert(openref_prototype1_reva_codec_set_reset_released(&board, false));
    assert(!board.codec_reset_released);
    assert(!level(&fixture, OPENREF_REVA_PIN_CODEC_RESET_N));
}

static void test_failed_safety_write_prevents_initialization(void)
{
    fixture_t fixture;
    memset(&fixture, 0, sizeof(fixture));
    fixture.fail_write = true;
    fixture.fail_pin = OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N;
    openref_prototype1_reva_board_t board;
    assert(!openref_prototype1_reva_board_init(
        &board, make_backend(&fixture)));
    assert(!board.initialized);
    assert(board.actuation_failures > 0u);
    openref_prototype1_hal_t hal;
    assert(!openref_prototype1_reva_make_hal(&board, &hal));
}

static void test_gate_readback_failure_is_latched_by_caller(void)
{
    fixture_t fixture;
    memset(&fixture, 0, sizeof(fixture));
    openref_prototype1_reva_board_t board;
    assert(openref_prototype1_reva_board_init(
        &board, make_backend(&fixture)));
    assert(openref_prototype1_reva_codec_set_reset_released(&board, true));
    assert(openref_prototype1_reva_codec_set_configuration_valid(
        &board, true));
    fixture.fail_write = true;
    fixture.fail_pin = OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N;
    openref_prototype1_hal_t hal;
    assert(openref_prototype1_reva_make_hal(&board, &hal));
    assert(!hal.set_playback(hal.context, true));
    assert(!board.playback_enabled);
    assert(board.actuation_failures == 1u);
}

static void test_configuration_invalidation_uses_reset_fallback(void)
{
    fixture_t fixture;
    memset(&fixture, 0, sizeof(fixture));
    openref_prototype1_reva_board_t board;
    assert(openref_prototype1_reva_board_init(
        &board, make_backend(&fixture)));
    assert(openref_prototype1_reva_codec_set_reset_released(&board, true));
    assert(openref_prototype1_reva_codec_set_configuration_valid(
        &board, true));
    openref_prototype1_hal_t hal;
    assert(openref_prototype1_reva_make_hal(&board, &hal));
    assert(hal.set_playback(hal.context, true));

    fixture.fail_write = true;
    fixture.fail_pin = OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N;
    assert(!openref_prototype1_reva_codec_set_configuration_valid(
        &board, false));
    assert(!board.codec_configuration_valid);
    assert(!board.playback_enabled);
    assert(!board.codec_reset_released);
    assert(!level(&fixture, OPENREF_REVA_PIN_CODEC_RESET_N));
    assert(board.actuation_failures == 1u);
}

int main(void)
{
    fixture_t fixture = {0};
    openref_prototype1_reva_board_t board;
    openref_prototype1_hal_t hal;
    openref_prototype1_inputs_t inputs;
    assert(openref_prototype1_reva_board_init(&board, make_backend(&fixture)));
    assert(openref_prototype1_reva_make_hal(&board, &hal));
    assert(openref_prototype1_reva_codec_set_reset_released(&board, true));
    fixture.rail_lost = true;
    assert(!openref_prototype1_reva_codec_set_configuration_valid(&board, true));
    fixture.rail_lost = false;
    assert(openref_prototype1_reva_codec_set_configuration_valid(&board, true));
    assert(hal.set_playback(hal.context, true));
    fixture.rail_lost = true;
    assert(!hal.sample_inputs(hal.context, &inputs));
    assert(!board.playback_enabled && !board.codec_configuration_valid);
    assert(!level(&fixture, OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N));
    fixture.rail_lost = false;
    assert(!hal.set_playback(hal.context, true));
    test_boot_state_and_hal_mapping();
    test_failed_safety_write_prevents_initialization();
    test_gate_readback_failure_is_latched_by_caller();
    test_configuration_invalidation_uses_reset_fallback();
    return 0;
}
