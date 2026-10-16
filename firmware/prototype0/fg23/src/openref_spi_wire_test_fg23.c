#include "openref_spi_wire_test_fg23.h"

#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "em_cmu.h"
#include "em_eusart.h"
#include "em_gpio.h"
#include "rail.h"
#include "sl_dma_channel.h"
#include "sl_dma_manager.h"
#include "sl_status.h"

#define TEST_EUSART EUSART1
#define TEST_COPI_PORT gpioPortA
#define TEST_COPI_PIN 7u
#define TEST_CIPO_PORT gpioPortA
#define TEST_CIPO_PIN 8u
#define TEST_SCLK_PORT gpioPortB
#define TEST_SCLK_PIN 0u
#define TEST_CS_PORT gpioPortB
#define TEST_CS_PIN 1u
#define TEST_FRAME_BYTES 98u
#define TEST_INTERVAL_US 10000u
#define TEST_START_DELAY_US 5000000u
#define TEST_TRANSFER_TIMEOUT_US 2500u
#ifndef OPENREF_SPI_WIRE_TEST_TRANSFERS
#define OPENREF_SPI_WIRE_TEST_TRANSFERS 1000u
#endif
#ifndef OPENREF_SPI_WIRE_TEST_BITRATE
#define OPENREF_SPI_WIRE_TEST_BITRATE 8000000u
#endif

static sl_dma_channel_handle_t rx_dma, tx_dma;
static sl_dma_channel_xfer_descriptor_t *rx_desc, *tx_desc;
static uint8_t rx_number, tx_number;
static uint8_t tx_data[TEST_FRAME_BYTES];
static uint8_t rx_data[TEST_FRAME_BYTES];
static volatile bool rx_done, tx_done, dma_error;
static bool active, finished;
static uint32_t sequence, completed, corrupted, dma_errors, start_errors;
static uint32_t transfer_timeouts, active_started_us;
static uint32_t next_transfer_us;
static uint32_t first_mismatch_index = UINT32_MAX;
static uint8_t first_mismatch_actual;
static uint8_t first_mismatch_expected;

static void hold_wiring_signature(void)
{
    EUSART_Enable(TEST_EUSART, eusartDisable);
    GPIO_PinModeSet(TEST_SCLK_PORT, TEST_SCLK_PIN, gpioModePushPull, 1);
    GPIO_PinModeSet(TEST_COPI_PORT, TEST_COPI_PIN, gpioModePushPull, 0);
    GPIO_PinModeSet(TEST_CS_PORT, TEST_CS_PIN, gpioModePushPull, 0);
}

static uint8_t pattern(uint32_t seq, uint32_t index, uint8_t salt)
{
    return (uint8_t)((seq * 29u + index * 17u + salt) & 0xffu);
}

static void dma_done(sl_dma_channel_handle_t *handle, void *arg,
                     bool error, bool aborted)
{
    (void)arg;
    dma_error = dma_error || error || aborted;
    if (handle == &rx_dma) rx_done = true;
    else if (handle == &tx_dma) tx_done = true;
    else dma_error = true;
}

static void print_status(const char *status)
{
    printf("\r\n{{(openrefSpiWireTest)}{Role:controller}{Status:%s}{Completed:%lu}{Corrupted:%lu}{DmaErrors:%lu}{StartErrors:%lu}{Timeouts:%lu}{Rx0:%u}{Expected0:%u}{MismatchIndex:%lu}{MismatchActual:%u}{MismatchExpected:%u}}}\r\n",
           status, (unsigned long)completed, (unsigned long)corrupted,
           (unsigned long)dma_errors, (unsigned long)start_errors,
           (unsigned long)transfer_timeouts,
           (unsigned int)rx_data[0],
           (unsigned int)pattern(completed == 0u ? sequence : sequence - 1u,
                                 0u, 0xc3u),
           (unsigned long)first_mismatch_index,
           (unsigned int)first_mismatch_actual,
           (unsigned int)first_mismatch_expected);
}

