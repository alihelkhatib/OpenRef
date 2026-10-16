#include <Arduino.h>
#include <string.h>
#ifdef OPENREF_RF_E2E_LC3
#include <lc3.h>
#endif

#if defined(OPENREF_STM32_RF_E2E) && \
    (defined(STM32H563xx) || defined(STM32H723xx))

extern "C" {
#include "openref_audio_transport.h"
}

#ifndef OPENREF_RF_E2E_LOCAL_SOURCE
#error "OPENREF_RF_E2E_LOCAL_SOURCE must be 1 or 2"
#endif
#ifndef OPENREF_RF_E2E_REMOTE_SOURCE
#error "OPENREF_RF_E2E_REMOTE_SOURCE must be 1 or 2"
#endif
#ifndef OPENREF_RF_E2E_FRAMES
#define OPENREF_RF_E2E_FRAMES 500u
#endif

static constexpr uint32_t kWarmupUs = 5000000u;
static constexpr uint32_t kFrameIntervalUs = 20000u;
static constexpr uint32_t kRequestReleaseUs = 500u;
static constexpr uint32_t kRunTimeoutUs =
    OPENREF_RF_E2E_FRAMES * kFrameIntervalUs + 10000000u;

#if defined(STM32H563xx)
__attribute__((section(".openref_dma"), aligned(32)))
#else
__attribute__((aligned(32)))
#endif
static uint8_t spi_tx[OPENREF_AUDIO_LINK_FRAME_BYTES];
#if defined(STM32H563xx)
__attribute__((section(".openref_dma"), aligned(32)))
#else
__attribute__((aligned(32)))
#endif
static uint8_t spi_rx[OPENREF_AUDIO_LINK_FRAME_BYTES];

static SPI_HandleTypeDef spi;
static DMA_HandleTypeDef dma_tx;
static DMA_HandleTypeDef dma_rx;
static openref_audio_transport_t transport;
static volatile bool transfer_done;
static volatile bool transfer_error;
static bool transfer_active;
static bool prepared_audio;
static bool request_low;
static uint32_t boot_us;
static uint32_t next_frame_us;
static uint32_t release_until_us;
static uint32_t local_sequence;
static uint32_t local_sent;
static uint32_t remote_received;
static uint32_t remote_corrupt;
static uint32_t remote_gaps;
static uint32_t spi_errors;
static uint32_t arm_errors;
static uint16_t last_remote_sequence;
static bool remote_sequence_valid;
static bool terminal_reported;
static uint32_t request_started_us;
static uint32_t maximum_spi_us;
static uint64_t spi_latency_sum_us;
static uint32_t spi_latency_samples;
static uint32_t spi_latency_histogram[6];
static uint32_t last_remote_arrival_us;
static uint32_t maximum_jitter_us;
static uint64_t jitter_sum_us;
static uint32_t jitter_samples;
static uint32_t deadline_misses;
#ifdef OPENREF_RF_E2E_LC3
static lc3_encoder_mem_16k_t encoder_memory;
static lc3_decoder_mem_16k_t decoder_memory;
static lc3_encoder_t encoder;
static lc3_decoder_t decoder;
static int16_t lc3_pcm[160];
static uint32_t lc3_decoded;
static uint32_t lc3_errors;
static uint32_t lc3_checksum = 2166136261u;
#endif

static uint8_t payload_byte(uint16_t sequence, uint32_t index, uint8_t source)
{
    return (uint8_t)((sequence * 29u + index * 17u + source * 37u) & 0xffu);
}

static void record_spi_latency(uint32_t latency_us)
{
    spi_latency_samples++;
    spi_latency_sum_us += latency_us;
    uint32_t bucket = latency_us < 1000u ? 0u :
        latency_us < 2000u ? 1u : latency_us < 5000u ? 2u :
        latency_us < 10000u ? 3u : latency_us < 20000u ? 4u : 5u;
    spi_latency_histogram[bucket]++;
}

static void set_request(bool asserted)
{
    HAL_GPIO_WritePin(GPIOE, GPIO_PIN_13,
                      asserted ? GPIO_PIN_RESET : GPIO_PIN_SET);
    request_low = asserted;
    if (asserted) request_started_us = micros();
}

