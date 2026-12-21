#include "openref_prototype1_reva_board.h"

#include <stddef.h>
#include <string.h>

static bool backend_valid(openref_prototype1_reva_backend_t backend)
{
    return backend.configure_gpio != NULL && backend.write_gpio != NULL &&
        backend.read_gpio != NULL && backend.sample_inputs != NULL &&
        backend.set_voice_admission != NULL &&
        backend.set_radio_tx_permit != NULL &&
        backend.configure_watchdog != NULL && backend.feed_watchdog != NULL;

}

static void increment_saturating(uint32_t *value)
{
    if (*value != UINT32_MAX) {
        (*value)++;
    }
}

static bool write_confirmed(
    openref_prototype1_reva_board_t *board,
    openref_reva_pin_t pin,
    bool high)
{
    bool read_high = !high;
    if (!board->backend.write_gpio(board->backend.context, pin, high) ||
        !board->backend.read_gpio(board->backend.context, pin, &read_high) ||
        read_high != high) {
        increment_saturating(&board->actuation_failures);
        return false;
    }
    return true;
}

static bool configure_output(
    openref_prototype1_reva_board_t *board,
    openref_reva_pin_t pin,
    openref_reva_gpio_mode_t mode,
    bool initial_high)
{
    if (!board->backend.configure_gpio(
            board->backend.context, pin, mode, initial_high)) {
        increment_saturating(&board->actuation_failures);
        return false;
    }
    return write_confirmed(board, pin, initial_high);
}

static void attempt_safe_state(openref_prototype1_reva_board_t *board)
{
    if (!board->backend.set_voice_admission(board->backend.context, false)) {
        increment_saturating(&board->actuation_failures);
    }
    if (!board->backend.set_radio_tx_permit(board->backend.context, false)) {
        increment_saturating(&board->actuation_failures);
    }
    (void)write_confirmed(
        board, OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N, false);
    (void)write_confirmed(board, OPENREF_REVA_PIN_CODEC_RESET_N, false);
    (void)write_confirmed(
        board, OPENREF_REVA_PIN_AUDIO_CAPTURE_READY, false);
    (void)write_confirmed(board, OPENREF_REVA_PIN_PLAYBACK_COMMIT, false);
    board->playback_enabled = false;
    board->voice_enabled = false;
    board->network_tx_enabled = false;
    board->codec_reset_released = false;
    board->codec_configuration_valid = false;
}

bool openref_prototype1_reva_board_init(
    openref_prototype1_reva_board_t *board,
    openref_prototype1_reva_backend_t backend)
{
    if (board == NULL || !backend_valid(backend)) {
        return false;
    }
    memset(board, 0, sizeof(*board));
    board->backend = backend;

    /* Safety gates are asserted before non-safety outputs are configured. */
    if (!configure_output(
            board, OPENREF_REVA_PIN_CODEC_RESET_N,
            OPENREF_REVA_GPIO_OUTPUT_OPEN_DRAIN, false) ||
        !configure_output(
            board, OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N,
            OPENREF_REVA_GPIO_OUTPUT_PUSH_PULL, false) ||
        !backend.configure_gpio(backend.context, OPENREF_REVA_PIN_CODEC_PG,
                                OPENREF_REVA_GPIO_INPUT, false)) {
        attempt_safe_state(board);
        return false;
    }
    if (!backend.set_voice_admission(backend.context, false)) {
        increment_saturating(&board->actuation_failures);
        attempt_safe_state(board);
        return false;
    }
    if (!backend.set_radio_tx_permit(backend.context, false)) {
        increment_saturating(&board->actuation_failures);
        attempt_safe_state(board);
        return false;
    }
    if (!configure_output(
            board, OPENREF_REVA_PIN_AUD_REQ_N,
            OPENREF_REVA_GPIO_OUTPUT_OPEN_DRAIN, true) ||
        !configure_output(
            board, OPENREF_REVA_PIN_RADIO_RESET_REQ_N,
            OPENREF_REVA_GPIO_OUTPUT_OPEN_DRAIN, true) ||
        !configure_output(
            board, OPENREF_REVA_PIN_AUDIO_CAPTURE_READY,
            OPENREF_REVA_GPIO_OUTPUT_PUSH_PULL, false) ||
        !configure_output(
            board, OPENREF_REVA_PIN_PLAYBACK_COMMIT,
            OPENREF_REVA_GPIO_OUTPUT_PUSH_PULL, false)) {
        attempt_safe_state(board);
        return false;
    }

    board->initialized = true;
    return true;
}

static bool codec_power_good(openref_prototype1_reva_board_t *board)
{
    bool high = false;
    return board->backend.read_gpio(board->backend.context, OPENREF_REVA_PIN_CODEC_PG, &high) && high;
}

static bool sample_inputs(void *context, openref_prototype1_inputs_t *inputs)
{
    openref_prototype1_reva_board_t *board = context;
    if (board->codec_configuration_valid &&
        !codec_power_good(board)) {
        attempt_safe_state(board);
        return false;
    }
    return board->initialized && board->backend.sample_inputs(board->backend.context, inputs);
}

