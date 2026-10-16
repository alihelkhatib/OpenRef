#include <Arduino.h>
#include <string.h>

#if defined(OPENREF_H723_SPI_WIRE_TEST) && defined(STM32H723xx)

static constexpr uint32_t kFrameBytes = 98u;
static constexpr uint32_t kTestTransfers = 1000u;

__attribute__((aligned(32))) static uint8_t spi_tx[128];
__attribute__((aligned(32))) static uint8_t spi_rx[128];
static SPI_HandleTypeDef spi;
static DMA_HandleTypeDef dma_tx;
static DMA_HandleTypeDef dma_rx;
static volatile bool transfer_done;
static volatile bool transfer_error;
static uint32_t expected_sequence;
static uint32_t completed;
static uint32_t corrupted;
static uint32_t spi_errors;
static uint32_t arm_errors;
static uint32_t first_mismatch_index = UINT32_MAX;
static uint8_t first_mismatch_actual;
static uint8_t first_mismatch_expected;

static uint8_t pattern(uint32_t sequence, uint32_t index, uint8_t salt)
{
    return (uint8_t)((sequence * 29u + index * 17u + salt) & 0xffu);
}

static void fill_response(uint32_t sequence)
{
    for (uint32_t i = 0; i < kFrameBytes; i++) {
        spi_tx[i] = pattern(sequence, i, 0xc3u);
        spi_rx[i] = 0u;
    }
}

static void gpio_alternate(GPIO_TypeDef *port, uint32_t pins)
{
    GPIO_InitTypeDef gpio = {};
    gpio.Pin = pins;
    gpio.Mode = GPIO_MODE_AF_PP;
    gpio.Pull = GPIO_NOPULL;
    gpio.Speed = GPIO_SPEED_FREQ_VERY_HIGH;
    gpio.Alternate = GPIO_AF5_SPI1;
    HAL_GPIO_Init(port, &gpio);
}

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

static bool spi_init()
{
    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_GPIOB_CLK_ENABLE();
    __HAL_RCC_DMA1_CLK_ENABLE();
    __HAL_RCC_SPI1_CLK_ENABLE();
    gpio_alternate(GPIOA, GPIO_PIN_4 | GPIO_PIN_5 | GPIO_PIN_6);
    gpio_alternate(GPIOB, GPIO_PIN_5);

    dma_init(&dma_tx, DMA1_Stream1, DMA_REQUEST_SPI1_TX, DMA_MEMORY_TO_PERIPH);
    dma_init(&dma_rx, DMA1_Stream0, DMA_REQUEST_SPI1_RX, DMA_PERIPH_TO_MEMORY);
    if (HAL_DMA_Init(&dma_tx) != HAL_OK || HAL_DMA_Init(&dma_rx) != HAL_OK) {
        return false;
    }

    memset(&spi, 0, sizeof(spi));
    spi.Instance = SPI1;
    spi.Init.Mode = SPI_MODE_SLAVE;
    spi.Init.Direction = SPI_DIRECTION_2LINES;
    spi.Init.DataSize = SPI_DATASIZE_8BIT;
    spi.Init.CLKPolarity = SPI_POLARITY_LOW;
    spi.Init.CLKPhase = SPI_PHASE_1EDGE;
    spi.Init.NSS = SPI_NSS_HARD_INPUT;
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
    spi.Init.MasterKeepIOState = SPI_MASTER_KEEP_IO_STATE_DISABLE;
    spi.Init.IOSwap = SPI_IO_SWAP_DISABLE;
    spi.hdmatx = &dma_tx;
    spi.hdmarx = &dma_rx;
    dma_tx.Parent = &spi;
    dma_rx.Parent = &spi;
    if (HAL_SPI_Init(&spi) != HAL_OK) return false;

    HAL_NVIC_SetPriority(DMA1_Stream0_IRQn, 5u, 0u);
    HAL_NVIC_SetPriority(DMA1_Stream1_IRQn, 5u, 0u);
    HAL_NVIC_SetPriority(SPI1_IRQn, 5u, 0u);
    HAL_NVIC_EnableIRQ(DMA1_Stream0_IRQn);
    HAL_NVIC_EnableIRQ(DMA1_Stream1_IRQn);
    HAL_NVIC_EnableIRQ(SPI1_IRQn);
    return true;
}