static void gpio_alternate(GPIO_TypeDef *port, uint32_t pins, uint32_t alternate)
{
    GPIO_InitTypeDef gpio = {};
    gpio.Pin = pins;
    gpio.Mode = GPIO_MODE_AF_PP;
    gpio.Pull = GPIO_NOPULL;
    gpio.Speed = GPIO_SPEED_FREQ_VERY_HIGH;
    gpio.Alternate = alternate;
    HAL_GPIO_Init(port, &gpio);
}

#if defined(STM32H563xx)
static void dma_init(DMA_HandleTypeDef *dma, DMA_Channel_TypeDef *channel,
                     uint32_t request, uint32_t direction)
{
    memset(dma, 0, sizeof(*dma));
    dma->Instance = channel;
    dma->Init.Request = request;
    dma->Init.BlkHWRequest = DMA_BREQ_SINGLE_BURST;
    dma->Init.Direction = direction;
    dma->Init.SrcInc = direction == DMA_MEMORY_TO_PERIPH ?
        DMA_SINC_INCREMENTED : DMA_SINC_FIXED;
    dma->Init.DestInc = direction == DMA_PERIPH_TO_MEMORY ?
        DMA_DINC_INCREMENTED : DMA_DINC_FIXED;
    dma->Init.SrcDataWidth = DMA_SRC_DATAWIDTH_BYTE;
    dma->Init.DestDataWidth = DMA_DEST_DATAWIDTH_BYTE;
    dma->Init.Priority = DMA_HIGH_PRIORITY;
    dma->Init.SrcBurstLength = 1u;
    dma->Init.DestBurstLength = 1u;
    dma->Init.TransferAllocatedPort = DMA_SRC_ALLOCATED_PORT0 |
                                      DMA_DEST_ALLOCATED_PORT1;
    dma->Init.TransferEventMode = DMA_TCEM_BLOCK_TRANSFER;
    dma->Init.Mode = DMA_NORMAL;
}
#else
static void dma_init(DMA_HandleTypeDef *dma, DMA_Stream_TypeDef *stream,
                     uint32_t request, uint32_t direction)
{
    memset(dma, 0, sizeof(*dma));
    dma->Instance = stream;
    dma->Init.Request = request;
    dma->Init.Direction = direction;
    dma->Init.PeriphInc = DMA_PINC_DISABLE;
    dma->Init.MemInc = DMA_MINC_ENABLE;
    dma->Init.PeriphDataAlignment = DMA_PDATAALIGN_BYTE;
    dma->Init.MemDataAlignment = DMA_MDATAALIGN_BYTE;
    dma->Init.Mode = DMA_NORMAL;
    dma->Init.Priority = DMA_PRIORITY_HIGH;
    dma->Init.FIFOMode = DMA_FIFOMODE_DISABLE;
    dma->Init.FIFOThreshold = DMA_FIFO_THRESHOLD_FULL;
    dma->Init.MemBurst = DMA_MBURST_SINGLE;
    dma->Init.PeriphBurst = DMA_PBURST_SINGLE;
}
#endif

