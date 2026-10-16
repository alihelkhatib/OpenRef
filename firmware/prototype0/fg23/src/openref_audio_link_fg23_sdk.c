#include "openref_audio_link_fg23_sdk.h"
#include <stddef.h>
#include "em_cmu.h"
#include "em_eusart.h"
#include "em_gpio.h"
#include "rail.h"
#include "sl_device_dma.h"
#include "sl_dma_channel.h"
#include "sl_dma_manager.h"
#include "sl_status.h"

#define AUDIO_EUSART EUSART1
#define AUDIO_COPI_PORT gpioPortA
#define AUDIO_COPI_PIN 7u
#define AUDIO_CIPO_PORT gpioPortA
#define AUDIO_CIPO_PIN 8u
#define AUDIO_SCLK_PORT gpioPortB
#define AUDIO_SCLK_PIN 0u
#define AUDIO_CS_PORT gpioPortB
#define AUDIO_CS_PIN 1u
#define AUDIO_REQ_PORT gpioPortB
#define AUDIO_REQ_PIN 2u
#define AUDIO_RESET_PORT gpioPortA
#define AUDIO_RESET_PIN 5u

#ifndef OPENREF_AUDIO_REQUEST_STALL_TEST
#define OPENREF_AUDIO_REQUEST_STALL_TEST 0
#endif
#ifndef OPENREF_AUDIO_REQUEST_STALL_AFTER_TRANSFERS
#define OPENREF_AUDIO_REQUEST_STALL_AFTER_TRANSFERS 100u
#endif
#ifndef OPENREF_AUDIO_REQUEST_STALL_US
#define OPENREF_AUDIO_REQUEST_STALL_US 3500u
#endif
#ifndef OPENREF_AUDIO_DATA_FAULT_TEST
#define OPENREF_AUDIO_DATA_FAULT_TEST 0
#endif
#ifndef OPENREF_AUDIO_DMA_FAILURE_TEST
#define OPENREF_AUDIO_DMA_FAILURE_TEST 0
#endif

typedef struct {
    openref_audio_fg23_t *adapter;
    sl_dma_channel_handle_t rx, tx;
    sl_dma_channel_xfer_descriptor_t *rx_desc, *tx_desc;
    uint8_t rx_number, tx_number;
    volatile bool rx_done, tx_done, error;
    bool active;
} audio_sdk_t;
static audio_sdk_t sdk;
#if OPENREF_AUDIO_REQUEST_STALL_TEST
static bool request_stall_started;
static bool request_stall_complete;
static uint32_t request_stall_started_us;
#endif
#if OPENREF_AUDIO_DATA_FAULT_TEST
static bool crc_fault_injected;
static bool sequence_fault_injected;
#endif
#if OPENREF_AUDIO_DMA_FAILURE_TEST
static bool dma_failure_injected;
#endif

static void dma_done(sl_dma_channel_handle_t *handle, void *arg, bool error, bool aborted)
{
    audio_sdk_t *s = (audio_sdk_t *)arg;
    if (s == NULL || !s->active) return;
    s->error = s->error || error || aborted;
    if (handle == &s->rx) s->rx_done = true;
    else if (handle == &s->tx) s->tx_done = true;
    else s->error = true;
}

static bool abort_transfer(void *arg)
{
    audio_sdk_t *s = (audio_sdk_t *)arg;
    if (s == NULL) return false;
    s->active = false;
    bool ok = sl_dma_channel_abort(&s->rx) == SL_STATUS_OK;
    ok = sl_dma_channel_abort(&s->tx) == SL_STATUS_OK && ok;
    GPIO_PinOutSet(AUDIO_CS_PORT, AUDIO_CS_PIN);
    s->rx_done = s->tx_done = s->error = false;
    return ok;
}

