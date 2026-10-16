#include <Arduino.h>
#include <lc3.h>
#include <string.h>

#if defined(OPENREF_H563_PRODUCTION) && defined(STM32H563xx)

extern "C" {
#include "openref_audio_benchmark.h"
#include "openref_audio_transport.h"
void *_sbrk(ptrdiff_t increment);
extern uint32_t _estack;
}

#ifndef OPENREF_TARGET
#define OPENREF_TARGET "NUCLEO-H563ZI"
#endif
#ifndef OPENREF_FIRMWARE_COMMIT
#define OPENREF_FIRMWARE_COMMIT "unknown"
#endif
#ifndef OPENREF_WARMUP_BLOCKS
#define OPENREF_WARMUP_BLOCKS OPENREF_AUDIO_BENCHMARK_DEFAULT_WARMUP_BLOCKS
#endif
#ifndef OPENREF_MEASURED_BLOCKS
#define OPENREF_MEASURED_BLOCKS OPENREF_AUDIO_BENCHMARK_DEFAULT_MEASURED_BLOCKS
#endif
#ifndef OPENREF_STACK_PROBE_BYTES
#define OPENREF_STACK_PROBE_BYTES 32768u
#endif
#ifndef OPENREF_SPI_EXTERNAL_LOOPBACK
#define OPENREF_SPI_EXTERNAL_LOOPBACK 0
#endif
#ifndef OPENREF_SPI_EXTERNAL_CONTROLLER
#define OPENREF_SPI_EXTERNAL_CONTROLLER 0
#endif
#ifndef OPENREF_EXPECTED_SPI_TRANSFERS
#define OPENREF_EXPECTED_SPI_TRANSFERS 0u
#endif
#ifndef OPENREF_SPI_PROTOCOL_TEST
#define OPENREF_SPI_PROTOCOL_TEST 0
#endif
#ifndef OPENREF_SPI_REQUEST_TEST
#define OPENREF_SPI_REQUEST_TEST 0
#endif
#ifndef OPENREF_SPI_TRANSFER_TIMEOUT_US
#define OPENREF_SPI_TRANSFER_TIMEOUT_US 2500u
#endif
#ifndef OPENREF_SPI_REQUEST_RELEASE_US
#define OPENREF_SPI_REQUEST_RELEASE_US 500u
#endif
#ifndef OPENREF_SPI_EXPECT_TIMEOUT_RECOVERY
#define OPENREF_SPI_EXPECT_TIMEOUT_RECOVERY 0
#endif
#ifndef OPENREF_EXPECTED_CORRUPTED_BUFFERS
#define OPENREF_EXPECTED_CORRUPTED_BUFFERS 0u
#endif
#ifndef OPENREF_EXPECTED_STALE_BUFFERS
#define OPENREF_EXPECTED_STALE_BUFFERS 0u
#endif
#ifndef OPENREF_EXPECTED_SPI_QUEUE_OVERFLOWS
#define OPENREF_EXPECTED_SPI_QUEUE_OVERFLOWS 0u
#endif
#ifndef OPENREF_SPI_QUEUE_PRESSURE_TEST
#define OPENREF_SPI_QUEUE_PRESSURE_TEST 0
#endif
#ifndef OPENREF_STM32_ARDUINO_HEADER_LINK
#define OPENREF_STM32_ARDUINO_HEADER_LINK 0
#endif
#ifndef OPENREF_STM32_REQUEST_D3
#define OPENREF_STM32_REQUEST_D3 0
#endif

static constexpr uint32_t kAudioHalfSamples = OPENREF_AUDIO_FRAME_SAMPLES * 2u;
static constexpr uint32_t kAudioDmaSamples = kAudioHalfSamples * 2u;
static constexpr uint32_t kSpiBytes = 98u;
static constexpr uint32_t kStackPattern = 0xa55aa55au;

static lc3_encoder_mem_16k_t encoder_memory;
static lc3_decoder_mem_16k_t decoder_memory[OPENREF_AUDIO_REMOTE_SOURCES];
static lc3_encoder_t encoder;
static lc3_decoder_t decoders[OPENREF_AUDIO_REMOTE_SOURCES];
static openref_audio_benchmark_t benchmark;
#if OPENREF_SPI_PROTOCOL_TEST
static openref_audio_transport_t spi_transport;
static bool spi_protocol_started;
#endif

__attribute__((section(".openref_dma"), aligned(32)))
static int16_t audio_rx_dma[kAudioDmaSamples];
__attribute__((section(".openref_dma"), aligned(32)))
static int16_t audio_tx_dma[kAudioDmaSamples];
__attribute__((section(".openref_dma"), aligned(32)))
static uint8_t spi_tx_dma[kSpiBytes];
__attribute__((section(".openref_dma"), aligned(32)))
static uint8_t spi_rx_dma[kSpiBytes];

__attribute__((aligned(32))) static DMA_NodeTypeDef sai_tx_node;
__attribute__((aligned(32))) static DMA_NodeTypeDef sai_rx_node;
static DMA_QListTypeDef sai_tx_queue;
static DMA_QListTypeDef sai_rx_queue;
static DMA_HandleTypeDef dma_sai_tx;
static DMA_HandleTypeDef dma_sai_rx;
static DMA_HandleTypeDef dma_spi_tx;
static DMA_HandleTypeDef dma_spi_rx;
static SAI_HandleTypeDef sai_tx;
static SAI_HandleTypeDef sai_rx;
static SPI_HandleTypeDef spi;

struct production_stats_t {
    volatile uint32_t audio_rx_events;
    volatile uint32_t audio_tx_events;
    volatile uint32_t audio_errors;
    volatile uint32_t rx_overruns;
    volatile uint32_t tx_underruns;
    volatile uint32_t spi_errors;
    volatile uint32_t spi_queue_overflows;
    volatile uint32_t corrupted_buffers;
    volatile uint32_t stale_buffers;
    volatile uint32_t spi_transfers;
    volatile uint32_t spi_timeouts;
    volatile uint32_t spi_recoveries;
    volatile uint32_t maximum_spi_transaction_us;
    volatile uint32_t spi_pending;
    volatile uint32_t spi_completion_pending;
    uint32_t rx_consumed;
    uint32_t maximum_jitter_us;
    uint64_t jitter_sum_us;
    uint32_t last_block_us;
    uint32_t stack_high_water_bytes;
};

static production_stats_t stats;
static volatile uint32_t tx_generation[2] = {1u, 1u};
static volatile uint32_t tx_consumed_generation[2];
static volatile uint32_t spi_sequence;
#if OPENREF_SPI_EXTERNAL_CONTROLLER
static volatile uint32_t spi_recovery_pending;
static uint32_t spi_started_us;
static bool spi_tx_prepared;
static bool spi_rearm_pending;
static uint32_t spi_rearm_not_before_us;
#if OPENREF_SPI_QUEUE_PRESSURE_TEST
static uint32_t spi_queue_pressure_frames;
static bool spi_queue_pressure_complete;
#endif
#endif
static uint32_t decode_checksum = 2166136261u;
static uint32_t *stack_probe_bottom;
static uint32_t *stack_probe_top;
#if OPENREF_SPI_EXTERNAL_CONTROLLER
static void set_audio_request(bool asserted);
#endif