static bool spi_init(void)
{
    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_GPIOB_CLK_ENABLE();
    __HAL_RCC_GPIOE_CLK_ENABLE();
#if defined(STM32H563xx)
    __HAL_RCC_GPIOG_CLK_ENABLE();
    __HAL_RCC_GPDMA1_CLK_ENABLE();
#else
    __HAL_RCC_DMA1_CLK_ENABLE();
#endif
    __HAL_RCC_SPI1_CLK_ENABLE();

    gpio_alternate(GPIOA, GPIO_PIN_5, GPIO_AF5_SPI1);
    gpio_alternate(GPIOB, GPIO_PIN_5, GPIO_AF5_SPI1);
#if defined(STM32H563xx)
    gpio_alternate(GPIOG, GPIO_PIN_9 | GPIO_PIN_10, GPIO_AF5_SPI1);
    dma_init(&dma_tx, GPDMA1_Channel2, GPDMA1_REQUEST_SPI1_TX,
             DMA_MEMORY_TO_PERIPH);
    dma_init(&dma_rx, GPDMA1_Channel3, GPDMA1_REQUEST_SPI1_RX,
             DMA_PERIPH_TO_MEMORY);
    if (HAL_DMA_Init(&dma_tx) != HAL_OK ||
        HAL_DMA_ConfigChannelAttributes(&dma_tx, DMA_CHANNEL_NPRIV) != HAL_OK ||
        HAL_DMA_Init(&dma_rx) != HAL_OK ||
        HAL_DMA_ConfigChannelAttributes(&dma_rx, DMA_CHANNEL_NPRIV) != HAL_OK) {
        return false;
    }
#else
    gpio_alternate(GPIOA, GPIO_PIN_4 | GPIO_PIN_6, GPIO_AF5_SPI1);
    dma_init(&dma_tx, DMA1_Stream1, DMA_REQUEST_SPI1_TX, DMA_MEMORY_TO_PERIPH);
    dma_init(&dma_rx, DMA1_Stream0, DMA_REQUEST_SPI1_RX, DMA_PERIPH_TO_MEMORY);
    if (HAL_DMA_Init(&dma_tx) != HAL_OK || HAL_DMA_Init(&dma_rx) != HAL_OK) {
        return false;
    }
#endif

    HAL_GPIO_WritePin(GPIOE, GPIO_PIN_13, GPIO_PIN_SET);
    GPIO_InitTypeDef request = {};
    request.Pin = GPIO_PIN_13;
    request.Mode = GPIO_MODE_OUTPUT_OD;
    request.Pull = GPIO_PULLUP;
    request.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOE, &request);

    memset(&spi, 0, sizeof(spi));
    spi.Instance = SPI1;
    spi.Init.Mode = SPI_MODE_SLAVE;
    spi.Init.Direction = SPI_DIRECTION_2LINES;
    spi.Init.DataSize = SPI_DATASIZE_8BIT;
    spi.Init.CLKPolarity = SPI_POLARITY_LOW;
    spi.Init.CLKPhase = SPI_PHASE_1EDGE;
    spi.Init.NSS = SPI_NSS_HARD_INPUT;
    spi.Init.FirstBit = SPI_FIRSTBIT_MSB;
    spi.Init.TIMode = SPI_TIMODE_DISABLE;
    spi.Init.CRCCalculation = SPI_CRCCALCULATION_DISABLE;
    spi.Init.CRCPolynomial = 7u;
    spi.Init.CRCLength = SPI_CRC_LENGTH_DATASIZE;
    spi.Init.NSSPMode = SPI_NSS_PULSE_DISABLE;
    spi.Init.NSSPolarity = SPI_NSS_POLARITY_LOW;
    spi.Init.FifoThreshold = SPI_FIFO_THRESHOLD_01DATA;
    spi.Init.TxCRCInitializationPattern = SPI_CRC_INITIALIZATION_ALL_ZERO_PATTERN;
    spi.Init.RxCRCInitializationPattern = SPI_CRC_INITIALIZATION_ALL_ZERO_PATTERN;
    spi.Init.MasterSSIdleness = SPI_MASTER_SS_IDLENESS_00CYCLE;
    spi.Init.MasterInterDataIdleness = SPI_MASTER_INTERDATA_IDLENESS_00CYCLE;
    spi.Init.MasterReceiverAutoSusp = SPI_MASTER_RX_AUTOSUSP_DISABLE;
    spi.Init.MasterKeepIOState = SPI_MASTER_KEEP_IO_STATE_DISABLE;
    spi.Init.IOSwap = SPI_IO_SWAP_DISABLE;
#if defined(STM32H563xx)
    spi.Init.ReadyMasterManagement = SPI_RDY_MASTER_MANAGEMENT_INTERNALLY;
    spi.Init.ReadyPolarity = SPI_RDY_POLARITY_HIGH;
#endif
    spi.hdmatx = &dma_tx;
    spi.hdmarx = &dma_rx;
    dma_tx.Parent = &spi;
    dma_rx.Parent = &spi;
    if (HAL_SPI_Init(&spi) != HAL_OK) return false;

#if defined(STM32H563xx)
    HAL_NVIC_SetPriority(GPDMA1_Channel2_IRQn, 5u, 0u);
    HAL_NVIC_SetPriority(GPDMA1_Channel3_IRQn, 5u, 0u);
    HAL_NVIC_EnableIRQ(GPDMA1_Channel2_IRQn);
    HAL_NVIC_EnableIRQ(GPDMA1_Channel3_IRQn);