static bool start_transfer(void *arg, const uint8_t *tx, uint8_t *rx, uint16_t length)
{
    audio_sdk_t *s = (audio_sdk_t *)arg;
    if (s == NULL || tx == NULL || rx == NULL || s->active ||
        length != OPENREF_AUDIO_LINK_FRAME_BYTES) return false;
    s->rx_done = s->tx_done = s->error = false;
    s->active = true;
#if OPENREF_AUDIO_DATA_FAULT_TEST
    uint8_t *fault_tx = (uint8_t *)tx;
    if (!crc_fault_injected && s->adapter->transfers_completed >= 200u) {
        fault_tx[20] ^= 1u;
        crc_fault_injected = true;
    } else if (!sequence_fault_injected &&
               s->adapter->transfers_completed >= 400u) {
        openref_audio_link_frame_t frame;
        if (openref_audio_link_decode(fault_tx, length, &frame)) {
            frame.sequence++;
            (void)openref_audio_link_encode(&frame, fault_tx, length);
            sequence_fault_injected = true;
        }
    }
#endif
    EUSART_IntClear(AUDIO_EUSART, _EUSART_IF_MASK);
    GPIO_PinOutClear(AUDIO_CS_PORT, AUDIO_CS_PIN);
    if (sl_dma_channel_submit_transfer_p2m(&s->rx, (void *)&AUDIO_EUSART->RXDATA,
            rx, length, SL_DMA_CTRL_SIZE_BYTE, s->rx_desc) != SL_STATUS_OK ||
        sl_dma_channel_submit_transfer_m2p(&s->tx, (void *)tx,
            (void *)&AUDIO_EUSART->TXDATA, length, SL_DMA_CTRL_SIZE_BYTE,
            s->tx_desc) != SL_STATUS_OK) {
        (void)abort_transfer(s);
        return false;
    }
    return true;
}

static bool request_asserted(void *arg)
{
    (void)arg;
    bool asserted = GPIO_PinInGet(AUDIO_REQ_PORT, AUDIO_REQ_PIN) == 0;
#if OPENREF_AUDIO_REQUEST_STALL_TEST
    if (asserted && !request_stall_complete && sdk.adapter != NULL &&
        sdk.adapter->transfers_completed >=
            OPENREF_AUDIO_REQUEST_STALL_AFTER_TRANSFERS) {
        uint32_t now_us = RAIL_GetTime();
        if (!request_stall_started) {
            request_stall_started = true;
            request_stall_started_us = now_us;
        }
        if ((uint32_t)(now_us - request_stall_started_us) <
            OPENREF_AUDIO_REQUEST_STALL_US) {
            return false;
        }
        request_stall_complete = true;
    }
#endif
    return asserted;
}
static bool set_reset(void *arg, bool asserted) { (void)arg; if (asserted) GPIO_PinOutClear(AUDIO_RESET_PORT, AUDIO_RESET_PIN); else GPIO_PinOutSet(AUDIO_RESET_PORT, AUDIO_RESET_PIN); return true; }
static uint32_t clock_us(void *arg) { (void)arg; return RAIL_GetTime(); }

