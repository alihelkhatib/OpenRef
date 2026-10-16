#include "openref_audio_protocol_test_fg23.h"

#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "rail.h"
#include "em_gpio.h"

#define TEST_START_DELAY_US 5000000u
#define TEST_INTERVAL_US 10000u
#ifndef OPENREF_AUDIO_PROTOCOL_TEST_TRANSFERS
#define OPENREF_AUDIO_PROTOCOL_TEST_TRANSFERS 1000u
#endif
#ifndef OPENREF_AUDIO_PROTOCOL_REQUEST_TEST
#define OPENREF_AUDIO_PROTOCOL_REQUEST_TEST 0
#endif
#ifndef OPENREF_AUDIO_EXPECT_DMA_FAILURE_RECOVERY
#define OPENREF_AUDIO_EXPECT_DMA_FAILURE_RECOVERY 0
#endif
#ifndef OPENREF_AUDIO_EXPECT_QUEUE_PRESSURE
#define OPENREF_AUDIO_EXPECT_QUEUE_PRESSURE 0
#endif

static openref_audio_fg23_t *test_adapter;
static uint32_t next_transfer_us;
static uint32_t frames_queued;
static uint32_t audio_received;
static uint32_t semantic_errors;
static uint32_t discontinuities;
static bool finished;
#if OPENREF_AUDIO_PROTOCOL_REQUEST_TEST
static uint32_t request_low_samples;
static uint32_t request_transitions;
static bool previous_request_low;
#endif

#if !OPENREF_AUDIO_PROTOCOL_REQUEST_TEST
static uint8_t payload_pattern(uint16_t sequence, uint32_t index)
{
    return (uint8_t)(((uint32_t)sequence * 29u + index * 17u + 0x5au) & 0xffu);
}
#endif

static void print_result(const char *status)
{
    printf("\r\n{{(openrefAudioProtocolTest)}{Status:%s}{Queued:%lu}{Completed:%lu}"
           "{AudioReceived:%lu}{SemanticErrors:%lu}{Malformed:%lu}{SequenceGaps:%lu}"
           "{Discontinuities:%lu}"
           "{TxOverruns:%lu}{RxOverruns:%lu}{StartFailures:%lu}{TransferFailures:%lu}"
           "{Timeouts:%lu}{UnexpectedCompletions:%lu}{Resets:%lu}"
           "{ResetFailures:%lu}{AbortFailures:%lu}"
#if OPENREF_AUDIO_PROTOCOL_REQUEST_TEST
           "{ReqLevel:%u}{ReqLowSamples:%lu}{ReqTransitions:%lu}"
#endif
           "}}\r\n",
           status, (unsigned long)frames_queued,
           (unsigned long)test_adapter->transfers_completed,
           (unsigned long)audio_received, (unsigned long)semantic_errors,
           (unsigned long)test_adapter->transport.malformed_frames,
           (unsigned long)test_adapter->transport.sequence_gaps,
           (unsigned long)discontinuities,
           (unsigned long)test_adapter->transport.audio_tx.overruns,
           (unsigned long)test_adapter->transport.audio_rx.overruns,
           (unsigned long)test_adapter->start_failures,
           (unsigned long)test_adapter->transfer_failures,
           (unsigned long)test_adapter->transfer_timeouts,
           (unsigned long)test_adapter->unexpected_completions,
           (unsigned long)test_adapter->reset_count,
           (unsigned long)test_adapter->reset_failures,
           (unsigned long)test_adapter->abort_failures
#if OPENREF_AUDIO_PROTOCOL_REQUEST_TEST
           , (unsigned int)GPIO_PinInGet(gpioPortB, 2u),
           (unsigned long)request_low_samples,
           (unsigned long)request_transitions
#endif
           );
}

bool openref_audio_protocol_test_fg23_init(openref_audio_fg23_t *adapter)
{
    if (adapter == NULL || !adapter->initialized) {
        return false;
    }
    test_adapter = adapter;
    next_transfer_us = RAIL_GetTime() + TEST_START_DELAY_US;
#if OPENREF_AUDIO_PROTOCOL_REQUEST_TEST
    previous_request_low = GPIO_PinInGet(gpioPortB, 2u) == 0;
#endif
    print_result("Armed");
    return true;
}