static void increment_saturating(volatile uint32_t *value)
{
    if (*value != UINT32_MAX) {
        (*value)++;
    }
}

static bool codec_encode(void *, const int16_t *pcm, uint8_t *frame)
{
    return lc3_encode(encoder, LC3_PCM_FORMAT_S16, pcm, 1,
                      OPENREF_AUDIO_CODEC_FRAME_BYTES, frame) == 0;
}

static bool codec_decode(void *, uint8_t decoder_index, const uint8_t *frame,
                         bool use_plc, int16_t *pcm)
{
    if (decoder_index >= OPENREF_AUDIO_REMOTE_SOURCES) {
        return false;
    }
    int result = lc3_decode(decoders[decoder_index], use_plc ? nullptr : frame,
                            OPENREF_AUDIO_CODEC_FRAME_BYTES,
                            LC3_PCM_FORMAT_S16, pcm, 1);
    if (result < 0) {
        return false;
    }
    uint32_t checksum = decode_checksum;
    for (size_t i = 0; i < OPENREF_AUDIO_FRAME_SAMPLES; i++) {
        checksum = (checksum ^ (uint16_t)pcm[i]) * 16777619u;
    }
    decode_checksum = checksum;
    return true;
}

static uint32_t clock_us(void *)
{
    return micros();
}

static void mixed_output(void *, const int16_t *pcm)
{
    uint32_t completed = stats.rx_consumed;
    uint32_t half = completed == 0u ? 1u : ((completed - 1u) & 1u);
    int16_t *destination = &audio_tx_dma[half * kAudioHalfSamples];
    for (uint32_t i = 0; i < OPENREF_AUDIO_FRAME_SAMPLES; i++) {
        destination[2u * i] = pcm[i];
        destination[2u * i + 1u] = pcm[i];
    }
    __DMB();
    tx_generation[half]++;
}