#else
    HAL_NVIC_SetPriority(DMA1_Stream0_IRQn, 5u, 0u);
    HAL_NVIC_SetPriority(DMA1_Stream1_IRQn, 5u, 0u);
    HAL_NVIC_EnableIRQ(DMA1_Stream0_IRQn);
    HAL_NVIC_EnableIRQ(DMA1_Stream1_IRQn);
#endif
    HAL_NVIC_SetPriority(SPI1_IRQn, 5u, 0u);
    HAL_NVIC_EnableIRQ(SPI1_IRQn);
    return true;
}

static bool arm_transfer(void)
{
    prepared_audio = transport.audio_tx.count != 0u;
    if (!openref_audio_transport_prepare_tx(&transport, micros(), spi_tx)) {
        arm_errors++;
        return false;
    }
    memset(spi_rx, 0, sizeof(spi_rx));
    transfer_done = false;
    transfer_error = false;
    __DMB();
    if (HAL_SPI_TransmitReceive_DMA(&spi, spi_tx, spi_rx,
                                    OPENREF_AUDIO_LINK_FRAME_BYTES) != HAL_OK) {
        arm_errors++;
        return false;
    }
    transfer_active = true;
    return true;
}

static void queue_local(uint16_t sequence)
{
    openref_audio_link_frame_t frame = {
        .kind = OPENREF_AUDIO_LINK_LOCAL_AUDIO,
        .source_id = OPENREF_RF_E2E_LOCAL_SOURCE,
        .flags = OPENREF_AUDIO_LINK_FLAG_FRAME_0_VALID |
                 OPENREF_AUDIO_LINK_FLAG_FRAME_1_VALID,
        .sequence = sequence,
        .timestamp_us = micros(),
    };
    for (uint32_t i = 0u; i < OPENREF_AUDIO_LINK_PAYLOAD_BYTES; i++) {
        frame.payload[i] = payload_byte(sequence, i, OPENREF_RF_E2E_LOCAL_SOURCE);
    }
#ifdef OPENREF_RF_E2E_LC3
    for (uint32_t half = 0u; half < 2u; half++) {
        for (uint32_t i = 0u; i < 160u; i++) {
            lc3_pcm[i] = (int16_t)(((uint32_t)sequence * 977u + half * 313u +
                i * 37u + OPENREF_RF_E2E_LOCAL_SOURCE * 101u) & 0xffffu);
        }
        if (lc3_encode(encoder, LC3_PCM_FORMAT_S16, lc3_pcm, 1, 40,
                       &frame.payload[half * 40u]) != 0) {
            lc3_errors++;
            return;
        }
    }
#endif
    (void)openref_audio_transport_queue(&transport, &frame);
}

static void consume_remote(void)
{
    openref_audio_link_frame_t frame;
    while (openref_audio_transport_pop_audio(&transport, &frame)) {
        bool valid = frame.kind == OPENREF_AUDIO_LINK_REMOTE_AUDIO &&
            frame.source_id == OPENREF_RF_E2E_REMOTE_SOURCE &&
            (frame.flags & (OPENREF_AUDIO_LINK_FLAG_FRAME_0_VALID |
                            OPENREF_AUDIO_LINK_FLAG_FRAME_1_VALID)) ==
                (OPENREF_AUDIO_LINK_FLAG_FRAME_0_VALID |
                 OPENREF_AUDIO_LINK_FLAG_FRAME_1_VALID);
#ifndef OPENREF_RF_E2E_LC3
        for (uint32_t i = 0u; i < OPENREF_AUDIO_LINK_PAYLOAD_BYTES; i++) {
            if (frame.payload[i] != payload_byte(
                    frame.sequence, i, OPENREF_RF_E2E_REMOTE_SOURCE)) {
                valid = false;
            }
        }
#endif
        if (remote_sequence_valid &&
            frame.sequence != (uint16_t)(last_remote_sequence + 1u)) {
            remote_gaps++;
        }
        last_remote_sequence = frame.sequence;
        remote_sequence_valid = true;
        uint32_t arrival_us = micros();
        if (last_remote_arrival_us != 0u) {
            uint32_t interval = arrival_us - last_remote_arrival_us;
            uint32_t jitter = interval > kFrameIntervalUs ?
                interval - kFrameIntervalUs : kFrameIntervalUs - interval;
            jitter_sum_us += jitter;
            jitter_samples++;
            if (jitter > maximum_jitter_us) maximum_jitter_us = jitter;
        }
        last_remote_arrival_us = arrival_us;
        remote_received++;
        if (!valid) remote_corrupt++;
#ifdef OPENREF_RF_E2E_LC3
        for (uint32_t half = 0u; half < 2u; half++) {
            if (lc3_decode(decoder, &frame.payload[half * 40u], 40,
                           LC3_PCM_FORMAT_S16, lc3_pcm, 1) < 0) {
                lc3_errors++;
                continue;
            }
            lc3_decoded++;
            for (uint32_t i = 0u; i < 160u; i++) {
                lc3_checksum = (lc3_checksum ^ (uint16_t)lc3_pcm[i]) * 16777619u;
            }
        }
#endif
    }
}

