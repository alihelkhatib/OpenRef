#include <Arduino.h>
#include <lc3.h>

#if !defined(OPENREF_H563_PRODUCTION) && !defined(OPENREF_H563_SPI_WIRE_TEST) && \
    !defined(OPENREF_H723_SPI_WIRE_TEST) && !defined(OPENREF_H723_CONTROL_WIRE_TEST) && \
    !defined(OPENREF_H563_CONTROL_WIRE_TEST) && !defined(OPENREF_STM32_RF_E2E)

extern "C" {
#include "openref_audio_benchmark.h"
}

#ifndef OPENREF_TARGET
#define OPENREF_TARGET "unknown-stm32"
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
#ifndef OPENREF_PACED
#define OPENREF_PACED 1
#endif

#if defined(STM32H723xx)
extern "C" void SystemClock_Config(void)
{
    RCC_OscInitTypeDef oscillator = {};
    RCC_ClkInitTypeDef clocks = {};

    HAL_PWREx_ConfigSupply(PWR_LDO_SUPPLY);
    __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE0);
    while (!__HAL_PWR_GET_FLAG(PWR_FLAG_VOSRDY)) {
    }

    oscillator.OscillatorType = RCC_OSCILLATORTYPE_HSI48 | RCC_OSCILLATORTYPE_HSI;
    oscillator.HSIState = RCC_HSI_DIV1;
    oscillator.HSICalibrationValue = RCC_HSICALIBRATION_DEFAULT;
    oscillator.HSI48State = RCC_HSI48_ON;
    oscillator.PLL.PLLState = RCC_PLL_ON;
    oscillator.PLL.PLLSource = RCC_PLLSOURCE_HSI;
    oscillator.PLL.PLLM = 4;
    oscillator.PLL.PLLN = 34;
    oscillator.PLL.PLLP = 1;
    oscillator.PLL.PLLQ = 4;
    oscillator.PLL.PLLR = 2;
    oscillator.PLL.PLLRGE = RCC_PLL1VCIRANGE_3;
    oscillator.PLL.PLLVCOSEL = RCC_PLL1VCOWIDE;
    oscillator.PLL.PLLFRACN = 3072;
    if (HAL_RCC_OscConfig(&oscillator) != HAL_OK) {
        Error_Handler();
    }

    clocks.ClockType = RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK |
        RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2 |
        RCC_CLOCKTYPE_D3PCLK1 | RCC_CLOCKTYPE_D1PCLK1;
    clocks.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
    clocks.SYSCLKDivider = RCC_SYSCLK_DIV1;
    clocks.AHBCLKDivider = RCC_HCLK_DIV2;
    clocks.APB3CLKDivider = RCC_APB3_DIV2;
    clocks.APB1CLKDivider = RCC_APB1_DIV2;
    clocks.APB2CLKDivider = RCC_APB2_DIV2;
    clocks.APB4CLKDivider = RCC_APB4_DIV2;
    if (HAL_RCC_ClockConfig(&clocks, FLASH_LATENCY_3) != HAL_OK) {
        Error_Handler();
    }
}
#endif

static lc3_encoder_mem_16k_t encoder_memory;
static lc3_decoder_mem_16k_t decoder_memory[OPENREF_AUDIO_REMOTE_SOURCES];
static lc3_encoder_t encoder;
static lc3_decoder_t decoders[OPENREF_AUDIO_REMOTE_SOURCES];
static openref_audio_benchmark_t benchmark;
static volatile uint32_t decode_checksum = 2166136261u;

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

