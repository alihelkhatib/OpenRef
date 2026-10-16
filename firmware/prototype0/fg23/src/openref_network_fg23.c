#include "openref_network_fg23.h"

#ifdef OPENREF_APP_NETWORK

#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "app_common.h"
#include "openref_network.h"
#include "openref_network_packet.h"

#ifndef OPENREF_APP_NETWORK_NODE_ID
#define OPENREF_APP_NETWORK_NODE_ID 1u
#endif
#ifndef OPENREF_APP_NETWORK_MEMBER_MASK
#define OPENREF_APP_NETWORK_MEMBER_MASK 0x0fu
#endif

#define OPENREF_NETWORK_MEMBER_MASK OPENREF_APP_NETWORK_MEMBER_MASK
#define OPENREF_NETWORK_SCHEDULE_LEAD_US 500u
#define OPENREF_NETWORK_CONTROL_SLOT_US 15000u
#define OPENREF_NETWORK_IDLE_REPORT_US 100000u
#define OPENREF_NETWORK_CATCHUP_SLOT_US 7500u
#define OPENREF_NETWORK_CATCHUP_PERIOD_US 40000u

typedef struct {
    uint32_t samples;
    uint64_t sum_us;
    uint32_t minimum_us;
    uint32_t maximum_us;
    uint32_t histogram[6];
} latency_stats_t;

static openref_network_state_t network_state;
static bool network_configured;
static bool tx_pending;
static bool heartbeat_pending;
static bool schedule_synchronized;
static uint16_t audio_sequence;
static uint16_t heartbeat_sequence;
static uint32_t tx_completion_snapshot;
static uint32_t tx_success_snapshot;
static uint64_t next_audio_slot_us;
static uint64_t next_control_slot_us;
static uint64_t next_catchup_slot_us;
static uint32_t rx_packets;
static uint32_t parse_failures;
static uint32_t schedule_failures;
static uint32_t rx_anomalies;
static uint32_t audio_rx_drops;
static uint32_t audio_tx_frames;
static uint32_t audio_rx_frames;
static uint32_t rx_timestamp_failures;
static uint32_t max_rx_processing_delay_us;
static uint32_t audio_slots_skipped;
static uint32_t catchup_tx_frames;
static latency_stats_t ingress_latency;
static latency_stats_t rf_latency;
static uint64_t last_audio_activity_us;
static bool audio_activity_seen;
static bool idle_reported;
static openref_audio_fg23_t *audio_adapter;
static openref_audio_transport_t *audio_transport;
static openref_audio_link_frame_t pending_audio;
static bool pending_audio_valid;

static void mark_audio_activity(uint64_t now_us);
static void report_stats(void);
static uint64_t next_periodic_slot(
    uint64_t origin_us,
    uint32_t offset_us,
    uint32_t period_us,
    uint64_t not_before_us);

static void record_latency(latency_stats_t *stats, uint32_t latency_us)
{
    if (stats->samples == 0u || latency_us < stats->minimum_us) {
        stats->minimum_us = latency_us;
    }
    if (latency_us > stats->maximum_us) {
        stats->maximum_us = latency_us;
    }
    stats->samples++;
    stats->sum_us += latency_us;
    uint32_t bucket = latency_us < 1000u ? 0u :
        latency_us < 2000u ? 1u : latency_us < 5000u ? 2u :
        latency_us < 10000u ? 3u : latency_us < 20000u ? 4u : 5u;
    stats->histogram[bucket]++;
}

static uint32_t rf_receive_latency_us(uint8_t source_id, uint32_t received_us)
{
    uint64_t not_before = received_us > network_state.config.superframe_us
        ? received_us - network_state.config.superframe_us : 0u;
    uint64_t slot = next_periodic_slot(
        network_state.schedule_origin_us,
        (source_id - 1u) * network_state.config.slot_spacing_us,
        network_state.config.superframe_us,
        not_before);
    if (slot > received_us && slot >= network_state.config.superframe_us) {
        slot -= network_state.config.superframe_us;
    }
    while (slot + network_state.config.superframe_us <= received_us) {
        slot += network_state.config.superframe_us;
    }
    uint32_t latency_us = (uint32_t)(received_us - slot);
    if (latency_us > network_state.config.superframe_us / 2u) {
        latency_us = network_state.config.superframe_us - latency_us;
    }
    return latency_us;
}

static uint32_t tx_completion_count(void)
{
    return counters.userTx + counters.userTxAborted + counters.userTxBlocked +
        counters.userTxUnderflow;
}