bool openref_audio_fg23_sdk_init(openref_audio_fg23_t *adapter)
{
    EUSART_SpiInit_TypeDef spi = EUSART_SPI_MASTER_INIT_DEFAULT_HF;
    EUSART_SpiAdvancedInit_TypeDef advanced = EUSART_SPI_ADVANCED_INIT_DEFAULT;
    const openref_audio_fg23_config_t config = {
        .reset_hold_us = 10000u,
        .transfer_timeout_us = 2000u,
        .inter_transfer_us = 2000u,
    };
    const openref_audio_fg23_hooks_t hooks = { start_transfer, abort_transfer, request_asserted, set_reset, clock_us, &sdk };
    if (adapter == NULL) return false;
    sdk.adapter = adapter;
    /* NRST is shared with the debugger and push button: only pull it low. */
    GPIO_PinModeSet(AUDIO_RESET_PORT, AUDIO_RESET_PIN, gpioModeWiredAndPullUp, 0);
    GPIO_PinModeSet(AUDIO_CS_PORT, AUDIO_CS_PIN, gpioModePushPull, 1);
    GPIO_PinModeSet(AUDIO_REQ_PORT, AUDIO_REQ_PIN, gpioModeInputPullFilter, 1);
    GPIO_PinModeSet(AUDIO_COPI_PORT, AUDIO_COPI_PIN, gpioModePushPull, 0);
    GPIO_PinModeSet(AUDIO_CIPO_PORT, AUDIO_CIPO_PIN, gpioModeInput, 0);
    GPIO_PinModeSet(AUDIO_SCLK_PORT, AUDIO_SCLK_PIN, gpioModePushPull, 0);
    CMU_ClockEnable(cmuClock_EUSART1, true);
    GPIO->EUSARTROUTE[EUSART_NUM(AUDIO_EUSART)].TXROUTE = (AUDIO_COPI_PORT << _GPIO_EUSART_TXROUTE_PORT_SHIFT) | (AUDIO_COPI_PIN << _GPIO_EUSART_TXROUTE_PIN_SHIFT);
    GPIO->EUSARTROUTE[EUSART_NUM(AUDIO_EUSART)].RXROUTE = (AUDIO_CIPO_PORT << _GPIO_EUSART_RXROUTE_PORT_SHIFT) | (AUDIO_CIPO_PIN << _GPIO_EUSART_RXROUTE_PIN_SHIFT);
    GPIO->EUSARTROUTE[EUSART_NUM(AUDIO_EUSART)].SCLKROUTE = (AUDIO_SCLK_PORT << _GPIO_EUSART_SCLKROUTE_PORT_SHIFT) | (AUDIO_SCLK_PIN << _GPIO_EUSART_SCLKROUTE_PIN_SHIFT);
    GPIO->EUSARTROUTE[EUSART_NUM(AUDIO_EUSART)].ROUTEEN = GPIO_EUSART_ROUTEEN_TXPEN | GPIO_EUSART_ROUTEEN_RXPEN | GPIO_EUSART_ROUTEEN_SCLKPEN;
    spi.bitRate = 8000000u;
    spi.clockMode = eusartClockMode0;
    advanced.autoCsEnable = false;
    advanced.msbFirst = true;
    spi.advancedSettings = &advanced;
    EUSART_SpiInit(AUDIO_EUSART, &spi);
    if (sl_dma_manager_allocate_channel(NULL, &sdk.rx_number) != SL_STATUS_OK ||
        sl_dma_manager_allocate_channel(NULL, &sdk.tx_number) != SL_STATUS_OK ||
        sl_dma_channel_init(&sdk.rx, NULL, sdk.rx_number, dma_done, &sdk) != SL_STATUS_OK ||
        sl_dma_channel_init(&sdk.tx, NULL, sdk.tx_number, dma_done, &sdk) != SL_STATUS_OK ||
        sl_dma_channel_set_peripheral_signal(&sdk.rx, SL_DMA_SIGNAL_EUSART1_RXFL) != SL_STATUS_OK ||
        sl_dma_channel_set_peripheral_signal(&sdk.tx, SL_DMA_SIGNAL_EUSART1_TXFL) != SL_STATUS_OK ||
        sl_dma_channel_descriptor_alloc(&sdk.rx, &sdk.rx_desc) != SL_STATUS_OK ||
        sl_dma_channel_descriptor_alloc(&sdk.tx, &sdk.tx_desc) != SL_STATUS_OK) return false;
    return openref_audio_fg23_init(adapter, &config, hooks);
}

void openref_audio_fg23_sdk_process(void)
{
    if (sdk.active && sdk.error) {
        (void)abort_transfer(&sdk);
        (void)openref_audio_fg23_transfer_complete_isr(sdk.adapter, false);
    } else if (sdk.active && sdk.rx_done && sdk.tx_done &&
        (AUDIO_EUSART->STATUS & EUSART_STATUS_TXC) != 0u) {
        sdk.active = false;
        GPIO_PinOutSet(AUDIO_CS_PORT, AUDIO_CS_PIN);
        bool success = true;
#if OPENREF_AUDIO_DMA_FAILURE_TEST
        if (!dma_failure_injected && sdk.adapter->transfers_completed >= 100u) {
            dma_failure_injected = true;
            success = false;
        }
#endif
        (void)openref_audio_fg23_transfer_complete_isr(sdk.adapter, success);
    }
    if (sdk.adapter != NULL) (void)openref_audio_fg23_process(sdk.adapter);
}