static bool set_voice(void *context, bool enabled)
{
    openref_prototype1_reva_board_t *board = context;
    if (!board->initialized ||
        !board->backend.set_voice_admission(
            board->backend.context, enabled)) {
        increment_saturating(&board->actuation_failures);
        return false;
    }
    board->voice_enabled = enabled;
    return true;
}

static bool set_playback(void *context, bool enabled)
{
    openref_prototype1_reva_board_t *board = context;
    if (!board->initialized ||
        (enabled && (!board->codec_reset_released ||
                     !board->codec_configuration_valid ||
                     !codec_power_good(board)))) {
        if (board->initialized && board->codec_configuration_valid) {
            attempt_safe_state(board);
        }
        increment_saturating(&board->actuation_failures);
        return false;
    }
    if (!write_confirmed(
            board, OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N, enabled)) {
        return false;
    }
    board->playback_enabled = enabled;
    return true;
}

static bool set_network(void *context, bool enabled)
{
    openref_prototype1_reva_board_t *board = context;
    if (!board->initialized ||
        !board->backend.set_radio_tx_permit(
            board->backend.context, enabled)) {
        increment_saturating(&board->actuation_failures);
        return false;
    }
    board->network_tx_enabled = enabled;
    return true;
}

static bool configure_watchdog(void *context, uint32_t timeout_ms)
{
    openref_prototype1_reva_board_t *board = context;
    return board->initialized && board->backend.configure_watchdog(
        board->backend.context, timeout_ms);
}

static bool feed_watchdog(void *context)
{
    openref_prototype1_reva_board_t *board = context;
    return board->initialized &&
        board->backend.feed_watchdog(board->backend.context);
}

bool openref_prototype1_reva_make_hal(
    openref_prototype1_reva_board_t *board,
    openref_prototype1_hal_t *hal)
{
    if (board == NULL || hal == NULL || !board->initialized) {
        return false;
    }
    *hal = (openref_prototype1_hal_t){
        sample_inputs,
        set_voice,
        set_playback,
        set_network,
        configure_watchdog,
        feed_watchdog,
        board,
    };
    return true;
}

bool openref_prototype1_reva_codec_set_reset_released(
    openref_prototype1_reva_board_t *board,
    bool released)
{
    if (board == NULL || !board->initialized) {
        return false;
    }
    if (released) {
        if (board->playback_enabled || !write_confirmed(
                board, OPENREF_REVA_PIN_CODEC_RESET_N, true)) {
            return false;
        }
        board->codec_reset_released = true;
        board->codec_configuration_valid = false;
        return true;
    }

    if (!write_confirmed(
            board, OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N, false)) {
        return false;
    }
    board->playback_enabled = false;
    board->codec_configuration_valid = false;
    if (!write_confirmed(board, OPENREF_REVA_PIN_CODEC_RESET_N, false)) {
        return false;
    }
    board->codec_reset_released = false;
    return true;
}

bool openref_prototype1_reva_codec_set_configuration_valid(
    openref_prototype1_reva_board_t *board,
    bool valid)
{
    if (board == NULL || !board->initialized) {
        return false;
    }
    if (valid && (!board->codec_reset_released || board->playback_enabled ||
                  !codec_power_good(board))) {
        return false;
    }
    if (valid) {
        board->codec_configuration_valid = true;
        return true;
    }

    /* Latch logical invalidity before attempting any fallible actuation. */
    board->codec_configuration_valid = false;
    if (board->playback_enabled) {
        board->playback_enabled = false;
        if (!write_confirmed(
                board, OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N, false)) {
            /* Mute could not be confirmed: reset assertion is the fallback. */
            if (write_confirmed(
                    board, OPENREF_REVA_PIN_CODEC_RESET_N, false)) {
                board->codec_reset_released = false;
            }
            return false;
        }
    }
    return true;
}

/* Keep the allocation constants compile-time checked and pairwise distinct. */
_Static_assert(OPENREF_REVA_DMA_SAI1_TX_CHANNEL != OPENREF_REVA_DMA_SAI1_RX_CHANNEL,
    "SAI DMA channels must be independent");
_Static_assert(OPENREF_REVA_DMA_SAI1_TX_CHANNEL != OPENREF_REVA_DMA_SPI1_TX_CHANNEL,
    "SAI TX and SPI TX DMA channels must be independent");
_Static_assert(OPENREF_REVA_DMA_SAI1_TX_CHANNEL != OPENREF_REVA_DMA_SPI1_RX_CHANNEL,
    "SAI TX and SPI RX DMA channels must be independent");
_Static_assert(OPENREF_REVA_DMA_SAI1_RX_CHANNEL != OPENREF_REVA_DMA_SPI1_TX_CHANNEL,
    "SAI RX and SPI TX DMA channels must be independent");
_Static_assert(OPENREF_REVA_DMA_SAI1_RX_CHANNEL != OPENREF_REVA_DMA_SPI1_RX_CHANNEL,
    "SAI RX and SPI RX DMA channels must be independent");
_Static_assert(OPENREF_REVA_DMA_SPI1_TX_CHANNEL != OPENREF_REVA_DMA_SPI1_RX_CHANNEL,
    "SPI DMA channels must be independent");