extern "C" void HAL_SPI_TxRxCpltCallback(SPI_HandleTypeDef *handle)
{
    if (handle == &spi) transfer_done = true;
}
extern "C" void HAL_SPI_ErrorCallback(SPI_HandleTypeDef *handle)
{
    if (handle == &spi) transfer_error = true;
}
#if defined(STM32H563xx)
extern "C" void GPDMA1_Channel2_IRQHandler(void) { HAL_DMA_IRQHandler(&dma_tx); }
extern "C" void GPDMA1_Channel3_IRQHandler(void) { HAL_DMA_IRQHandler(&dma_rx); }
#else
extern "C" void DMA1_Stream0_IRQHandler(void) { HAL_DMA_IRQHandler(&dma_rx); }
extern "C" void DMA1_Stream1_IRQHandler(void) { HAL_DMA_IRQHandler(&dma_tx); }
#endif
extern "C" void SPI1_IRQHandler(void) { HAL_SPI_IRQHandler(&spi); }

static void report(const char *status)
{
    Serial.print("OPENREF_RF_E2E status="); Serial.print(status);
    Serial.print(" local_source="); Serial.print(OPENREF_RF_E2E_LOCAL_SOURCE);
    Serial.print(" local_sent="); Serial.print(local_sent);
    Serial.print(" remote_source="); Serial.print(OPENREF_RF_E2E_REMOTE_SOURCE);
    Serial.print(" remote_received="); Serial.print(remote_received);
    Serial.print(" remote_corrupt="); Serial.print(remote_corrupt);
    Serial.print(" remote_gaps="); Serial.print(remote_gaps);
    Serial.print(" spi_malformed="); Serial.print(transport.malformed_frames);
    Serial.print(" spi_sequence_gaps="); Serial.print(transport.sequence_gaps);
    Serial.print(" tx_overruns="); Serial.print(transport.audio_tx.overruns);
    Serial.print(" rx_overruns="); Serial.print(transport.audio_rx.overruns);
    Serial.print(" spi_errors="); Serial.print(spi_errors);
    Serial.print(" arm_errors="); Serial.println(arm_errors);
    Serial.print("OPENREF_RF_E2E_METRICS max_spi_us="); Serial.print(maximum_spi_us);
    Serial.print(" max_jitter_us="); Serial.print(maximum_jitter_us);
    Serial.print(" mean_jitter_us="); Serial.print(jitter_samples == 0u ? 0u :
        (uint32_t)(jitter_sum_us / jitter_samples));
    Serial.print(" deadline_misses="); Serial.print(deadline_misses);
    Serial.print(" idle_transactions="); Serial.print(transport.idle_transactions);
    Serial.print(" packet_loss="); Serial.println(OPENREF_RF_E2E_FRAMES > remote_received ?
        OPENREF_RF_E2E_FRAMES - remote_received : 0u);
    Serial.print("OPENREF_RF_E2E_SPI_LATENCY samples="); Serial.print(spi_latency_samples);
    Serial.print(" mean_us="); Serial.print(spi_latency_samples == 0u ? 0u :
        (uint32_t)(spi_latency_sum_us / spi_latency_samples));
    Serial.print(" lt1ms="); Serial.print(spi_latency_histogram[0]);
    Serial.print(" ms1to2="); Serial.print(spi_latency_histogram[1]);
    Serial.print(" ms2to5="); Serial.print(spi_latency_histogram[2]);
    Serial.print(" ms5to10="); Serial.print(spi_latency_histogram[3]);
    Serial.print(" ms10to20="); Serial.print(spi_latency_histogram[4]);
    Serial.print(" ge20ms="); Serial.println(spi_latency_histogram[5]);
#ifdef OPENREF_RF_E2E_LC3
    Serial.print("OPENREF_RF_E2E_LC3 decoded="); Serial.print(lc3_decoded);
    Serial.print(" errors="); Serial.print(lc3_errors);
    Serial.print(" checksum="); Serial.println(lc3_checksum);
#endif
}

