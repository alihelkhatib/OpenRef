#ifndef OPENREF_PROTOTYPE1_REVA_BOARD_H
#define OPENREF_PROTOTYPE1_REVA_BOARD_H

#include <stdbool.h>
#include <stdint.h>

#include "openref_prototype1_target.h"

typedef enum {
    OPENREF_REVA_PORT_A = 0,
    OPENREF_REVA_PORT_B = 1,
    OPENREF_REVA_PORT_C = 2,
    OPENREF_REVA_PORT_D = 3,
    OPENREF_REVA_PORT_E = 4,
    OPENREF_REVA_PORT_F = 5,
    OPENREF_REVA_PORT_G = 6,
    OPENREF_REVA_PORT_H = 7
} openref_reva_port_t;

typedef struct {
    openref_reva_port_t port;
    uint8_t index;
} openref_reva_pin_t;

typedef enum {
    OPENREF_REVA_GPIO_INPUT = 0,
    OPENREF_REVA_GPIO_OUTPUT_PUSH_PULL,
    OPENREF_REVA_GPIO_OUTPUT_OPEN_DRAIN
} openref_reva_gpio_mode_t;

/* OR-HW-015 Rev 1: audio, processor-link, and safety pin allocation. */
#define OPENREF_REVA_PIN_SAI1_MCLK_A ((openref_reva_pin_t){OPENREF_REVA_PORT_E, 2u})
#define OPENREF_REVA_PIN_SAI1_SD_B ((openref_reva_pin_t){OPENREF_REVA_PORT_E, 3u})
#define OPENREF_REVA_PIN_SAI1_FS_A ((openref_reva_pin_t){OPENREF_REVA_PORT_E, 4u})
#define OPENREF_REVA_PIN_SAI1_SCK_A ((openref_reva_pin_t){OPENREF_REVA_PORT_E, 5u})
#define OPENREF_REVA_PIN_SAI1_SD_A ((openref_reva_pin_t){OPENREF_REVA_PORT_E, 6u})
#define OPENREF_REVA_PIN_AUD_SCLK ((openref_reva_pin_t){OPENREF_REVA_PORT_A, 5u})
#define OPENREF_REVA_PIN_AUD_COPI ((openref_reva_pin_t){OPENREF_REVA_PORT_B, 5u})
#define OPENREF_REVA_PIN_AUD_CIPO ((openref_reva_pin_t){OPENREF_REVA_PORT_G, 9u})
#define OPENREF_REVA_PIN_AUD_CSN ((openref_reva_pin_t){OPENREF_REVA_PORT_G, 10u})
#define OPENREF_REVA_PIN_AUD_REQ_N ((openref_reva_pin_t){OPENREF_REVA_PORT_E, 13u})
#define OPENREF_REVA_PIN_RADIO_RESET_REQ_N ((openref_reva_pin_t){OPENREF_REVA_PORT_E, 14u})
#define OPENREF_REVA_PIN_CODEC_I2C_SCL ((openref_reva_pin_t){OPENREF_REVA_PORT_B, 8u})
#define OPENREF_REVA_PIN_CODEC_I2C_SDA ((openref_reva_pin_t){OPENREF_REVA_PORT_B, 9u})
#define OPENREF_REVA_PIN_CODEC_RESET_N ((openref_reva_pin_t){OPENREF_REVA_PORT_D, 0u})
#define OPENREF_REVA_PIN_CODEC_PG ((openref_reva_pin_t){OPENREF_REVA_PORT_C, 1u})
#define OPENREF_REVA_PIN_CODEC_MUTE_REQUEST_N ((openref_reva_pin_t){OPENREF_REVA_PORT_D, 1u})
#define OPENREF_REVA_PIN_AUDIO_CAPTURE_READY ((openref_reva_pin_t){OPENREF_REVA_PORT_E, 7u})
#define OPENREF_REVA_PIN_PLAYBACK_COMMIT ((openref_reva_pin_t){OPENREF_REVA_PORT_E, 8u})

enum {
    OPENREF_REVA_SAI1_AF = 6,
    OPENREF_REVA_SPI1_AF = 5,
    OPENREF_REVA_I2C_AF = 4,
    OPENREF_REVA_USART3_AF = 7,
    OPENREF_REVA_DMA_SAI1_TX_CHANNEL = 0,
    OPENREF_REVA_DMA_SAI1_RX_CHANNEL = 1,
    OPENREF_REVA_DMA_SPI1_TX_CHANNEL = 2,
    OPENREF_REVA_DMA_SPI1_RX_CHANNEL = 3
};

typedef bool (*openref_reva_configure_gpio_fn)(
    void *context,
    openref_reva_pin_t pin,
    openref_reva_gpio_mode_t mode,
    bool initial_high);
typedef bool (*openref_reva_write_gpio_fn)(
    void *context,
    openref_reva_pin_t pin,
    bool high);
typedef bool (*openref_reva_read_gpio_fn)(
    void *context,
    openref_reva_pin_t pin,
    bool *high);
typedef bool (*openref_reva_logical_gate_fn)(void *context, bool enabled);

typedef struct {
    openref_reva_configure_gpio_fn configure_gpio;
    openref_reva_write_gpio_fn write_gpio;
    openref_reva_read_gpio_fn read_gpio;
    openref_prototype1_sample_fn sample_inputs;
    openref_reva_logical_gate_fn set_voice_admission;
    openref_reva_logical_gate_fn set_radio_tx_permit;
    openref_watchdog_configure_fn configure_watchdog;
    openref_watchdog_feed_fn feed_watchdog;

    void *context;
} openref_prototype1_reva_backend_t;

typedef struct {
    openref_prototype1_reva_backend_t backend;
    uint32_t actuation_failures;
    bool playback_enabled;
    bool voice_enabled;
    bool network_tx_enabled;
    bool codec_reset_released;
    bool codec_configuration_valid;
    bool initialized;
} openref_prototype1_reva_board_t;

/*
 * Establishes reset-safe GPIO state before any peripheral alternate function
 * or RTOS task may be enabled. CODEC_RESET_N and CODEC_MUTE_REQUEST_N are
 * asserted low; request outputs are released; timing markers are low.
 */
bool openref_prototype1_reva_board_init(
    openref_prototype1_reva_board_t *board,
    openref_prototype1_reva_backend_t backend);

/* Build the generic Prototype 1 HAL around an initialized Rev-A board. */
bool openref_prototype1_reva_make_hal(
    openref_prototype1_reva_board_t *board,
    openref_prototype1_hal_t *hal);

/*
 * Release reset before programming the codec, then mark its configuration
 * valid. Playback remains blocked until both steps complete. Reasserting reset
 * first mutes playback and invalidates the configuration.
 */
bool openref_prototype1_reva_codec_set_reset_released(
    openref_prototype1_reva_board_t *board,
    bool released);
bool openref_prototype1_reva_codec_set_configuration_valid(
    openref_prototype1_reva_board_t *board,
    bool valid);

#endif