static uint64_t next_periodic_slot(
    uint64_t origin_us,
    uint32_t offset_us,
    uint32_t period_us,
    uint64_t not_before_us)
{
    uint64_t candidate = origin_us + offset_us;
    if (candidate < not_before_us) {
        uint64_t elapsed = not_before_us - candidate;
        candidate += ((elapsed + period_us - 1u) / period_us) * period_us;
    }
    return candidate;
}

static uint64_t next_catchup_slot(uint64_t origin_us, uint64_t not_before_us)
{
    uint32_t node_phase_us = network_state.config.node_id == 2u
        ? network_state.config.superframe_us : 0u;
    return next_periodic_slot(
        origin_us,
        OPENREF_NETWORK_CATCHUP_SLOT_US + node_phase_us,
        OPENREF_NETWORK_CATCHUP_PERIOD_US,
        not_before_us);
}

static bool catchup_ready(void)
{
    if (network_state.config.member_mask != 0x03u ||
        network_state.config.node_id > 2u || audio_transport == NULL) {
        return false;
    }
    uint32_t queued = audio_transport->audio_rx.count;
    if (pending_audio_valid) {
        queued++;
    }
    return queued >= 2u;
}

static void start_rx(void)
{
    rxHeld = true;
    (void)RAIL_StartRx(railHandle, channel, NULL);
}

static void process_rx(void)
{
    while (packetsHeld > 0u) {
        RAIL_RxPacketInfo_t info;
        RAIL_RxPacketHandle_t handle = RAIL_GetRxPacketInfo(
            railHandle, RAIL_RX_PACKET_HANDLE_OLDEST_COMPLETE, &info);
        if (handle == RAIL_RX_PACKET_HANDLE_INVALID) {
            return;
        }

        RAIL_RxPacketDetails_t details;
        bool timestamp_valid =
            RAIL_GetRxPacketDetailsAlt(railHandle, handle, &details) ==
                RAIL_STATUS_NO_ERROR &&
            details.timeReceived.packetTime != RAIL_PACKET_TIME_INVALID;
        RAIL_Time_t processed_us = RAIL_GetTime();
        RAIL_Time_t received_us = timestamp_valid
            ? details.timeReceived.packetTime
            : processed_us;
        if (!timestamp_valid) {
            rx_timestamp_failures++;
        } else {
            uint32_t processing_delay_us = (uint32_t)(processed_us - received_us);
            if (processing_delay_us > max_rx_processing_delay_us) {
                max_rx_processing_delay_us = processing_delay_us;
            }
        }

        uint8_t packet[OPENREF_NETWORK_PACKET_BYTES];
        bool copied = info.packetStatus == RAIL_RX_PACKET_READY_SUCCESS &&
            info.packetBytes == sizeof(packet);
        if (copied) {
            RAIL_CopyRxPacket(packet, &info);
        }
        (void)RAIL_ReleaseRxPacket(railHandle, handle);
        if (packetsHeld > 0u) {
            packetsHeld--;
        }

        openref_proto0_packet_header_t header;
        if (!copied || !openref_network_parse_packet(packet, sizeof(packet), &header)) {
            parse_failures++;
            continue;
        }
        if (header.source_id == network_state.config.node_id) {
            continue;
        }

        rx_packets++;
        if (header.kind == OPENREF_PROTO0_PACKET_HEARTBEAT) {
            openref_network_heartbeat_t heartbeat;
            if (!openref_network_parse_heartbeat(packet, sizeof(packet), &heartbeat)) {
                parse_failures++;
            } else {
                int64_t clock_offset_us = (int64_t)received_us -
                    (int64_t)header.tx_timestamp_us;
                uint64_t local_schedule_origin_us = (uint64_t)(
                    (int64_t)heartbeat.schedule_origin_us + clock_offset_us);
                if (!openref_network_receive_heartbeat(
                    &network_state,
                    header.source_id,
                    heartbeat.coordinator_epoch,
                    local_schedule_origin_us,
                    received_us)) {
                    parse_failures++;
                } else {
                    schedule_synchronized = true;
                    next_audio_slot_us = next_periodic_slot(
                        network_state.schedule_origin_us,
                        (network_state.config.node_id - 1u) * network_state.config.slot_spacing_us,
                        network_state.config.superframe_us,
                        (uint64_t)RAIL_GetTime() + OPENREF_NETWORK_SCHEDULE_LEAD_US);
                    next_catchup_slot_us = next_catchup_slot(
                        network_state.schedule_origin_us,
                        (uint64_t)RAIL_GetTime() + OPENREF_NETWORK_SCHEDULE_LEAD_US);
                }
            }
        } else if (header.kind == OPENREF_PROTO0_PACKET_AUDIO_FRAME) {
            uint16_t missing = 0u;
            openref_network_rx_result_t result = openref_network_receive_audio_timestamped(
                &network_state,
                header.source_id,
                header.sequence,
                header.tx_timestamp_us,
                &missing);
            if (result == OPENREF_NETWORK_RX_GAP ||
                result == OPENREF_NETWORK_RX_DUPLICATE ||
                result == OPENREF_NETWORK_RX_STALE) {
                rx_anomalies++;
            }
            if (result == OPENREF_NETWORK_RX_FIRST ||
                result == OPENREF_NETWORK_RX_IN_ORDER ||
                result == OPENREF_NETWORK_RX_GAP) {
                openref_audio_link_frame_t frame = {
                    .kind = OPENREF_AUDIO_LINK_REMOTE_AUDIO,
                    .source_id = header.source_id,
                    .flags = OPENREF_AUDIO_LINK_FLAG_FRAME_0_VALID |
                             OPENREF_AUDIO_LINK_FLAG_FRAME_1_VALID,
                    .sequence = header.sequence,
                    .timestamp_us = (uint32_t)header.tx_timestamp_us,
                    .local_timestamp_us = (uint32_t)received_us,
                };
                if (result == OPENREF_NETWORK_RX_GAP) {
                    frame.flags |= OPENREF_AUDIO_LINK_FLAG_DISCONTINUITY;
                }
                memcpy(frame.payload, &packet[OPENREF_PROTO0_HEADER_BYTES],
                       OPENREF_NETWORK_PAYLOAD_BYTES);
                uint32_t overruns = audio_transport == NULL ? 0u :
                    audio_transport->audio_tx.overruns;
                if (audio_transport == NULL ||
                    !openref_audio_transport_queue(audio_transport, &frame) ||
                    audio_transport->audio_tx.overruns != overruns) {
                    audio_rx_drops++;
                } else {
                    audio_rx_frames++;
                    record_latency(
                        &rf_latency,
                        rf_receive_latency_us(header.source_id, received_us));
                    mark_audio_activity(received_us);
                }
            }
        }
    }
}