static void print_result(const openref_audio_benchmark_result_t &result,
                         uint32_t pacing_ticks, uint32_t pacing_overruns,
                         uint32_t elapsed_us)
{
    Serial.print("{\"schema\":\"openref-audio-benchmark-v1\",\"benchmark_version\":1,");
    Serial.print("\"target\":\""); Serial.print(OPENREF_TARGET);
    Serial.print("\",\"execution_mode\":\"");
    Serial.print(OPENREF_PACED ? "paced-target" : "compute-only");
    Serial.print("\",\"sample_rate_hz\":16000,\"channel_count\":1,");
    Serial.print("\"sample_format\":\"signed-16-bit-pcm\",\"frame_duration_us\":10000,");
    Serial.print("\"codec_frame_bytes\":40,\"encoder_count\":1,\"decoder_count\":5,");
    Serial.print("\"plc_period_packets\":97,\"warmup_blocks\":"); Serial.print(OPENREF_WARMUP_BLOCKS);
    Serial.print(",\"processing_budget_us\":8000,\"clock_hz\":"); Serial.print(SystemCoreClock);
    Serial.print(",\"silicon_revision\":\"CPUID-0x"); Serial.print(SCB->CPUID, HEX);
    Serial.print("\",\"compiler\":\"GNU Arm "); Serial.print(__VERSION__);
    Serial.print("\",\"optimization\":\"PlatformIO release -Os -ffunction-sections -fdata-sections\",");
    Serial.print("\"codec\":\"Google liblc3 v1.1.3 commit 96a3af0\",");
    Serial.print("\"firmware_commit\":\""); Serial.print(OPENREF_FIRMWARE_COMMIT);
    Serial.print("\",\"memory_placement\":\"code in internal flash; static codec and benchmark state in default SRAM\",");
    Serial.print("\"clock_configuration\":\"SystemClock_Config core="); Serial.print(SystemCoreClock);
    Serial.print("Hz HCLK="); Serial.print(HAL_RCC_GetHCLKFreq());
    Serial.print("Hz PCLK1="); Serial.print(HAL_RCC_GetPCLK1Freq());
    Serial.print("Hz PCLK2="); Serial.print(HAL_RCC_GetPCLK2Freq());
    Serial.print("Hz\",\"timer_source\":\"STM32duino micros() 32-bit 1MHz tick; unsigned wrap\",");
    Serial.print("\"current_measurement\":\"not measured; onboard ST-LINK/PWR USB connected\",");
    Serial.print("\"requested_blocks\":"); Serial.print(result.requested_blocks);
    Serial.print(",\"completed_blocks\":"); Serial.print(result.completed_blocks);
    Serial.print(",\"plc_calls\":"); Serial.print(result.plc_calls);
    Serial.print(",\"encode_failures\":"); Serial.print(result.encode_failures);
    Serial.print(",\"decode_failures\":"); Serial.print(result.decode_failures);
    Serial.print(",\"process_failures\":"); Serial.print(result.process_failures);
    Serial.print(",\"deadline_misses\":"); Serial.print(result.deadline_misses);
    Serial.print(",\"maximum_encode_us\":"); Serial.print(result.maximum_encode_us);
    Serial.print(",\"maximum_render_us\":"); Serial.print(result.maximum_render_us);
    Serial.print(",\"maximum_total_us\":"); Serial.print(result.maximum_total_us);
    Serial.print(",\"average_encode_us\":"); Serial.print(result.average_encode_us);
    Serial.print(",\"average_render_us\":"); Serial.print(result.average_render_us);
    Serial.print(",\"average_total_us\":"); Serial.print(result.average_total_us);
    Serial.print(",\"stack_high_water_bytes\":0,\"pacing_ticks\":"); Serial.print(pacing_ticks);
    Serial.print(",\"pacing_overruns\":"); Serial.print(pacing_overruns);
    Serial.print(",\"elapsed_us\":"); Serial.print(elapsed_us);
    Serial.print(",\"decode_checksum\":"); Serial.print(decode_checksum);
    Serial.print(",\"idle_current_ma\":null,\"one_talker_current_ma\":null,\"six_talker_current_ma\":null,");
    Serial.print("\"complete\":"); Serial.print(result.complete ? "true" : "false");
    Serial.print(",\"passed\":"); Serial.print(result.passed ? "true" : "false");
    Serial.println("}");
}

void setup()
{
    pinMode(LED_BUILTIN, OUTPUT);
    Serial.begin(115200);
    delay(1500);
    digitalWrite(LED_BUILTIN, HIGH);
    Serial.print("OPENREF_STM32_BOOT target="); Serial.print(OPENREF_TARGET);
    Serial.print(" core_hz="); Serial.print(SystemCoreClock);
    Serial.print(" rcc_sys_hz="); Serial.print(HAL_RCC_GetSysClockFreq());
    Serial.print(" hclk_hz="); Serial.print(HAL_RCC_GetHCLKFreq());
    Serial.print(" pclk1_hz="); Serial.print(HAL_RCC_GetPCLK1Freq());
    Serial.print(" pclk2_hz="); Serial.print(HAL_RCC_GetPCLK2Freq());
    Serial.print(" cpuid=0x"); Serial.println(SCB->CPUID, HEX);

    if (!codec_init()) {
        Serial.println("OPENREF_STM32_BENCHMARK init=fail");
        return;
    }
    const openref_audio_benchmark_config_t config = {
        OPENREF_WARMUP_BLOCKS, OPENREF_MEASURED_BLOCKS,
        OPENREF_AUDIO_BENCHMARK_DEFAULT_PLC_PERIOD_PACKETS};
    const openref_audio_benchmark_hooks_t hooks = {
        codec_encode, codec_decode, clock_us, nullptr, nullptr,
        nullptr, nullptr};
    if (!openref_audio_benchmark_init(&benchmark, &config, hooks)) {
        Serial.println("OPENREF_STM32_BENCHMARK benchmark_init=fail");
        return;
    }
    Serial.print("OPENREF_STM32_BENCHMARK start warmup="); Serial.print(OPENREF_WARMUP_BLOCKS);
    Serial.print(" measured="); Serial.println(OPENREF_MEASURED_BLOCKS);

    const uint32_t total_blocks = OPENREF_WARMUP_BLOCKS + OPENREF_MEASURED_BLOCKS;
    const uint32_t start_us = micros();
    uint32_t deadline_us = start_us + OPENREF_AUDIO_BLOCK_INTERVAL_US;
    uint32_t overruns = 0;
    uint32_t ticks = 0;
    for (uint32_t block = 0; block < total_blocks; block++) {
        if (OPENREF_PACED) {
            while ((int32_t)(micros() - deadline_us) < 0) {
                yield();
            }
            uint32_t now = micros();
            if ((int32_t)(now - deadline_us) >= (int32_t)OPENREF_AUDIO_BLOCK_INTERVAL_US) {
                overruns += (now - deadline_us) / OPENREF_AUDIO_BLOCK_INTERVAL_US;
            }
            deadline_us += OPENREF_AUDIO_BLOCK_INTERVAL_US;
        }
        ticks++;
        if (!openref_audio_benchmark_step(&benchmark)) {
            break;
        }
    }
    const uint32_t elapsed_us = micros() - start_us;
    openref_audio_benchmark_result_t result;
    if (openref_audio_benchmark_get_result(&benchmark, &result)) {
        print_result(result, ticks, overruns, elapsed_us);
    } else {
        Serial.println("OPENREF_STM32_BENCHMARK result=unavailable");
    }
    digitalWrite(LED_BUILTIN, LOW);
}

void loop()
{
    delay(1000);
}

#endif
