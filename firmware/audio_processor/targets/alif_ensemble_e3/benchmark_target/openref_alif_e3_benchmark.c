#include <stddef.h>
#include <stdint.h>

#include <zephyr/kernel.h>
#include <zephyr/sys/printk.h>

#include "openref_alif_e3_lc3.h"
#include "openref_audio_benchmark.h"

#define OPENREF_ALIF_E3_PACING_US 10000u

#if defined(CONFIG_SOC_AE722F80F55D5XX_RTSS_HP)
#define OPENREF_BENCHMARK_TARGET "Alif-Ensemble-E7-AE722F80F55D5LS-AppKit"
#elif defined(CONFIG_SOC_AE302F80F55D5XX_RTSS_HP)
#define OPENREF_BENCHMARK_TARGET "Alif-Ensemble-E3-AE302F80F55D5XX-E7-DevKit"
#else
#error "OpenRef Alif benchmark must name its exact RTSS-HP target"
#endif

static openref_alif_e3_lc3_t codec;
static openref_audio_benchmark_t benchmark;
K_TIMER_DEFINE(pacing_timer, NULL, NULL);

static uint32_t benchmark_last_cycle;
static uint64_t benchmark_elapsed_cycles;
static bool benchmark_clock_initialized;

static uint32_t benchmark_clock_us(void *context)
{
    (void)context;
    uint32_t current_cycle = k_cycle_get_32();
    if (!benchmark_clock_initialized) {
        benchmark_last_cycle = current_cycle;
        benchmark_clock_initialized = true;
        return 0u;
    }
    /* Convert elapsed cycles, not an absolute 32-bit cycle timestamp. */
    benchmark_elapsed_cycles += current_cycle - benchmark_last_cycle;
    benchmark_last_cycle = current_cycle;
    return (uint32_t)k_cyc_to_us_floor64(benchmark_elapsed_cycles);
}

static void print_result(const openref_audio_benchmark_result_t *result,
                         uint32_t pacing_ticks, uint32_t pacing_overruns,
                         uint32_t elapsed_us, size_t stack_high_water)
{
    bool passed = result->passed && pacing_overruns == 0u;
    printk("{\"schema\":\"openref-audio-benchmark-v1\","
           "\"benchmark_version\":1,"
           "\"target\":\"" OPENREF_BENCHMARK_TARGET "\","
           "\"execution_mode\":\"paced-target\","
           "\"sample_rate_hz\":16000,\"channel_count\":1,"
           "\"sample_format\":\"signed-16-bit-pcm\","
           "\"frame_duration_us\":10000,\"codec_frame_bytes\":40,"
           "\"encoder_count\":1,\"decoder_count\":5,"
           "\"plc_period_packets\":97,\"warmup_blocks\":1000,"
           "\"processing_budget_us\":8000,"
           "\"clock_hz\":%u,\"silicon_revision\":\"not_measured\","
           "\"compiler\":\"%s\",\"optimization\":\"Zephyr speed\","
           "\"codec\":\"Zephyr liblc3\","
           "\"firmware_commit\":\"not_measured\","
           "\"memory_placement\":\"not_measured\","
           "\"clock_configuration\":\"not_measured\","
           "\"timer_source\":\"Zephyr system cycle counter; unsigned wrap\","
           "\"current_measurement\":\"not_measured\","
           "\"requested_blocks\":%u,\"completed_blocks\":%u,"
           "\"plc_calls\":%u,\"encode_failures\":%u,"
           "\"decode_failures\":%u,\"process_failures\":%u,"
           "\"deadline_misses\":%u,\"maximum_encode_us\":%u,"
           "\"maximum_render_us\":%u,\"maximum_total_us\":%u,"
           "\"average_encode_us\":%u,\"average_render_us\":%u,"
           "\"average_total_us\":%u,\"stack_high_water_bytes\":%u,"
           "\"pacing_ticks\":%u,\"pacing_overruns\":%u,"
           "\"elapsed_us\":%u,\"idle_current_ma\":null,"
           "\"one_talker_current_ma\":null,\"six_talker_current_ma\":null,"
           "\"complete\":%s,\"passed\":%s}\n",
           (unsigned int)CONFIG_SYS_CLOCK_HW_CYCLES_PER_SEC, __VERSION__,
           (unsigned int)result->requested_blocks,
           (unsigned int)result->completed_blocks,
           (unsigned int)result->plc_calls,
           (unsigned int)result->encode_failures,
           (unsigned int)result->decode_failures,
           (unsigned int)result->process_failures,
           (unsigned int)result->deadline_misses,
           (unsigned int)result->maximum_encode_us,
           (unsigned int)result->maximum_render_us,
           (unsigned int)result->maximum_total_us,
           (unsigned int)result->average_encode_us,
           (unsigned int)result->average_render_us,
           (unsigned int)result->average_total_us,
           (unsigned int)stack_high_water, (unsigned int)pacing_ticks,
           (unsigned int)pacing_overruns, (unsigned int)elapsed_us,
           result->complete ? "true" : "false", passed ? "true" : "false");
}

int main(void)
{
    if (!openref_alif_e3_lc3_init(&codec)) {
        printk("OPENREF_ALIF_E3_BENCHMARK init=fail\n");
        return 1;
    }
    openref_audio_benchmark_hooks_t hooks = {
        .encode = openref_alif_e3_lc3_encode,
        .decode = openref_alif_e3_lc3_decode,
        .clock_us = benchmark_clock_us,
        .codec_context = &codec,
        .clock_context = NULL,
    };
    if (!openref_audio_benchmark_init(&benchmark, NULL, hooks)) {
        printk("OPENREF_ALIF_E3_BENCHMARK benchmark_init=fail\n");
        return 1;
    }

    const uint32_t total_blocks = OPENREF_AUDIO_BENCHMARK_DEFAULT_WARMUP_BLOCKS +
        OPENREF_AUDIO_BENCHMARK_DEFAULT_MEASURED_BLOCKS;
    uint32_t start_us = benchmark_clock_us(NULL);
    uint32_t pacing_ticks = 0u;
    uint32_t pacing_overruns = 0u;
    k_timer_start(&pacing_timer, K_USEC(OPENREF_ALIF_E3_PACING_US),
                  K_USEC(OPENREF_ALIF_E3_PACING_US));
    for (uint32_t block = 0u; block < total_blocks; block++) {
        uint32_t received_ticks = k_timer_status_sync(&pacing_timer);
        pacing_ticks += received_ticks;
        if (received_ticks != 1u) {
            pacing_overruns += received_ticks > 1u ? received_ticks - 1u : 1u;
        }
        if (!openref_audio_benchmark_step(&benchmark)) {
            break;
        }
    }
    k_timer_stop(&pacing_timer);

    openref_audio_benchmark_result_t result;
    size_t unused_stack = 0u;
    (void)k_thread_stack_space_get(k_current_get(), &unused_stack);
    uint32_t elapsed_us = benchmark_clock_us(NULL) - start_us;
    if (openref_audio_benchmark_get_result(&benchmark, &result)) {
        print_result(&result, pacing_ticks, pacing_overruns, elapsed_us,
                     CONFIG_MAIN_STACK_SIZE - unused_stack);
    }
    return 0;
}