static bool schedule_packet(bool heartbeat, uint64_t scheduled_us)
{
    uint8_t packet[OPENREF_NETWORK_PACKET_BYTES];
    uint16_t length;
    if (heartbeat) {
        openref_network_heartbeat_t body = {
            .coordinator_epoch = network_state.coordinator_epoch,
            .schedule_origin_us = network_state.schedule_origin_us,
        };
        length = openref_network_build_heartbeat_packet(
            network_state.config.node_id,
            ++heartbeat_sequence,
            scheduled_us,
            &body,
            packet,
            sizeof(packet));
    } else {
        if (!pending_audio_valid && audio_transport != NULL) {
            pending_audio_valid = openref_audio_transport_pop_audio(
                audio_transport, &pending_audio);
            if (pending_audio_valid) {
                mark_audio_activity(RAIL_GetTime());
            }
        }
        if (!pending_audio_valid) {
            return false;
        }
        length = openref_network_build_audio_packet_with_payload(
            network_state.config.node_id,
            pending_audio.sequence,
            scheduled_us,
            pending_audio.payload,
            packet,
            sizeof(packet));
    }
    if (length != sizeof(packet) ||
        RAIL_WriteTxFifo(railHandle, packet, length, true) != length) {
        schedule_failures++;
        return false;
    }

    RAIL_ScheduleTxConfig_t config = {
        .when = (RAIL_Time_t)scheduled_us,
        .mode = RAIL_TIME_ABSOLUTE,
        .txDuringRx = RAIL_SCHEDULED_TX_DURING_RX_POSTPONE_TX,
    };
    tx_completion_snapshot = tx_completion_count();
    tx_success_snapshot = counters.userTx;
    RAIL_Status_t status = RAIL_StartScheduledTx(
        railHandle, channel, RAIL_TX_OPTIONS_DEFAULT, &config, NULL);
    if (status != RAIL_STATUS_NO_ERROR) {
        schedule_failures++;
        start_rx();
        return false;
    }
    tx_pending = true;
    if (!heartbeat) {
        if (pending_audio.local_timestamp_us != 0u) {
            record_latency(
                &ingress_latency,
                (uint32_t)((uint32_t)scheduled_us -
                    pending_audio.local_timestamp_us));
        }
        audio_sequence = pending_audio.sequence;
        pending_audio_valid = false;
        audio_tx_frames++;
    }
    return true;
}