void setup(void)
{
    Serial.begin(115200);
    delay(500);
#if defined(STM32H723xx)
    SCB_DisableDCache();
#endif
    openref_audio_transport_init(&transport);
#ifdef OPENREF_RF_E2E_LC3
    encoder = lc3_setup_encoder(10000, 16000, 0, &encoder_memory);
    decoder = lc3_setup_decoder(10000, 16000, 0, &decoder_memory);
    if (encoder == nullptr || decoder == nullptr) {
        lc3_errors++;
        report("INIT_FAIL");
        terminal_reported = true;
        return;
    }
#endif
    if (!spi_init() || !arm_transfer()) {
        report("INIT_FAIL");
        terminal_reported = true;
        return;
    }
    boot_us = micros();
    next_frame_us = boot_us + kWarmupUs;
    report("ARMED");
}

void loop(void)
{
    if (terminal_reported) return;
    uint32_t now = micros();
    if (transfer_error) {
        transfer_error = false;
        transfer_active = false;
        spi_errors++;
        set_request(false);
        (void)HAL_SPI_Abort(&spi);
        (void)arm_transfer();
        release_until_us = now + kRequestReleaseUs;
    }
    if (transfer_done) {
        transfer_done = false;
        transfer_active = false;
        bool locally_requested = request_low;
        uint32_t spi_us = locally_requested ? now - request_started_us : 0u;
        set_request(false);
        if (locally_requested && prepared_audio) {
            if (spi_us > maximum_spi_us) maximum_spi_us = spi_us;
            record_spi_latency(spi_us);
        }
        if (prepared_audio) local_sent++;
        if (!openref_audio_transport_accept_rx(&transport, spi_rx)) {
            spi_errors++;
        }
        consume_remote();
        (void)arm_transfer();
        release_until_us = now + kRequestReleaseUs;
    }

    if ((int32_t)(now - next_frame_us) >= 0 &&
        local_sequence < OPENREF_RF_E2E_FRAMES) {
        if ((uint32_t)(now - next_frame_us) >= kFrameIntervalUs) deadline_misses++;
        queue_local((uint16_t)local_sequence++);
        next_frame_us += kFrameIntervalUs;
    }
    if (!request_low && (int32_t)(now - release_until_us) >= 0 &&
        (prepared_audio || transport.audio_tx.count != 0u)) {
        set_request(true);
    }

    bool counters_clean = remote_corrupt == 0u && remote_gaps == 0u &&
        transport.malformed_frames == 0u && transport.sequence_gaps == 0u &&
        transport.audio_tx.overruns == 0u && transport.audio_rx.overruns == 0u &&
        spi_errors == 0u && arm_errors == 0u
#ifdef OPENREF_RF_E2E_LC3
        && lc3_errors == 0u && lc3_decoded >= OPENREF_RF_E2E_FRAMES * 2u
#endif
        ;
    if (local_sent >= OPENREF_RF_E2E_FRAMES &&
        remote_received >= OPENREF_RF_E2E_FRAMES) {
        report(counters_clean ? "PASS" : "FAIL");
        terminal_reported = true;
    } else if ((int32_t)(now - (boot_us + kWarmupUs)) >= 0 &&
               (uint32_t)(now - (boot_us + kWarmupUs)) > kRunTimeoutUs) {
        report("TIMEOUT");
        terminal_reported = true;
    }
}

#endif