static bool codec_init()
{
    encoder = lc3_setup_encoder(OPENREF_AUDIO_BLOCK_INTERVAL_US,
                                OPENREF_AUDIO_SAMPLE_RATE_HZ, 0,
                                &encoder_memory);
    for (size_t i = 0; i < OPENREF_AUDIO_REMOTE_SOURCES; i++) {
        decoders[i] = lc3_setup_decoder(OPENREF_AUDIO_BLOCK_INTERVAL_US,
                                        OPENREF_AUDIO_SAMPLE_RATE_HZ, 0,
                                        &decoder_memory[i]);
        if (decoders[i] == nullptr) {
            return false;
        }
    }
    return encoder != nullptr;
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

static void dma_node_defaults(DMA_NodeConfTypeDef *node, uint32_t request,
                              uint32_t direction, uint32_t source,
                              uint32_t destination)
{
    memset(node, 0, sizeof(*node));
    node->NodeType = DMA_GPDMA_LINEAR_NODE;
    node->Init.Request = request;
    node->Init.BlkHWRequest = DMA_BREQ_SINGLE_BURST;
    node->Init.Direction = direction;
    node->Init.SrcInc = direction == DMA_MEMORY_TO_PERIPH ?
        DMA_SINC_INCREMENTED : DMA_SINC_FIXED;
    node->Init.DestInc = direction == DMA_PERIPH_TO_MEMORY ?
        DMA_DINC_INCREMENTED : DMA_DINC_FIXED;
    node->Init.SrcDataWidth = DMA_SRC_DATAWIDTH_HALFWORD;
    node->Init.DestDataWidth = DMA_DEST_DATAWIDTH_HALFWORD;
    node->Init.Priority = DMA_HIGH_PRIORITY;
    node->Init.SrcBurstLength = 1u;
    node->Init.DestBurstLength = 1u;
    node->Init.TransferAllocatedPort = DMA_SRC_ALLOCATED_PORT0 |
                                       DMA_DEST_ALLOCATED_PORT1;
    node->Init.TransferEventMode = DMA_TCEM_BLOCK_TRANSFER;
    node->Init.Mode = DMA_NORMAL;
    node->TriggerConfig.TriggerPolarity = DMA_TRIG_POLARITY_MASKED;
    node->DataHandlingConfig.DataExchange = DMA_EXCHANGE_NONE;
    node->DataHandlingConfig.DataAlignment = DMA_DATA_RIGHTALIGN_ZEROPADDED;
    node->SrcAddress = source;
    node->DstAddress = destination;
    node->DataSize = kAudioDmaSamples * sizeof(int16_t);
}

static bool circular_dma_init(DMA_HandleTypeDef *dma, DMA_Channel_TypeDef *channel,
                              DMA_QListTypeDef *queue, DMA_NodeTypeDef *node,
                              DMA_NodeConfTypeDef *configuration)
{
    memset(dma, 0, sizeof(*dma));
    memset(queue, 0, sizeof(*queue));
    dma->Instance = channel;
    dma->InitLinkedList.Priority = DMA_HIGH_PRIORITY;
    dma->InitLinkedList.LinkStepMode = DMA_LSM_FULL_EXECUTION;
    dma->InitLinkedList.LinkAllocatedPort = DMA_LINK_ALLOCATED_PORT1;
    dma->InitLinkedList.TransferEventMode = DMA_TCEM_EACH_LL_ITEM_TRANSFER;
    dma->InitLinkedList.LinkedListMode = DMA_LINKEDLIST_CIRCULAR;
    if (HAL_DMAEx_List_Init(dma) != HAL_OK ||
        HAL_DMA_ConfigChannelAttributes(dma, DMA_CHANNEL_NPRIV) != HAL_OK ||
        HAL_DMAEx_List_BuildNode(configuration, node) != HAL_OK ||
        HAL_DMAEx_List_InsertNode_Tail(queue, node) != HAL_OK ||
        HAL_DMAEx_List_SetCircularMode(queue) != HAL_OK ||
        HAL_DMAEx_List_LinkQ(dma, queue) != HAL_OK) {
        return false;
    }
    return true;
}

static void normal_dma_defaults(DMA_HandleTypeDef *dma,
                                DMA_Channel_TypeDef *channel,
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
    dma->Init.Priority = DMA_LOW_PRIORITY_HIGH_WEIGHT;
    dma->Init.SrcBurstLength = 1u;
    dma->Init.DestBurstLength = 1u;
    dma->Init.TransferAllocatedPort = DMA_SRC_ALLOCATED_PORT0 |
                                      DMA_DEST_ALLOCATED_PORT1;
    dma->Init.TransferEventMode = DMA_TCEM_BLOCK_TRANSFER;
    dma->Init.Mode = DMA_NORMAL;
}

static bool peripherals_init()
{
    __HAL_RCC_GPIOA_CLK_ENABLE();
#if OPENREF_SPI_EXTERNAL_CONTROLLER
    __HAL_RCC_GPIOB_CLK_ENABLE();
    __HAL_RCC_GPIOG_CLK_ENABLE();
#if OPENREF_STM32_ARDUINO_HEADER_LINK
    __HAL_RCC_GPIOD_CLK_ENABLE();
#endif
#endif
    __HAL_RCC_GPIOE_CLK_ENABLE();
    __HAL_RCC_GPDMA1_CLK_ENABLE();
    __HAL_RCC_SAI1_CLK_ENABLE();
    __HAL_RCC_SPI1_CLK_ENABLE();

    RCC_PeriphCLKInitTypeDef clocks = {};
    clocks.PeriphClockSelection = RCC_PERIPHCLK_SAI1;
    clocks.Sai1ClockSelection = RCC_SAI1CLKSOURCE_PLL3P;
    clocks.PLL3.PLL3Source = RCC_PLL3_SOURCE_HSE;
    clocks.PLL3.PLL3M = 5u;
    clocks.PLL3.PLL3N = 184u;
    clocks.PLL3.PLL3P = 6u;
    clocks.PLL3.PLL3Q = 2u;
    clocks.PLL3.PLL3R = 2u;
    clocks.PLL3.PLL3RGE = RCC_PLL3_VCIRANGE_1;
    clocks.PLL3.PLL3VCOSEL = RCC_PLL3_VCORANGE_WIDE;
    clocks.PLL3.PLL3FRACN = 2621u;
    clocks.PLL3.PLL3ClockOut = RCC_PLL3_DIVP;
    if (HAL_RCCEx_PeriphCLKConfig(&clocks) != HAL_OK) {
        return false;
    }

    gpio_alternate(GPIOE, GPIO_PIN_4 | GPIO_PIN_5 | GPIO_PIN_6, GPIO_AF6_SAI1);
    gpio_alternate(GPIOE, GPIO_PIN_3, GPIO_AF6_SAI1);
#if OPENREF_SPI_EXTERNAL_CONTROLLER
    gpio_alternate(GPIOA, GPIO_PIN_5, GPIO_AF5_SPI1);
    gpio_alternate(GPIOB, GPIO_PIN_5, GPIO_AF5_SPI1);
#if OPENREF_STM32_ARDUINO_HEADER_LINK
    gpio_alternate(GPIOG, GPIO_PIN_9, GPIO_AF5_SPI1);
    GPIO_InitTypeDef chip_select_gpio = {};
    chip_select_gpio.Pin = GPIO_PIN_14;
    chip_select_gpio.Mode = GPIO_MODE_INPUT;
    chip_select_gpio.Pull = GPIO_PULLUP;
    HAL_GPIO_Init(GPIOD, &chip_select_gpio);
    GPIO_InitTypeDef reset_gpio = {};
    reset_gpio.Pin = GPIO_PIN_14;                      // Arduino D2
    reset_gpio.Mode = GPIO_MODE_INPUT;
    reset_gpio.Pull = GPIO_PULLUP;
    HAL_GPIO_Init(GPIOG, &reset_gpio);
#else
    gpio_alternate(GPIOG, GPIO_PIN_9 | GPIO_PIN_10, GPIO_AF5_SPI1);
#endif
#if OPENREF_SPI_REQUEST_TEST
    GPIO_InitTypeDef request_gpio = {};
#if OPENREF_STM32_ARDUINO_HEADER_LINK || OPENREF_STM32_REQUEST_D3
    request_gpio.Pin = GPIO_PIN_13;
#else
    request_gpio.Pin = GPIO_PIN_14;
#endif
    request_gpio.Mode = GPIO_MODE_OUTPUT_OD;
    request_gpio.Pull = GPIO_PULLUP;
    request_gpio.Speed = GPIO_SPEED_FREQ_LOW;
#if OPENREF_STM32_ARDUINO_HEADER_LINK || OPENREF_STM32_REQUEST_D3
    HAL_GPIO_Init(GPIOE, &request_gpio);
#else
    HAL_GPIO_Init(GPIOG, &request_gpio);
#endif
    set_audio_request(false);
#endif
#else
    gpio_alternate(GPIOA, GPIO_PIN_5 | GPIO_PIN_6 | GPIO_PIN_7, GPIO_AF5_SPI1);
#endif

    DMA_NodeConfTypeDef tx_configuration;
    DMA_NodeConfTypeDef rx_configuration;
    dma_node_defaults(&tx_configuration, GPDMA1_REQUEST_SAI1_A,
                      DMA_MEMORY_TO_PERIPH, (uint32_t)audio_tx_dma,
                      (uint32_t)&SAI1_Block_A->DR);
    dma_node_defaults(&rx_configuration, GPDMA1_REQUEST_SAI1_B,
                      DMA_PERIPH_TO_MEMORY, (uint32_t)&SAI1_Block_B->DR,
                      (uint32_t)audio_rx_dma);
    if (!circular_dma_init(&dma_sai_tx, GPDMA1_Channel0, &sai_tx_queue,
                           &sai_tx_node, &tx_configuration) ||
        !circular_dma_init(&dma_sai_rx, GPDMA1_Channel1, &sai_rx_queue,
                           &sai_rx_node, &rx_configuration)) {
        return false;
    }

    memset(&sai_tx, 0, sizeof(sai_tx));
    sai_tx.Instance = SAI1_Block_A;
    sai_tx.Init.AudioMode = SAI_MODEMASTER_TX;
    sai_tx.Init.Synchro = SAI_ASYNCHRONOUS;
    sai_tx.Init.SynchroExt = SAI_SYNCEXT_DISABLE;
    sai_tx.Init.MckOutput = SAI_MCK_OUTPUT_DISABLE;
    sai_tx.Init.OutputDrive = SAI_OUTPUTDRIVE_ENABLE;
    sai_tx.Init.NoDivider = SAI_MASTERDIVIDER_ENABLE;
    sai_tx.Init.FIFOThreshold = SAI_FIFOTHRESHOLD_1QF;
    sai_tx.Init.AudioFrequency = SAI_AUDIO_FREQUENCY_16K;
    sai_tx.Init.MckOverSampling = SAI_MCK_OVERSAMPLING_DISABLE;
    sai_tx.Init.MonoStereoMode = SAI_STEREOMODE;
    sai_tx.Init.CompandingMode = SAI_NOCOMPANDING;
    sai_tx.Init.TriState = SAI_OUTPUT_NOTRELEASED;
    sai_tx.Init.PdmInit.Activation = DISABLE;
    sai_tx.hdmatx = &dma_sai_tx;
    dma_sai_tx.Parent = &sai_tx;
    if (HAL_SAI_InitProtocol(&sai_tx, SAI_I2S_STANDARD,
                             SAI_PROTOCOL_DATASIZE_16BIT, 2u) != HAL_OK) {
        return false;
    }

    memset(&sai_rx, 0, sizeof(sai_rx));
    sai_rx.Instance = SAI1_Block_B;
    sai_rx.Init.AudioMode = SAI_MODESLAVE_RX;
    sai_rx.Init.Synchro = SAI_SYNCHRONOUS;
    sai_rx.Init.SynchroExt = SAI_SYNCEXT_DISABLE;
    sai_rx.Init.MckOutput = SAI_MCK_OUTPUT_DISABLE;
    sai_rx.Init.OutputDrive = SAI_OUTPUTDRIVE_DISABLE;
    sai_rx.Init.NoDivider = SAI_MASTERDIVIDER_ENABLE;
    sai_rx.Init.FIFOThreshold = SAI_FIFOTHRESHOLD_1QF;
    sai_rx.Init.AudioFrequency = SAI_AUDIO_FREQUENCY_16K;
    sai_rx.Init.MckOverSampling = SAI_MCK_OVERSAMPLING_DISABLE;
    sai_rx.Init.MonoStereoMode = SAI_STEREOMODE;
    sai_rx.Init.CompandingMode = SAI_NOCOMPANDING;
    sai_rx.Init.TriState = SAI_OUTPUT_RELEASED;
    sai_rx.Init.PdmInit.Activation = DISABLE;
    sai_rx.hdmarx = &dma_sai_rx;
    dma_sai_rx.Parent = &sai_rx;
    if (HAL_SAI_InitProtocol(&sai_rx, SAI_I2S_STANDARD,
                             SAI_PROTOCOL_DATASIZE_16BIT, 2u) != HAL_OK) {
        return false;
    }

    normal_dma_defaults(&dma_spi_tx, GPDMA1_Channel2,
                        GPDMA1_REQUEST_SPI1_TX, DMA_MEMORY_TO_PERIPH);
    if (HAL_DMA_Init(&dma_spi_tx) != HAL_OK ||
        HAL_DMA_ConfigChannelAttributes(&dma_spi_tx, DMA_CHANNEL_NPRIV) != HAL_OK) {
        return false;
    }
#if OPENREF_SPI_EXTERNAL_LOOPBACK || OPENREF_SPI_EXTERNAL_CONTROLLER
    normal_dma_defaults(&dma_spi_rx, GPDMA1_Channel3,
                        GPDMA1_REQUEST_SPI1_RX, DMA_PERIPH_TO_MEMORY);
    if (HAL_DMA_Init(&dma_spi_rx) != HAL_OK ||
        HAL_DMA_ConfigChannelAttributes(&dma_spi_rx, DMA_CHANNEL_NPRIV) != HAL_OK) {
        return false;
    }
#endif

    memset(&spi, 0, sizeof(spi));
    spi.Instance = SPI1;
    spi.Init.Mode = OPENREF_SPI_EXTERNAL_CONTROLLER ? SPI_MODE_SLAVE : SPI_MODE_MASTER;
    spi.Init.Direction = (OPENREF_SPI_EXTERNAL_LOOPBACK || OPENREF_SPI_EXTERNAL_CONTROLLER) ?
        SPI_DIRECTION_2LINES : SPI_DIRECTION_2LINES_TXONLY;
    spi.Init.DataSize = SPI_DATASIZE_8BIT;
    spi.Init.CLKPolarity = SPI_POLARITY_LOW;
    spi.Init.CLKPhase = SPI_PHASE_1EDGE;
    spi.Init.NSS = (OPENREF_SPI_EXTERNAL_CONTROLLER &&
                    !OPENREF_STM32_ARDUINO_HEADER_LINK) ?
        SPI_NSS_HARD_INPUT : SPI_NSS_SOFT;
    spi.Init.BaudRatePrescaler = SPI_BAUDRATEPRESCALER_4;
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
    spi.Init.MasterKeepIOState = SPI_MASTER_KEEP_IO_STATE_ENABLE;
    spi.Init.IOSwap = SPI_IO_SWAP_DISABLE;
    spi.Init.ReadyMasterManagement = SPI_RDY_MASTER_MANAGEMENT_INTERNALLY;
    spi.Init.ReadyPolarity = SPI_RDY_POLARITY_HIGH;
    spi.hdmatx = &dma_spi_tx;
#if OPENREF_SPI_EXTERNAL_LOOPBACK || OPENREF_SPI_EXTERNAL_CONTROLLER
    spi.hdmarx = &dma_spi_rx;
#endif
    dma_spi_tx.Parent = &spi;
#if OPENREF_SPI_EXTERNAL_LOOPBACK || OPENREF_SPI_EXTERNAL_CONTROLLER
    dma_spi_rx.Parent = &spi;
#endif
    if (HAL_SPI_Init(&spi) != HAL_OK) {
        return false;
    }

    HAL_NVIC_SetPriority(GPDMA1_Channel0_IRQn, 4u, 0u);
    HAL_NVIC_SetPriority(GPDMA1_Channel1_IRQn, 4u, 0u);
    HAL_NVIC_SetPriority(GPDMA1_Channel2_IRQn, 5u, 0u);
    HAL_NVIC_SetPriority(SAI1_IRQn, 4u, 0u);
    HAL_NVIC_SetPriority(SPI1_IRQn, 5u, 0u);
    HAL_NVIC_EnableIRQ(GPDMA1_Channel0_IRQn);
    HAL_NVIC_EnableIRQ(GPDMA1_Channel1_IRQn);
    HAL_NVIC_EnableIRQ(GPDMA1_Channel2_IRQn);
#if OPENREF_SPI_EXTERNAL_LOOPBACK || OPENREF_SPI_EXTERNAL_CONTROLLER
    HAL_NVIC_SetPriority(GPDMA1_Channel3_IRQn, 5u, 0u);
    HAL_NVIC_EnableIRQ(GPDMA1_Channel3_IRQn);
#endif
    HAL_NVIC_EnableIRQ(SAI1_IRQn);
    HAL_NVIC_EnableIRQ(SPI1_IRQn);

    memset(audio_rx_dma, 0, sizeof(audio_rx_dma));
    memset(audio_tx_dma, 0, sizeof(audio_tx_dma));
    if (HAL_SAI_Receive_DMA(&sai_rx, (uint8_t *)audio_rx_dma,
                            kAudioDmaSamples) != HAL_OK ||
        HAL_SAI_Transmit_DMA(&sai_tx, (uint8_t *)audio_tx_dma,
                             kAudioDmaSamples) != HAL_OK) {
        return false;
    }
    return true;
}

static uint8_t spi_pattern_salted(uint32_t sequence, uint32_t index, uint8_t salt)
{
    return (uint8_t)((sequence * 29u + index * 17u + salt) & 0xffu);
}

#if OPENREF_SPI_EXTERNAL_CONTROLLER
static void set_audio_request(bool asserted)
{
#if OPENREF_SPI_REQUEST_TEST
#if OPENREF_STM32_ARDUINO_HEADER_LINK || OPENREF_STM32_REQUEST_D3
    HAL_GPIO_WritePin(GPIOE, GPIO_PIN_13,
#else
    HAL_GPIO_WritePin(GPIOG, GPIO_PIN_14,
#endif
                      asserted ? GPIO_PIN_RESET : GPIO_PIN_SET);
#else
    (void)asserted;
#endif
}

static bool arm_external_spi_transfer()
{
    if (stats.spi_pending != 0u || stats.spi_completion_pending != 0u ||
        HAL_SPI_GetState(&spi) != HAL_SPI_STATE_READY) {
        return false;
    }
    uint32_t sequence = spi_sequence;
#if OPENREF_SPI_PROTOCOL_TEST
    if (!spi_tx_prepared) {
        if (!openref_audio_transport_prepare_tx(&spi_transport, micros(), spi_tx_dma)) {
            increment_saturating(&stats.spi_errors);
            return false;
        }
        spi_tx_prepared = true;
    }
    memset(spi_rx_dma, 0, sizeof(spi_rx_dma));
#else
    for (uint32_t i = 0; i < kSpiBytes; i++) {
        spi_tx_dma[i] = spi_pattern_salted(sequence, i, 0xc3u);
        spi_rx_dma[i] = 0u;
    }
#endif
    spi_started_us = micros();
    stats.spi_pending = 1u;
    __DMB();
    if (HAL_SPI_TransmitReceive_DMA(&spi, spi_tx_dma, spi_rx_dma,
                                    kSpiBytes) != HAL_OK) {
        stats.spi_pending = 0u;
        increment_saturating(&stats.spi_errors);
        return false;
    }
    return true;
}

static void service_external_spi()
{
#if OPENREF_SPI_REQUEST_TEST
    if (stats.spi_completion_pending == 0u && stats.spi_pending != 0u &&
        (uint32_t)(micros() - spi_started_us) > OPENREF_SPI_TRANSFER_TIMEOUT_US) {
        set_audio_request(false);
        stats.spi_pending = 0u;
        spi_recovery_pending = 1u;
        increment_saturating(&stats.spi_timeouts);
        increment_saturating(&stats.spi_errors);
    }
    if (spi_recovery_pending != 0u) {
        set_audio_request(false);
        stats.spi_pending = 0u;
        stats.spi_completion_pending = 0u;
        if (HAL_SPI_Abort(&spi) != HAL_OK) {
            increment_saturating(&stats.spi_errors);
        }
        spi_recovery_pending = 0u;
        if (stats.spi_transfers < OPENREF_EXPECTED_SPI_TRANSFERS) {
            if (arm_external_spi_transfer()) {
                set_audio_request(true);
                increment_saturating(&stats.spi_recoveries);
            } else {
                spi_recovery_pending = 1u;
            }
        }
        return;
    }
    if (spi_rearm_pending && stats.spi_pending == 0u &&
        stats.spi_completion_pending == 0u &&
        (int32_t)(micros() - spi_rearm_not_before_us) >= 0) {
        if (arm_external_spi_transfer()) {
            spi_rearm_pending = false;
            set_audio_request(true);
        }
        return;
    }
#endif
    if (stats.spi_completion_pending == 0u) {
        return;
    }
    stats.spi_completion_pending = 0u;
    uint32_t transaction_us = (uint32_t)(micros() - spi_started_us);
    if (transaction_us > stats.maximum_spi_transaction_us) {
        stats.maximum_spi_transaction_us = transaction_us;
    }
    uint32_t sequence = spi_sequence;
#if OPENREF_SPI_PROTOCOL_TEST
    if (!openref_audio_transport_accept_rx(&spi_transport, spi_rx_dma)) {
        increment_saturating(&stats.corrupted_buffers);
    } else {
#if OPENREF_SPI_REQUEST_TEST
        if (!spi_transport.latest_status_valid ||
            spi_transport.latest_status.sequence != (uint16_t)sequence) {
            increment_saturating(&stats.stale_buffers);
        }
#else
        openref_audio_link_frame_t frame;
        if (!openref_audio_transport_pop_audio(&spi_transport, &frame)) {
            increment_saturating(&stats.corrupted_buffers);
        } else {
            bool corrupt = frame.kind != OPENREF_AUDIO_LINK_REMOTE_AUDIO ||
                frame.source_id != 2u ||
                frame.flags != (OPENREF_AUDIO_LINK_FLAG_FRAME_0_VALID |
                                OPENREF_AUDIO_LINK_FLAG_FRAME_1_VALID);
            for (uint32_t i = 0u; i < OPENREF_AUDIO_LINK_PAYLOAD_BYTES; i++) {
                if (frame.payload[i] != spi_pattern_salted(frame.sequence, i, 0x5au)) {
                    corrupt = true;
                }
            }
            if (corrupt) increment_saturating(&stats.corrupted_buffers);
            if (frame.sequence != (uint16_t)sequence) {
                increment_saturating(&stats.stale_buffers);
            }
        }
#endif
    }
    spi_tx_prepared = false;
    spi_protocol_started = true;
#else
    bool corrupt = false;
    bool stale = sequence != 0u;
    for (uint32_t i = 0; i < kSpiBytes; i++) {
        uint8_t received = spi_rx_dma[i];
        if (spi_tx_dma[i] != spi_pattern_salted(sequence, i, 0xc3u) ||
            received != spi_pattern_salted(sequence, i, 0x5au)) {
            corrupt = true;
        }
        if (sequence == 0u ||
            received != spi_pattern_salted(sequence - 1u, i, 0x5au)) {
            stale = false;
        }
    }
    if (corrupt) increment_saturating(&stats.corrupted_buffers);
    if (stale) increment_saturating(&stats.stale_buffers);
#endif
    increment_saturating(&stats.spi_transfers);
    spi_sequence = sequence + 1u;
#if OPENREF_SPI_REQUEST_TEST
    set_audio_request(false);
    if (stats.spi_transfers < OPENREF_EXPECTED_SPI_TRANSFERS &&
        spi_transport.audio_tx.count != 0u) {
        spi_rearm_not_before_us = micros() + OPENREF_SPI_REQUEST_RELEASE_US;
        spi_rearm_pending = true;
    }
#else
    if (stats.spi_transfers < OPENREF_EXPECTED_SPI_TRANSFERS &&
        !arm_external_spi_transfer()) {
        increment_saturating(&stats.spi_queue_overflows);
    }
#endif
}

#if OPENREF_SPI_PROTOCOL_TEST
static void queue_canonical_spi_output()
{
    openref_audio_link_frame_t frame;
    while (openref_audio_runtime_take_local(&benchmark.runtime, &frame)) {
        if ((!OPENREF_SPI_REQUEST_TEST && !spi_protocol_started) ||
            stats.spi_transfers >= OPENREF_EXPECTED_SPI_TRANSFERS) {
            continue;
        }
        uint32_t before = spi_transport.audio_tx.overruns;
        if (!openref_audio_transport_queue(&spi_transport, &frame) ||
            spi_transport.audio_tx.overruns != before) {
            increment_saturating(&stats.spi_queue_overflows);
        }
#if OPENREF_SPI_REQUEST_TEST
#if OPENREF_SPI_QUEUE_PRESSURE_TEST
        if (!spi_queue_pressure_complete && stats.spi_transfers >= 100u) {
            spi_queue_pressure_frames++;
            if (spi_queue_pressure_frames <= 6u) {
                return;
            }
            spi_queue_pressure_complete = true;
        }
#endif
        if (stats.spi_pending == 0u && !spi_rearm_pending &&
            stats.spi_transfers < OPENREF_EXPECTED_SPI_TRANSFERS) {
            if (arm_external_spi_transfer()) {
                set_audio_request(true);
            } else {
                increment_saturating(&stats.spi_queue_overflows);
            }
        }
#endif
    }
}
#endif
#else
static uint8_t spi_pattern(uint32_t sequence, uint32_t index)
{
    return spi_pattern_salted(sequence, index, 0x5au);
}

static void start_spi_transfer(uint32_t sequence)
{
    if (stats.spi_pending != 0u || HAL_SPI_GetState(&spi) != HAL_SPI_STATE_READY) {
        increment_saturating(&stats.spi_queue_overflows);
        return;
    }
    for (uint32_t i = 0; i < kSpiBytes; i++) {
        spi_tx_dma[i] = spi_pattern(sequence, i);
        spi_rx_dma[i] = 0u;
    }
    spi_sequence = sequence;
    stats.spi_pending = 1u;
    __DMB();
    HAL_StatusTypeDef status = OPENREF_SPI_EXTERNAL_LOOPBACK ?
        HAL_SPI_TransmitReceive_DMA(&spi, spi_tx_dma, spi_rx_dma, kSpiBytes) :
        HAL_SPI_Transmit_DMA(&spi, spi_tx_dma, kSpiBytes);
    if (status != HAL_OK) {
        stats.spi_pending = 0u;
        increment_saturating(&stats.spi_errors);
    }
}
#endif

static void stack_probe_init()
{
    uintptr_t heap_end = (uintptr_t)_sbrk(0);
    uintptr_t current_sp = __get_MSP();
    uintptr_t bottom = (heap_end + 31u) & ~(uintptr_t)31u;
    uintptr_t desired_bottom = current_sp > OPENREF_STACK_PROBE_BYTES ?
        current_sp - OPENREF_STACK_PROBE_BYTES : bottom;
    if (desired_bottom > bottom) {
        bottom = desired_bottom;
    }
    uintptr_t top = current_sp > 512u ? current_sp - 512u : current_sp;
    if (top <= bottom) {
        return;
    }
    stack_probe_bottom = (uint32_t *)bottom;
    stack_probe_top = (uint32_t *)(top & ~(uintptr_t)3u);
    for (uint32_t *word = stack_probe_bottom; word < stack_probe_top; word++) {
        *word = kStackPattern;
    }
    __DMB();
}

static uint32_t stack_high_water()
{
    if (stack_probe_bottom == nullptr || stack_probe_top == nullptr) {
        return 0u;
    }
    uint32_t *word = stack_probe_bottom;
    while (word < stack_probe_top && *word == kStackPattern) {
        word++;
    }
    uintptr_t lowest = word == stack_probe_top ?
        (uintptr_t)stack_probe_top : (uintptr_t)word;
    return (uint32_t)((uintptr_t)&_estack - lowest);
}

static void peripherals_stop()
{
#if OPENREF_SPI_EXTERNAL_CONTROLLER
    set_audio_request(false);
#endif
    (void)HAL_SAI_DMAStop(&sai_rx);
    (void)HAL_SAI_DMAStop(&sai_tx);
    if (stats.spi_pending != 0u) {
        (void)HAL_SPI_DMAStop(&spi);
    }
    HAL_NVIC_DisableIRQ(GPDMA1_Channel0_IRQn);
    HAL_NVIC_DisableIRQ(GPDMA1_Channel1_IRQn);
    HAL_NVIC_DisableIRQ(GPDMA1_Channel2_IRQn);
#if OPENREF_SPI_EXTERNAL_LOOPBACK || OPENREF_SPI_EXTERNAL_CONTROLLER
    HAL_NVIC_DisableIRQ(GPDMA1_Channel3_IRQn);
#endif
    HAL_NVIC_DisableIRQ(SAI1_IRQn);
    HAL_NVIC_DisableIRQ(SPI1_IRQn);
}

static void audio_tx_complete(uint32_t half)
{
    uint32_t generation = tx_generation[half];
    if (generation == tx_consumed_generation[half]) {
        increment_saturating(&stats.tx_underruns);
    }
    tx_consumed_generation[half] = generation;
    increment_saturating(&stats.audio_tx_events);
}

extern "C" void HAL_SAI_TxHalfCpltCallback(SAI_HandleTypeDef *handle)
{
    if (handle == &sai_tx) {
        audio_tx_complete(0u);
    }
}

extern "C" void HAL_SAI_TxCpltCallback(SAI_HandleTypeDef *handle)
{
    if (handle == &sai_tx) {
        audio_tx_complete(1u);
    }
}

extern "C" void HAL_SAI_RxHalfCpltCallback(SAI_HandleTypeDef *handle)
{
    if (handle == &sai_rx) {
        increment_saturating(&stats.audio_rx_events);
    }
}

extern "C" void HAL_SAI_RxCpltCallback(SAI_HandleTypeDef *handle)
{
    if (handle == &sai_rx) {
        increment_saturating(&stats.audio_rx_events);
    }
}

extern "C" void HAL_SAI_ErrorCallback(SAI_HandleTypeDef *handle)
{
    if (handle == &sai_rx || handle == &sai_tx) {
        increment_saturating(&stats.audio_errors);
    }
}

static void spi_complete(SPI_HandleTypeDef *handle)
{
    if (handle != &spi) {
        return;
    }
#if OPENREF_SPI_EXTERNAL_CONTROLLER
    stats.spi_pending = 0u;
    stats.spi_completion_pending = 1u;
#else
    uint32_t sequence = spi_sequence;
    bool corrupt = false;
    for (uint32_t i = 0; i < kSpiBytes; i++) {
        if (spi_tx_dma[i] != spi_pattern(sequence, i) ||
            (OPENREF_SPI_EXTERNAL_LOOPBACK &&
             spi_rx_dma[i] != spi_pattern(sequence, i))) {
            corrupt = true;
            break;
        }
    }
    if (corrupt) {
        increment_saturating(&stats.corrupted_buffers);
    }
    if (stats.spi_transfers != 0u && sequence == stats.spi_transfers - 1u) {
        increment_saturating(&stats.stale_buffers);
    }
    increment_saturating(&stats.spi_transfers);
    stats.spi_pending = 0u;
#endif
}

extern "C" void HAL_SPI_TxCpltCallback(SPI_HandleTypeDef *handle)
{
    spi_complete(handle);
}

extern "C" void HAL_SPI_TxRxCpltCallback(SPI_HandleTypeDef *handle)
{
    spi_complete(handle);
}

extern "C" void HAL_SPI_ErrorCallback(SPI_HandleTypeDef *handle)
{
    if (handle == &spi) {
        increment_saturating(&stats.spi_errors);
        stats.spi_pending = 0u;
#if OPENREF_SPI_EXTERNAL_CONTROLLER
        stats.spi_completion_pending = 0u;
#if OPENREF_SPI_REQUEST_TEST
        set_audio_request(false);
        spi_rearm_pending = false;
        spi_recovery_pending = 1u;
#endif
#endif
    }
}

extern "C" void GPDMA1_Channel0_IRQHandler(void) { HAL_DMA_IRQHandler(&dma_sai_tx); }
extern "C" void GPDMA1_Channel1_IRQHandler(void) { HAL_DMA_IRQHandler(&dma_sai_rx); }
extern "C" void GPDMA1_Channel2_IRQHandler(void) { HAL_DMA_IRQHandler(&dma_spi_tx); }
extern "C" void GPDMA1_Channel3_IRQHandler(void) { HAL_DMA_IRQHandler(&dma_spi_rx); }
extern "C" void SAI1_IRQHandler(void)
{
    HAL_SAI_IRQHandler(&sai_tx);
    HAL_SAI_IRQHandler(&sai_rx);
}
extern "C" void SPI1_IRQHandler(void) { HAL_SPI_IRQHandler(&spi); }

static void print_result(const openref_audio_benchmark_result_t &result,
                         uint32_t elapsed_us)
{
    uint32_t spi_transfer_shortfall = 0u;
#if OPENREF_SPI_EXTERNAL_CONTROLLER
    if (stats.spi_transfers < OPENREF_EXPECTED_SPI_TRANSFERS) {
        spi_transfer_shortfall = OPENREF_EXPECTED_SPI_TRANSFERS - stats.spi_transfers;
    }
#endif
    bool recovery_ok = OPENREF_SPI_EXPECT_TIMEOUT_RECOVERY ?
        stats.spi_timeouts != 0u &&
            stats.spi_recoveries == stats.spi_timeouts &&
            stats.spi_errors == stats.spi_timeouts :
        stats.spi_timeouts == 0u && stats.spi_recoveries == 0u;
    uint32_t counted_spi_errors = OPENREF_SPI_EXPECT_TIMEOUT_RECOVERY ?
        0u : stats.spi_errors;
    bool expected_buffer_faults =
        stats.corrupted_buffers == OPENREF_EXPECTED_CORRUPTED_BUFFERS &&
        stats.stale_buffers == OPENREF_EXPECTED_STALE_BUFFERS;
    bool expected_queue_faults = stats.spi_queue_overflows ==
        OPENREF_EXPECTED_SPI_QUEUE_OVERFLOWS;
    uint32_t peripheral_failures = stats.audio_errors + stats.rx_overruns +
        stats.tx_underruns + counted_spi_errors + spi_transfer_shortfall;
    bool passed = result.passed && peripheral_failures == 0u && recovery_ok &&
        expected_buffer_faults && expected_queue_faults &&
        stats.stack_high_water_bytes != 0u &&
        stats.stack_high_water_bytes < OPENREF_STACK_PROBE_BYTES;
    uint32_t average_jitter_us = result.completed_blocks == 0u ? 0u :
        (uint32_t)(stats.jitter_sum_us / result.completed_blocks);

    Serial.print("{\"schema\":\"openref-audio-benchmark-v1\",\"benchmark_version\":1,");
    Serial.print("\"target\":\""); Serial.print(OPENREF_TARGET);
    Serial.print("\",\"execution_mode\":\"paced-target\",");
    Serial.print("\"production_peripheral_harness\":true,");
    Serial.print("\"sample_rate_hz\":16000,\"channel_count\":1,");
    Serial.print("\"sample_format\":\"signed-16-bit-pcm\",\"frame_duration_us\":10000,");
    Serial.print("\"codec_frame_bytes\":40,\"encoder_count\":1,\"decoder_count\":5,");
    Serial.print("\"plc_period_packets\":97,\"warmup_blocks\":"); Serial.print(OPENREF_WARMUP_BLOCKS);
    Serial.print(",\"processing_budget_us\":8000,\"clock_hz\":"); Serial.print(SystemCoreClock);
    Serial.print(",\"codec\":\"Google liblc3 v1.1.3 commit 96a3af0\",");
    Serial.print("\"firmware_commit\":\""); Serial.print(OPENREF_FIRMWARE_COMMIT);
    Serial.print("\",\"audio_path\":\"SAI1 I2S 16kHz stereo DMA; block A TX, synchronous block B synthetic RX\",");
    Serial.print("\"spi_path\":\"");
#if OPENREF_SPI_EXTERNAL_CONTROLLER
    Serial.print(OPENREF_SPI_REQUEST_TEST ?
        (OPENREF_STM32_ARDUINO_HEADER_LINK ?
         "SPI1 OpenRef request-driven CRC/queue frames; FG23 controller DMA at 8MHz; D10 software select; AUDIO_REQn D3/PE13" :
         (OPENREF_STM32_REQUEST_D3 ?
          "SPI1 OpenRef request-driven CRC/queue frames; FG23 controller DMA at 8MHz; D24/PG10 hardware select; AUDIO_REQn D3/PE13" :
          "SPI1 OpenRef request-driven CRC/queue frames; FG23 controller DMA at 8MHz; AUDIO_REQn PG14")) :
        OPENREF_SPI_PROTOCOL_TEST ?
        "SPI1 OpenRef CRC/queue frames; FG23 controller DMA at 8MHz; PA5/PB5/PG9/PG10" :
        "SPI1 peripheral full-duplex DMA 98 bytes; FG23 controller at 8MHz; PA5/PB5/PG9/PG10");
#else
    Serial.print(OPENREF_SPI_EXTERNAL_LOOPBACK ?
        "SPI1 full-duplex DMA 98 bytes 12.5MHz PA7-to-PA6 loopback" :
        "SPI1 TX DMA 98 bytes 12.5MHz synthetic sink");
#endif
    Serial.print("\",");
    Serial.print("\"memory_placement\":\"code/const in internal flash; codec, PCM and .openref_dma in SRAM\",");
    Serial.print("\"requested_blocks\":"); Serial.print(result.requested_blocks);
    Serial.print(",\"completed_blocks\":"); Serial.print(result.completed_blocks);
    Serial.print(",\"total_blocks_processed\":"); Serial.print(result.completed_blocks + OPENREF_WARMUP_BLOCKS);
    Serial.print(",\"plc_calls\":"); Serial.print(result.plc_calls);
    Serial.print(",\"encode_failures\":"); Serial.print(result.encode_failures);
    Serial.print(",\"decode_failures\":"); Serial.print(result.decode_failures);
    Serial.print(",\"process_failures\":"); Serial.print(result.process_failures);
    Serial.print(",\"deadline_misses\":"); Serial.print(result.deadline_misses);
    Serial.print(",\"block_processing_us\":"); Serial.print(stats.last_block_us);
    Serial.print(",\"maximum_encode_us\":"); Serial.print(result.maximum_encode_us);
    Serial.print(",\"maximum_render_us\":"); Serial.print(result.maximum_render_us);
    Serial.print(",\"maximum_total_us\":"); Serial.print(result.maximum_total_us);
    Serial.print(",\"average_encode_us\":"); Serial.print(result.average_encode_us);
    Serial.print(",\"average_render_us\":"); Serial.print(result.average_render_us);
    Serial.print(",\"average_total_us\":"); Serial.print(result.average_total_us);
    Serial.print(",\"maximum_jitter_us\":"); Serial.print(stats.maximum_jitter_us);
    Serial.print(",\"average_jitter_us\":"); Serial.print(average_jitter_us);
    Serial.print(",\"rx_overruns\":"); Serial.print(stats.rx_overruns);
    Serial.print(",\"tx_underruns\":"); Serial.print(stats.tx_underruns);
    Serial.print(",\"audio_dma_errors\":"); Serial.print(stats.audio_errors);
    Serial.print(",\"spi_errors\":"); Serial.print(stats.spi_errors);
    Serial.print(",\"spi_queue_overflows\":"); Serial.print(stats.spi_queue_overflows);
    Serial.print(",\"corrupted_buffers\":"); Serial.print(stats.corrupted_buffers);
    Serial.print(",\"stale_buffers\":"); Serial.print(stats.stale_buffers);
    Serial.print(",\"spi_transfers\":"); Serial.print(stats.spi_transfers);
    Serial.print(",\"spi_timeouts\":"); Serial.print(stats.spi_timeouts);
    Serial.print(",\"spi_recoveries\":"); Serial.print(stats.spi_recoveries);
    Serial.print(",\"maximum_spi_transaction_us\":"); Serial.print(stats.maximum_spi_transaction_us);
    Serial.print(",\"expected_spi_transfers\":"); Serial.print(OPENREF_EXPECTED_SPI_TRANSFERS);
    Serial.print(",\"spi_transfer_shortfall\":"); Serial.print(spi_transfer_shortfall);
    Serial.print(",\"audio_rx_events\":"); Serial.print(stats.audio_rx_events);
    Serial.print(",\"audio_tx_events\":"); Serial.print(stats.audio_tx_events);
    Serial.print(",\"stack_high_water_bytes\":"); Serial.print(stats.stack_high_water_bytes);
    Serial.print(",\"elapsed_us\":"); Serial.print(elapsed_us);
    Serial.print(",\"decode_checksum\":"); Serial.print(decode_checksum);
    Serial.print(",\"complete\":"); Serial.print(result.complete ? "true" : "false");
    Serial.print(",\"passed\":"); Serial.print(passed ? "true" : "false");
    Serial.println("}");
}

void setup()
{
    pinMode(LED_BUILTIN, OUTPUT);
    Serial.begin(115200);
    delay(1500);
    digitalWrite(LED_BUILTIN, HIGH);
    Serial.print("OPENREF_H563_PRODUCTION_BOOT core_hz="); Serial.println(SystemCoreClock);
    if (!codec_init()) {
        Serial.println("OPENREF_H563_PRODUCTION init=codec-fail");
        return;
    }
    const openref_audio_benchmark_config_t config = {
        OPENREF_WARMUP_BLOCKS, OPENREF_MEASURED_BLOCKS,
        OPENREF_AUDIO_BENCHMARK_DEFAULT_PLC_PERIOD_PACKETS};
    const openref_audio_benchmark_hooks_t hooks = {
        codec_encode, codec_decode, clock_us, nullptr, nullptr,
        mixed_output, nullptr};
    if (!openref_audio_benchmark_init(&benchmark, &config, hooks)) {
        Serial.println("OPENREF_H563_PRODUCTION init=benchmark-fail");
        return;
    }
    if (!peripherals_init()) {
        Serial.println("OPENREF_H563_PRODUCTION init=peripheral-fail");
        return;
    }
#if OPENREF_STM32_ARDUINO_HEADER_LINK
    Serial.print("OPENREF_STM32_HEADER_LINK cs=D10/PD14-software request=D3/PE13 reset=D2/PG14-observe-only reset_level=");
    Serial.println((GPIOG->IDR & GPIO_PIN_14) != 0u ? 1 : 0);
#elif OPENREF_STM32_REQUEST_D3
    Serial.println("OPENREF_STM32_CORRECTED_LINK cs=D24/PG10-hardware request=D3/PE13 reset=NRST");
#endif
#if OPENREF_SPI_EXTERNAL_CONTROLLER
#if OPENREF_SPI_PROTOCOL_TEST
    openref_audio_transport_init(&spi_transport);
#endif
#if !OPENREF_SPI_REQUEST_TEST
    if (!arm_external_spi_transfer()) {
        Serial.println("OPENREF_H563_PRODUCTION init=spi-arm-fail");
        return;
    }
#endif
#endif
    stack_probe_init();

    const uint32_t total_blocks = OPENREF_WARMUP_BLOCKS + OPENREF_MEASURED_BLOCKS;
    uint32_t previous_event_us = 0u;
    uint32_t start_us = micros();
    for (uint32_t block = 0u; block < total_blocks; block++) {
        uint32_t wait_started = micros();
        while (stats.audio_rx_events == stats.rx_consumed) {
#if OPENREF_SPI_EXTERNAL_CONTROLLER
            service_external_spi();
#endif
            if ((uint32_t)(micros() - wait_started) > 20000u) {
                increment_saturating(&stats.rx_overruns);
                break;
            }
        }
        uint32_t event_count = stats.audio_rx_events;
        if (event_count > stats.rx_consumed + 1u) {
            stats.rx_overruns += event_count - stats.rx_consumed - 1u;
        }
        stats.rx_consumed = event_count;
        uint32_t event_us = micros();
        if (previous_event_us != 0u) {
            uint32_t interval = event_us - previous_event_us;
            uint32_t jitter = interval > OPENREF_AUDIO_BLOCK_INTERVAL_US ?
                interval - OPENREF_AUDIO_BLOCK_INTERVAL_US :
                OPENREF_AUDIO_BLOCK_INTERVAL_US - interval;
            if (jitter > stats.maximum_jitter_us) {
                stats.maximum_jitter_us = jitter;
            }
            if (block >= OPENREF_WARMUP_BLOCKS) {
                stats.jitter_sum_us += jitter;
            }
        }
        previous_event_us = event_us;

#if OPENREF_SPI_EXTERNAL_CONTROLLER
        service_external_spi();
#else
        start_spi_transfer(block);
#endif
        uint32_t processing_start = micros();
        if (!openref_audio_benchmark_step(&benchmark)) {
            break;
        }
#if OPENREF_SPI_PROTOCOL_TEST
        queue_canonical_spi_output();
#endif
        stats.last_block_us = micros() - processing_start;
#if OPENREF_SPI_EXTERNAL_CONTROLLER
        service_external_spi();
#endif
    }
    uint32_t elapsed_us = micros() - start_us;
#if OPENREF_SPI_EXTERNAL_CONTROLLER
    uint32_t spi_wait_start = micros();
    while (stats.spi_transfers < OPENREF_EXPECTED_SPI_TRANSFERS &&
           (uint32_t)(micros() - spi_wait_start) < 5000u) {
        service_external_spi();
    }
#else
    uint32_t spi_wait_start = micros();
    while (stats.spi_pending != 0u && (uint32_t)(micros() - spi_wait_start) < 1000u) {
    }
    if (stats.spi_pending != 0u) {
        increment_saturating(&stats.spi_errors);
    }
#endif
    peripherals_stop();
    stats.stack_high_water_bytes = stack_high_water();
    openref_audio_benchmark_result_t result;
    if (openref_audio_benchmark_get_result(&benchmark, &result)) {
        print_result(result, elapsed_us);
    } else {
        Serial.println("OPENREF_H563_PRODUCTION result=unavailable");
    }
    digitalWrite(LED_BUILTIN, LOW);
}

void loop()
{
    delay(1000);
}

#endif