static bool arm_transfer()
{
    fill_response(expected_sequence);
    transfer_done = false;
    transfer_error = false;
    __DMB();
    return HAL_SPI_TransmitReceive_DMA(&spi, spi_tx, spi_rx, kFrameBytes) == HAL_OK;
}

extern "C" void HAL_SPI_TxRxCpltCallback(SPI_HandleTypeDef *handle)
{
    if (handle == &spi) transfer_done = true;
}
extern "C" void HAL_SPI_ErrorCallback(SPI_HandleTypeDef *handle)
{
    if (handle == &spi) transfer_error = true;
}
extern "C" void DMA1_Stream0_IRQHandler(void) { HAL_DMA_IRQHandler(&dma_rx); }
extern "C" void DMA1_Stream1_IRQHandler(void) { HAL_DMA_IRQHandler(&dma_tx); }
extern "C" void SPI1_IRQHandler(void) { HAL_SPI_IRQHandler(&spi); }

static void print_status(const char *status)
{
    Serial.print("OPENREF_SPI_WIRE_TEST role=peripheral target=H723 status="); Serial.print(status);
    Serial.print(" completed="); Serial.print(completed);
    Serial.print(" corrupted="); Serial.print(corrupted);
    Serial.print(" spi_errors="); Serial.print(spi_errors);
    Serial.print(" arm_errors="); Serial.print(arm_errors);
    Serial.print(" rx0="); Serial.print(spi_rx[0]);
    Serial.print(" spi_state="); Serial.print((uint32_t)HAL_SPI_GetState(&spi));
    Serial.print(" spi_error="); Serial.print(HAL_SPI_GetError(&spi));
    Serial.print(" dma_rx_remaining="); Serial.print(__HAL_DMA_GET_COUNTER(&dma_rx));
    Serial.print(" pins_sck_mosi_nss=");
    Serial.print((GPIOA->IDR & GPIO_PIN_5) != 0u ? 1 : 0);
    Serial.print((GPIOB->IDR & GPIO_PIN_5) != 0u ? 1 : 0);
    Serial.print((GPIOA->IDR & GPIO_PIN_4) != 0u ? 1 : 0);
    Serial.print(" mismatch_index="); Serial.print(first_mismatch_index);
    Serial.print(" mismatch_actual="); Serial.print(first_mismatch_actual);
    Serial.print(" mismatch_expected="); Serial.println(first_mismatch_expected);
}

void setup()
{
    Serial.begin(115200);
    delay(500);
    SCB_DisableDCache();
    if (!spi_init()) { print_status("init-fail"); return; }
    if (!arm_transfer()) { arm_errors++; print_status("arm-fail"); return; }
    print_status("armed");
}

void loop()
{
    if (completed >= kTestTransfers) return;
    if (transfer_error) {
        transfer_error = false;
        spi_errors++;
        (void)HAL_SPI_Abort(&spi);
        if (!arm_transfer()) arm_errors++;
    }
    if (!transfer_done) return;
    transfer_done = false;
    bool valid = true;
    for (uint32_t i = 0; i < kFrameBytes; i++) {
        uint8_t expected = pattern(expected_sequence, i, 0x5au);
        if (spi_rx[i] != expected) {
            valid = false;
            if (first_mismatch_index == UINT32_MAX) {
                first_mismatch_index = i;
                first_mismatch_actual = spi_rx[i];
                first_mismatch_expected = expected;
            }
            break;
        }
    }
    if (!valid) corrupted++;
    completed++;
    expected_sequence++;
    if (completed >= kTestTransfers) {
        print_status((corrupted == 0u && spi_errors == 0u && arm_errors == 0u) ? "PASS" : "FAIL");
    } else if (!arm_transfer()) {
        arm_errors++;
    }
}

#endif