static void mark_audio_activity(uint64_t now_us)
{
    last_audio_activity_us = now_us;
    audio_activity_seen = true;
    idle_reported = false;
}

static void report_latency(const char *stage, const latency_stats_t *stats)
{
    printf("{{(openrefLatency)}{Node:%u}{Stage:%s}{Samples:%lu}{MinUs:%lu}{MaxUs:%lu}{MeanUs:%lu}{Lt1ms:%lu}{Ms1to2:%lu}{Ms2to5:%lu}{Ms5to10:%lu}{Ms10to20:%lu}{Ge20ms:%lu}}}\r\n",
           (unsigned int)network_state.config.node_id,
           stage,
           (unsigned long)stats->samples,
           (unsigned long)stats->minimum_us,
           (unsigned long)stats->maximum_us,
           (unsigned long)(stats->samples == 0u ? 0u :
               stats->sum_us / stats->samples),
           (unsigned long)stats->histogram[0],
           (unsigned long)stats->histogram[1],
           (unsigned long)stats->histogram[2],
           (unsigned long)stats->histogram[3],
           (unsigned long)stats->histogram[4],
           (unsigned long)stats->histogram[5]);
}

static void report_stats(void)
{
    uint32_t gaps = 0u;
    uint32_t duplicates = 0u;
    uint32_t stale = 0u;
    for (uint32_t index = 0u; index < OPENREF_NETWORK_MAX_NODES; index++) {
        gaps += network_state.rx[index].gaps;
        duplicates += network_state.rx[index].duplicates;
        stale += network_state.rx[index].stale;
    }
    printf("\r\n{{(openrefNetFinal)}{Node:%u}{Packets:%lu}{AudioRx:%lu}{AudioTx:%lu}{CatchupTx:%lu}{AudioDrop:%lu}{Gaps:%lu}{Duplicates:%lu}{Stale:%lu}{Anomalies:%lu}{ParseFail:%lu}{ScheduleFail:%lu}{AudioSlotSkip:%lu}{RxTimestampFail:%lu}{MaxRxProcessUs:%lu}{LocalQ:%u}{RemoteQ:%u}{LocalOverrun:%lu}{RemoteOverrun:%lu}{SpiMalformed:%lu}{SpiSeqGaps:%lu}{SpiStartFail:%lu}{SpiTransferFail:%lu}{SpiTimeout:%lu}{Resets:%lu}{RfTxAbort:%lu}{RfTxBlocked:%lu}{RfTxUnderflow:%lu}{RfCrcDrop:%lu}{RfFrameError:%lu}{RfRxFail:%lu}{Coordinator:%u}{Epoch:%lu}}}\r\n",
           (unsigned int)network_state.config.node_id,
           (unsigned long)rx_packets,
           (unsigned long)audio_rx_frames,
           (unsigned long)audio_tx_frames,
           (unsigned long)catchup_tx_frames,
           (unsigned long)audio_rx_drops,
           (unsigned long)gaps,
           (unsigned long)duplicates,
           (unsigned long)stale,
           (unsigned long)rx_anomalies,
           (unsigned long)parse_failures,
           (unsigned long)schedule_failures,
           (unsigned long)audio_slots_skipped,
           (unsigned long)rx_timestamp_failures,
           (unsigned long)max_rx_processing_delay_us,
           audio_transport == NULL ? 0u : (unsigned int)audio_transport->audio_rx.count,
           audio_transport == NULL ? 0u : (unsigned int)audio_transport->audio_tx.count,
           audio_transport == NULL ? 0ul : (unsigned long)audio_transport->audio_rx.overruns,
           audio_transport == NULL ? 0ul : (unsigned long)audio_transport->audio_tx.overruns,
           audio_transport == NULL ? 0ul : (unsigned long)audio_transport->malformed_frames,
           audio_transport == NULL ? 0ul : (unsigned long)audio_transport->sequence_gaps,
           audio_adapter == NULL ? 0ul : (unsigned long)audio_adapter->start_failures,
           audio_adapter == NULL ? 0ul : (unsigned long)audio_adapter->transfer_failures,
           audio_adapter == NULL ? 0ul : (unsigned long)audio_adapter->transfer_timeouts,
           audio_adapter == NULL ? 0ul : (unsigned long)audio_adapter->reset_count,
           (unsigned long)counters.userTxAborted,
           (unsigned long)counters.userTxBlocked,
           (unsigned long)counters.userTxUnderflow,
           (unsigned long)counters.receiveCrcErrDrop,
           (unsigned long)counters.frameError,
           (unsigned long)counters.rxFail,
           (unsigned int)network_state.coordinator_id,
           (unsigned long)network_state.coordinator_epoch);
    report_latency("Ingress", &ingress_latency);
    report_latency("RF", &rf_latency);
    latency_stats_t egress = {0};
    if (audio_adapter != NULL) {
        egress.samples = audio_adapter->remote_egress_samples;
        egress.sum_us = audio_adapter->remote_egress_sum_us;
        egress.minimum_us = audio_adapter->remote_egress_min_us;
        egress.maximum_us = audio_adapter->remote_egress_max_us;
        memcpy(egress.histogram, audio_adapter->remote_egress_histogram,
               sizeof(egress.histogram));
    }
    report_latency("Egress", &egress);
}

