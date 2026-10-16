# Alif Ensemble E7 production-qualification plan

Date: 2026-09-12  
Candidate: Ensemble E7 `AE722F80F55D5LS`, revision B4, RTSS-HP Cortex-M55  
Decision status: **not selected** -- CPU timing is passed; power, physical I/O,
and peer-link evidence are open.

## Evidence already obtained

The actual E7 AppKit passed the canonical paced CPU/codec workload on the M55
HP: 180,000 measured 10 ms blocks, zero deadline misses, and a worst-case
processor time of 1,043 us. This is 6,957 us below the 8,000 us requirement.
See `20260912-alif-e7-appkit-hardware-result.md` for the hash-bound raw result
and toolchain provenance.

This does **not** qualify the candidate as a production replacement. It proves
only that the compute portion of the workload is viable on this particular E7.
The candidate is not evidence for the originally screened E3 part.

The E7 AppKit PDM microphone DMA gate has also passed.  The probe uses the
on-board PDM_C2/PDM_D2 microphone pair (channels 4/5), DMA0 request 31 in
event-router group 2, and Alif's documented channel DSP settings.  It captured
32 nonzero PCM DMA blocks on hardware.  The reproducible result and raw RTT
log are recorded in `20260912-alif-e7-pdm-dma-probe-result.md`.  This is a
bring-up gate only; it does not verify I2S playback, LC3 integration, radio
traffic, endurance, or power.

The E7 I2S2 TX-DMA gate has passed separately: four 10 ms stereo blocks were
accepted, transferred, and reclaimed by the DMA callbacks.  The probe uses
DMA0 request 30 in event-router group 1 on physical DMA channel 1, avoiding
the PDM channel.  See `20260912-alif-e7-i2s-dma-probe-result.md`.  No codec or
speaker was observed, so this proves digital I2S/DMA completion only, not
analog playout integrity.

## Bench fixture required

| Item | Why it is needed | Current state |
|---|---|---|
| E7 AppKit `AE722F80F55D5LS` rev B4 | Target M55-HP under test | connected and flashed |
| Isolated current meter or power analyser, two channels | Measure the E7 3.3 V and 1.8 V domains through J3 and J4 | not connected |
| FG23 development board with an OpenRef processor-link test image | The ICD makes FG23 the SPI controller; an E7-only loopback cannot validate this contract | not connected |
| Harness and a verified AppKit pin/connector map | SPI COPI/CIPO/SCLK/CSn, request, reset, common ground, and a timing marker | not defined; do not infer from multiplexed MCU pins |
| Audio stimulus and capture | Exercise the onboard PDM microphone/audio codec path and check playout | PDM capture and I2S DMA proven; codec/speaker observation not connected |
| Logic analyser (four SPI signals plus request/reset/marker) | Verify 98-byte transactions, 8 MHz clock, latency, and reset recovery | not connected |

The AppKit guide identifies J3 as the 3.3 V current link and J4 as the 1.8 V
current link. It also identifies onboard PDM microphones, I2S microphone ports,
and an audio codec. Those facts make the AppKit suitable for a controlled
bring-up fixture, but do not publish a production-radio pin assignment.

Do not bridge the E7 and FG23 power rails. Power each board independently,
connect a common ground, and pass only 3.3 V-compatible digital I/O. Remove
only the current-link jumper being measured and put the analyser across that
link; do not use the USB source current as the MCU-current reading because it
includes the debugger, display, Wi-Fi/BLE, and other AppKit loads.

## Firmware integration gates

1. Enable the Alif PDM driver with `CONFIG_ALIF_PDM_USE_DMA=y`, a defined
   Event Router/PL330 channel, and a 16 kHz mono DMA capture buffer.
2. Enable a selected I2S instance with `CONFIG_I2S_DW_USE_DMA=y`, assigned DMA
   RX/TX channels, and a codec-clock/pin configuration verified against the
   AppKit schematic or authoritative connector drawing. I2S2 TX-DMA is proven;
   output observation and its production codec path remain open.
3. Bind the portable processor-link state machine in
   `firmware/common/openref_audio_transport.*` to a DMA-capable SPI peripheral
   endpoint. The FG23 stays controller; every transaction is exactly 98 bytes
   and the request/reset behavior remains that of OR-ICD-005.
4. Put code, LC3 state, PCM ping-pong buffers, DMA descriptors, and stacks in
   named memory regions. Capture the final map and cache-maintenance policy.
5. Run a one-hour end-to-end workload: one locally captured talker and five
   received sources, the prescribed PLC cadence, and concurrent PDM/I2S/SPI
   DMA. Inject a corrupted frame, delayed transaction, request stuck active,
   and peer reset. Preserve raw RTT/serial logs and logic traces.

The PDM bring-up route is deliberately fixed to the E7 HP-specific value:
DMA0 request 31, event-router group 2, physical DMA channel 0.  This comes
from the `AE722F80F55D5` CMSIS `soc_dma_map.h`; the generic Zephyr PDM binding's
request-19/group-0 example did not work on the E7 HP hardware.  I2S and FG23
SPI pins/channels remain unassigned until their physical fixture is verified.
The I2S2 probe uses the board's P8_2/P8_3/P8_4 SDO/SCLK/WS pinctrl and DMA0
request 30, group 1, physical channel 1; it must not be treated as a final
codec connector assignment.

## Power measurement contract

For each state, record 60 s of simultaneous J3/J4 samples after a 10 s settle,
with USB/J-Link, display, camera, Wi-Fi/BLE, and any unused board peripherals
either disabled or explicitly reported. Report each rail separately and the
equivalent 3.3 V current:

`I_equiv_3v3_mA = I_J3_mA + (1.8 / 3.3) * I_J4_mA`

| State | Firmware load | Required recorded values |
|---|---|---|
| Idle | runtime alive; audio/radio queues empty | J3/J4 mean and peak, equivalent current |
| One talker | PDM capture, LC3 encode, local playout, 50 Hz link service | same, plus audio/SPI counters |
| Six talkers | one capture/encode plus five decoder/mixer sources and PLC cadence | same, plus deadline/DMA/queue counters |

The existing benchmark JSON has fields for these three currents, but the
repository has **no approved power ceiling** and the BF706 is timing-rejected,
not a valid power baseline. The measurements can be collected now; production
promotion remains blocked until a system power allocation supplies a limit for
the audio-processor domain.

## Go/no-go rule

Recommend **go** only when a hash-bound same-image result passes the canonical
timing validator, all PDM/I2S/SPI DMA counters remain clean during the
end-to-end stress run, the FG23 link meets the 8 MHz/98-byte/request/reset ICD,
audio integrity is verified, and measured power is within an approved domain
budget. Otherwise recommend **no-go/defer** and retain E7 solely as a
timing-viable candidate.

As of this plan, the recommendation is **defer**. The next executable firmware
step is to connect the proven PDM and I2S DMA seams to the LC3 workload; in
parallel, connect the analyser and an FG23 harness, then freeze the pin/rail
mapping in the fixture record before the end-to-end stress run.