bool openref_spi_wire_test_fg23_init(void)
{
    EUSART_SpiInit_TypeDef spi = EUSART_SPI_MASTER_INIT_DEFAULT_HF;
    EUSART_SpiAdvancedInit_TypeDef advanced = EUSART_SPI_ADVANCED_INIT_DEFAULT;
    GPIO_PinModeSet(TEST_CS_PORT, TEST_CS_PIN, gpioModePushPull, 1);
    GPIO_PinModeSet(TEST_COPI_PORT, TEST_COPI_PIN, gpioModePushPull, 0);
    GPIO_PinModeSet(TEST_CIPO_PORT, TEST_CIPO_PIN, gpioModeInput, 0);
    GPIO_PinModeSet(TEST_SCLK_PORT, TEST_SCLK_PIN, gpioModePushPull, 0);
    CMU_ClockEnable(cmuClock_EUSART1, true);
    GPIO->EUSARTROUTE[EUSART_NUM(TEST_EUSART)].TXROUTE =
        (TEST_COPI_PORT << _GPIO_EUSART_TXROUTE_PORT_SHIFT) |
        (TEST_COPI_PIN << _GPIO_EUSART_TXROUTE_PIN_SHIFT);
    GPIO->EUSARTROUTE[EUSART_NUM(TEST_EUSART)].RXROUTE =
        (TEST_CIPO_PORT << _GPIO_EUSART_RXROUTE_PORT_SHIFT) |
        (TEST_CIPO_PIN << _GPIO_EUSART_RXROUTE_PIN_SHIFT);
    GPIO->EUSARTROUTE[EUSART_NUM(TEST_EUSART)].SCLKROUTE =
        (TEST_SCLK_PORT << _GPIO_EUSART_SCLKROUTE_PORT_SHIFT) |
        (TEST_SCLK_PIN << _GPIO_EUSART_SCLKROUTE_PIN_SHIFT);
    GPIO->EUSARTROUTE[EUSART_NUM(TEST_EUSART)].ROUTEEN =
        GPIO_EUSART_ROUTEEN_TXPEN | GPIO_EUSART_ROUTEEN_RXPEN |
        GPIO_EUSART_ROUTEEN_SCLKPEN;
    spi.bitRate = OPENREF_SPI_WIRE_TEST_BITRATE;
    spi.clockMode = eusartClockMode0;
    advanced.autoCsEnable = false;
    advanced.msbFirst = true;
    spi.advancedSettings = &advanced;
    EUSART_SpiInit(TEST_EUSART, &spi);
    if (sl_dma_manager_allocate_channel(NULL, &rx_number) != SL_STATUS_OK ||
        sl_dma_manager_allocate_channel(NULL, &tx_number) != SL_STATUS_OK ||
        sl_dma_channel_init(&rx_dma, NULL, rx_number, dma_done, NULL) != SL_STATUS_OK ||
        sl_dma_channel_init(&tx_dma, NULL, tx_number, dma_done, NULL) != SL_STATUS_OK ||
        sl_dma_channel_set_peripheral_signal(&rx_dma, SL_DMA_SIGNAL_EUSART1_RXFL) != SL_STATUS_OK ||
        sl_dma_channel_set_peripheral_signal(&tx_dma, SL_DMA_SIGNAL_EUSART1_TXFL) != SL_STATUS_OK ||
        sl_dma_channel_descriptor_alloc(&rx_dma, &rx_desc) != SL_STATUS_OK ||
        sl_dma_channel_descriptor_alloc(&tx_dma, &tx_desc) != SL_STATUS_OK) {
        print_status("InitFail");
        return false;
    }
    next_transfer_us = RAIL_GetTime() + TEST_START_DELAY_US;
    print_status("Armed");
    return true;
}

static bool start_transfer(void)
{
    for (uint32_t i = 0; i < TEST_FRAME_BYTES; i++) {
        tx_data[i] = pattern(sequence, i, 0x5au);
        rx_data[i] = 0u;
    }
    rx_done = tx_done = dma_error = false;
    EUSART_IntClear(TEST_EUSART, _EUSART_IF_MASK);
    GPIO_PinOutClear(TEST_CS_PORT, TEST_CS_PIN);
    if (sl_dma_channel_submit_transfer_p2m(&rx_dma, (void *)&TEST_EUSART->RXDATA,
            rx_data, TEST_FRAME_BYTES, SL_DMA_CTRL_SIZE_BYTE, rx_desc) != SL_STATUS_OK ||
        sl_dma_channel_submit_transfer_m2p(&tx_dma, tx_data,
            (void *)&TEST_EUSART->TXDATA, TEST_FRAME_BYTES,
            SL_DMA_CTRL_SIZE_BYTE, tx_desc) != SL_STATUS_OK) {
        GPIO_PinOutSet(TEST_CS_PORT, TEST_CS_PIN);
        (void)sl_dma_channel_abort(&rx_dma);
        (void)sl_dma_channel_abort(&tx_dma);
        return false;
    }
    active = true;
    active_started_us = RAIL_GetTime();
    return true;
}

void openref_spi_wire_test_fg23_process(void)
{
    if (finished) return;
    uint32_t now = RAIL_GetTime();
    if (active) {
        if ((uint32_t)(now - active_started_us) > TEST_TRANSFER_TIMEOUT_US) {
            GPIO_PinOutSet(TEST_CS_PORT, TEST_CS_PIN);
            (void)sl_dma_channel_abort(&rx_dma);
            (void)sl_dma_channel_abort(&tx_dma);
            active = false;
            transfer_timeouts++;
            if (transfer_timeouts == 1u) print_status("Timeout");
            next_transfer_us = now + TEST_INTERVAL_US;
            return;
        }
        if (dma_error) {
            GPIO_PinOutSet(TEST_CS_PORT, TEST_CS_PIN);
            (void)sl_dma_channel_abort(&rx_dma);
            (void)sl_dma_channel_abort(&tx_dma);
            active = false;
            dma_errors++;
            next_transfer_us = now + TEST_INTERVAL_US;
            return;
        }
        if (!rx_done || !tx_done ||
            (TEST_EUSART->STATUS & EUSART_STATUS_TXC) == 0u) return;
        GPIO_PinOutSet(TEST_CS_PORT, TEST_CS_PIN);
        active = false;
        bool valid = true;
        for (uint32_t i = 0; i < TEST_FRAME_BYTES; i++) {
            uint8_t expected = pattern(sequence, i, 0xc3u);
            if (rx_data[i] != expected) {
                valid = false;
                if (first_mismatch_index == UINT32_MAX) {
                    first_mismatch_index = i;
                    first_mismatch_actual = rx_data[i];
                    first_mismatch_expected = expected;
                }
                break;
            }
        }
        if (!valid) corrupted++;
        completed++;
        sequence++;
        if ((completed % 10000u) == 0u || (!valid && corrupted == 1u))
            print_status(valid ? "Running" : "Corrupt");
        if (completed >= OPENREF_SPI_WIRE_TEST_TRANSFERS) {
            finished = true;
            print_status((corrupted == 0u && dma_errors == 0u && start_errors == 0u) ?
                         "PASS" : "FAIL");
            hold_wiring_signature();
            return;
        }
        next_transfer_us += TEST_INTERVAL_US;
        return;
    }
    if ((int32_t)(now - next_transfer_us) < 0) return;
    if (!start_transfer()) {
        start_errors++;
        next_transfer_us = now + TEST_INTERVAL_US;
    }
}