void openref_network_fg23_init(void)
{
    network_configured = false;
    pending_audio_valid = false;
    audio_rx_drops = 0u;
    audio_tx_frames = 0u;
    audio_rx_frames = 0u;
    rx_anomalies = 0u;
    rx_timestamp_failures = 0u;
    max_rx_processing_delay_us = 0u;
    audio_slots_skipped = 0u;
    catchup_tx_frames = 0u;
    memset(&ingress_latency, 0, sizeof(ingress_latency));
    memset(&rf_latency, 0, sizeof(rf_latency));
    last_audio_activity_us = 0u;
    audio_activity_seen = false;
    idle_reported = false;
    audio_adapter = NULL;
    audio_transport = NULL;
}

void openref_network_fg23_attach_audio(openref_audio_fg23_t *adapter)
{
    audio_adapter = adapter;
    audio_transport = adapter == NULL ? NULL : &adapter->transport;
}

void openref_network_fg23_process(void)
{
    if (railHandle == NULL) {
        return;
    }
    if (!network_configured) {
        openref_network_config_t config =
            openref_network_default_config((uint8_t)OPENREF_APP_NETWORK_NODE_ID);
        config.member_mask = OPENREF_NETWORK_MEMBER_MASK;
        uint64_t now_us = RAIL_GetTime();
        if (!openref_network_init(&network_state, &config, now_us)) {
            printf("\r\n{{(openrefNetwork)}{Status:SelfTestFail}{Node:%u}}}\r\n",
                   (unsigned int)config.node_id);
            return;
        }
        uint16_t fixed_length = RAIL_SetFixedLength(railHandle, OPENREF_NETWORK_PACKET_BYTES);
        RAIL_ConfigEvents(
            railHandle,
            RAIL_EVENT_TX_STARTED | RAIL_EVENTS_TX_COMPLETION,
            RAIL_EVENT_TX_STARTED | RAIL_EVENTS_TX_COMPLETION);
        logLevel &= (uint8_t)~ASYNC_RESPONSE;
        next_audio_slot_us = next_periodic_slot(
            network_state.schedule_origin_us,
            (config.node_id - 1u) * config.slot_spacing_us,
            config.superframe_us,
            now_us + OPENREF_NETWORK_SCHEDULE_LEAD_US);
        next_control_slot_us = next_periodic_slot(
            network_state.schedule_origin_us,
            OPENREF_NETWORK_CONTROL_SLOT_US,
            config.superframe_us,
            now_us + OPENREF_NETWORK_SCHEDULE_LEAD_US);
        next_catchup_slot_us = next_catchup_slot(
            network_state.schedule_origin_us,
            now_us + OPENREF_NETWORK_SCHEDULE_LEAD_US);
        start_rx();
        schedule_synchronized = network_state.role == OPENREF_NETWORK_COORDINATOR;
        network_configured = true;
        printf("\r\n{{(openrefNetwork)}{Status:Ready}{Node:%u}{Coordinator:%u}{Role:%u}{FixedLength:%u}{RfBitRate:%lu}{NextSlotUs:%lu}}}\r\n",
               (unsigned int)config.node_id,
               (unsigned int)network_state.coordinator_id,
               (unsigned int)network_state.role,
               (unsigned int)fixed_length,
               (unsigned long)RAIL_GetBitRate(railHandle),
               (unsigned long)next_audio_slot_us);
        return;
    }

    process_rx();
    uint64_t now_us = RAIL_GetTime();
    if (audio_activity_seen && !idle_reported && !tx_pending &&
        !pending_audio_valid &&
        (audio_transport == NULL || audio_transport->audio_rx.count == 0u) &&
        now_us - last_audio_activity_us >= OPENREF_NETWORK_IDLE_REPORT_US) {
        report_stats();
        idle_reported = true;
    }
    uint32_t actions = openref_network_tick(&network_state, now_us);
    if ((actions & OPENREF_NETWORK_ACTION_SEND_HEARTBEAT) != 0u) {
        heartbeat_pending = true;
    }
    if ((actions & OPENREF_NETWORK_ACTION_COORDINATOR_TIMEOUT) != 0u) {
        schedule_synchronized = false;
    }
    if ((actions & OPENREF_NETWORK_ACTION_COORDINATOR_CHANGED) != 0u) {
        schedule_synchronized = network_state.role == OPENREF_NETWORK_COORDINATOR;
    }
    if ((actions & (OPENREF_NETWORK_ACTION_COORDINATOR_TIMEOUT |
                    OPENREF_NETWORK_ACTION_COORDINATOR_CHANGED)) != 0u) {
        printf("\r\n{{(openrefElection)}{Node:%u}{Actions:%lu}{Coordinator:%u}{Epoch:%lu}{Role:%u}}}\r\n",
               (unsigned int)network_state.config.node_id,
               (unsigned long)actions,
               (unsigned int)network_state.coordinator_id,
               (unsigned long)network_state.coordinator_epoch,
               (unsigned int)network_state.role);
    }

    if (tx_pending) {
        if (tx_completion_count() > tx_completion_snapshot) {
            tx_pending = false;
            if (counters.userTx == tx_success_snapshot) {
                schedule_failures++;
            }
            start_rx();
        } else {
            return;
        }
    }

    if (!schedule_synchronized) {
        return;
    }

    if (next_audio_slot_us <= now_us + OPENREF_NETWORK_SCHEDULE_LEAD_US) {
        if (pending_audio_valid ||
            (audio_transport != NULL && audio_transport->audio_rx.count != 0u)) {
            audio_slots_skipped++;
        }
        next_audio_slot_us = next_periodic_slot(
            network_state.schedule_origin_us,
            (network_state.config.node_id - 1u) * network_state.config.slot_spacing_us,
            network_state.config.superframe_us,
            now_us + OPENREF_NETWORK_SCHEDULE_LEAD_US);
    }
    if (next_control_slot_us <= now_us + OPENREF_NETWORK_SCHEDULE_LEAD_US) {
        next_control_slot_us = next_periodic_slot(
            network_state.schedule_origin_us,
            OPENREF_NETWORK_CONTROL_SLOT_US,
            network_state.config.superframe_us,
            now_us + OPENREF_NETWORK_SCHEDULE_LEAD_US);
    }

    if (next_catchup_slot_us <= now_us + OPENREF_NETWORK_SCHEDULE_LEAD_US) {
        next_catchup_slot_us = next_catchup_slot(
            network_state.schedule_origin_us,
            now_us + OPENREF_NETWORK_SCHEDULE_LEAD_US);
    }

    bool use_catchup = catchup_ready() &&
        next_catchup_slot_us < next_audio_slot_us;
    uint64_t next_data_slot_us = use_catchup
        ? next_catchup_slot_us : next_audio_slot_us;
    if (heartbeat_pending && next_control_slot_us < next_data_slot_us) {
        if (schedule_packet(true, next_control_slot_us)) {
            heartbeat_pending = false;
            next_control_slot_us += network_state.config.superframe_us;
        }
    } else if (schedule_packet(false, next_data_slot_us)) {
        if (use_catchup) {
            next_catchup_slot_us += OPENREF_NETWORK_CATCHUP_PERIOD_US;
            catchup_tx_frames++;
        } else {
            next_audio_slot_us += network_state.config.superframe_us;
        }
    }
}

#else

void openref_network_fg23_init(void) {}
void openref_network_fg23_attach_audio(openref_audio_fg23_t *adapter)
{
    (void)adapter;
}
void openref_network_fg23_process(void) {}

bool openref_network_fg23_configure_security(
    uint32_t crew_session_id,
    uint32_t boot_counter,
    uint32_t initial_packet_counter,
    const uint8_t *key)
{
    (void)crew_session_id;
    (void)boot_counter;
    (void)initial_packet_counter;
    (void)key;
    return false;
}

bool openref_network_fg23_clear_security(void)
{
    return false;
}

#endif