static void drain_received_audio(void)
{
    openref_audio_link_frame_t frame;
    while (openref_audio_transport_pop_audio(&test_adapter->transport, &frame)) {
        const uint8_t expected_flags = OPENREF_AUDIO_LINK_FLAG_FRAME_0_VALID |
                                       OPENREF_AUDIO_LINK_FLAG_FRAME_1_VALID;
        const bool discontinuity =
            (frame.flags & OPENREF_AUDIO_LINK_FLAG_DISCONTINUITY) != 0u;
        if (frame.kind != OPENREF_AUDIO_LINK_LOCAL_AUDIO || frame.source_id != 1u ||
            (frame.flags != expected_flags &&
             frame.flags != (expected_flags | OPENREF_AUDIO_LINK_FLAG_DISCONTINUITY))) {
            semantic_errors++;
        }
        if (discontinuity) {
            discontinuities++;
        }
        audio_received++;
    }
}

void openref_audio_protocol_test_fg23_process(void)
{
    if (test_adapter == NULL || finished) {
        return;
    }
    drain_received_audio();
#if OPENREF_AUDIO_PROTOCOL_REQUEST_TEST
    bool request_low = GPIO_PinInGet(gpioPortB, 2u) == 0;
    if (request_low) {
        request_low_samples++;
    }
    if (request_low != previous_request_low) {
        request_transitions++;
        previous_request_low = request_low;
    }
#endif
    if (test_adapter->transfers_completed == OPENREF_AUDIO_PROTOCOL_TEST_TRANSFERS &&
        !test_adapter->transfer_active && !test_adapter->completion_pending) {
        bool received_ok = OPENREF_AUDIO_PROTOCOL_REQUEST_TEST ?
            audio_received == OPENREF_AUDIO_PROTOCOL_TEST_TRANSFERS :
            audio_received != 0u;
        bool passed = received_ok && semantic_errors == 0u &&
            test_adapter->transport.malformed_frames == 0u &&
            test_adapter->transport.sequence_gaps ==
                (OPENREF_AUDIO_EXPECT_QUEUE_PRESSURE ? 1u : 0u) &&
            discontinuities == (OPENREF_AUDIO_EXPECT_QUEUE_PRESSURE ? 1u : 0u) &&
            test_adapter->transport.audio_tx.overruns == 0u &&
            test_adapter->transport.audio_rx.overruns == 0u &&
            test_adapter->start_failures == 0u &&
            test_adapter->transfer_failures ==
                (OPENREF_AUDIO_EXPECT_DMA_FAILURE_RECOVERY ? 1u : 0u) &&
            test_adapter->transfer_timeouts == 0u &&
            test_adapter->unexpected_completions == 0u &&
            test_adapter->reset_count ==
                (OPENREF_AUDIO_EXPECT_DMA_FAILURE_RECOVERY ? 2u : 1u) &&
            test_adapter->reset_failures == 0u &&
            test_adapter->abort_failures == 0u;
        finished = true;
        print_result(passed ? "PASS" : "FAIL");
        return;
    }
#if OPENREF_AUDIO_PROTOCOL_REQUEST_TEST
    return;
#else
    if (frames_queued >= OPENREF_AUDIO_PROTOCOL_TEST_TRANSFERS ||
        test_adapter->transport.audio_tx.count != 0u ||
        test_adapter->transfer_active) {
        return;
    }
    uint32_t now = RAIL_GetTime();
    if ((int32_t)(now - next_transfer_us) < 0) {
        return;
    }
    openref_audio_link_frame_t frame = {
        .kind = OPENREF_AUDIO_LINK_REMOTE_AUDIO,
        .source_id = 2u,
        .flags = OPENREF_AUDIO_LINK_FLAG_FRAME_0_VALID |
                 OPENREF_AUDIO_LINK_FLAG_FRAME_1_VALID,
        .sequence = (uint16_t)frames_queued,
        .timestamp_us = now,
    };
    for (uint32_t i = 0u; i < sizeof(frame.payload); i++) {
        frame.payload[i] = payload_pattern(frame.sequence, i);
    }
    if (!openref_audio_fg23_queue(test_adapter, &frame)) {
        semantic_errors++;
        return;
    }
    frames_queued++;
    next_transfer_us = now + TEST_INTERVAL_US;
#endif
}
