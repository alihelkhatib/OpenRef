# STM32 Nucleo audio benchmark

This PlatformIO target runs the shared `openref_audio_benchmark.c` workload on
NUCLEO-H723ZG and NUCLEO-H563ZI using Google liblc3 v1.1.3. The
`h563zi-production` environment adds production-style peripheral load without
changing the benchmark's codec inputs or schedule: one encoder, five decoders,
five-source render/mix, PLC every 97 packets, and 10 ms blocks.

## H563 production harness

The harness uses these NUCLEO-H563ZI resources concurrently:

- SAI1 block A master TX: I2S-standard, 16-bit stereo, 16 kHz, circular GPDMA
  on PE4/FS, PE5/SCK, and PE6/SD. Each mixed mono block is duplicated to the two
  output slots in the inactive DMA half.
- SAI1 block B synchronous slave RX: continuous circular GPDMA on PE3/SD. With
  no microphone attached the received samples are synthetic/undefined input;
  its DMA interrupt cadence paces the canonical benchmark. Deliberately, these
  samples do not replace the benchmark's deterministic canonical microphone
  data.
- SPI1 master TX: one 98-byte GPDMA transfer per audio block at 12.5 MHz on
  PA5/SCK and PA7/MOSI. This is a synthetic sink mode, so it verifies DMA
  scheduling and source-buffer integrity but not returned data from an FG23.
  Define `OPENREF_SPI_EXTERNAL_LOOPBACK=1` and jumper PA7 to PA6 to exercise
  full-duplex receive checking.

The `h563zi-production-fg23` environment instead configures SPI1 as a
full-duplex peripheral with hardware NSS. An FG23 controller supplies 98-byte
transactions at 8 MHz on PA5/SCK, PB5/COPI, PG9/CIPO, and PG10/NSS. Both sides
validate deterministic sequence-tagged payloads. Its smoke variant uses 100
warmup blocks, 1,500 measured blocks, and 1,000 external SPI transfers.

The `h563zi-production-fg23-protocol` environment uses the same electrical
path but exchanges CRC-protected `openref_audio_link` frames through the
portable bounded transport queues. The H563 transmits actual LC3 output from
the canonical workload; the FG23 protocol fixture transmits valid sequenced
remote-audio frames. `*-protocol-smoke` is the reduced-duration equivalent.

The `h563zi-production-fg23-request` environment additionally qualifies the
active-low request/reset handshake. H563 PG14 (CN10 pin 12/D2) drives
AUDIO_REQn to FG23 PB2 (breakout pad 11); FG23 PA5 (breakout pad 7) drives
AUDIO_RESETn open-drain to H563 NRST (CN8 pin 5). The FG23 starts an 8 MHz,
98-byte DMA transaction only while a queued H563 LC3 frame asserts the request.
The H563 provides a 500 us request-release interval between queued transfers;
the FG23 services one transaction per observed assertion to bound a stuck-low
request line. A 2.5 ms H563 transfer timeout aborts and rearms the same frame.
Use `*-request-smoke` for the 1,500-block/800-transfer wiring check. FG23 PB3
(pad 15) is not suitable for reset on BRD2600A because it is shared with the
on-board LC-sensor circuit.

The separately named `*-header-*` environments are diagnostics for the
six-wire Arduino-header allocation D13/D11/D12/D10/D3/D2. D10 is PD14 and
cannot be routed to SPI1 hardware NSS, so these environments use SPI software
select while still observing the physical CSn level. D3/PE13 carries
`AUDIO_REQn`; D2/PG14 is observe-only and must not be treated as processor
reset. On the attached H563/BRD2600A pair, D2 measured low because FG23 PB3 is
loaded by the BRD2600A LC-sensor circuit. The four-wire header smoke test passed
1,000/1,000 transfers, but the request-driven LC3 smoke test did not: 23 SPI
timeouts, 13-transfer shortfall, and two remote sequence gaps were observed.
Do not use the header allocation for sustained qualification; move CSn to a
valid SPI1_NSS pin and reset to NRST from FG23 PA5.

Fault-only smoke environments inject and verify bounded recovery without
altering codec work: `*-timeout-recovery-smoke` stalls the FG23 controller,
`*-data-recovery-smoke` injects CRC and sequence faults, and
`*-queue-pressure-smoke` deliberately overfills the four-entry transmit queue.
The result adds `spi_timeouts` and `spi_recoveries`; nominal runs require both
to remain zero.

The normal environment performs 1,000 warmup plus 180,000 measured blocks
(at least 30 minutes). `h563zi-production-smoke` performs 100 plus 1,000 blocks
and is only a quick hardware check. The result is one JSON line at 115200 baud.
`passed` requires the shared 8 ms codec deadline checks, zero audio/SPI/buffer
fault counters, and a valid stack high-water measurement below the 32 KiB
painted probe region.

## Build, flash, and capture

From this directory:

```powershell
python -m platformio run -e h563zi-production-smoke
python -m platformio run -e h563zi-production
python -m platformio run -e h563zi-production-fg23
python -m platformio run -e h563zi-production-fg23-protocol
python -m platformio run -e h563zi-production-fg23-request
python -m platformio run -e h563zi-spi-header-wire-test
python -m platformio run -e h563zi-production-fg23-header-request-smoke
```

The STM32H5 flash algorithm is supplied by the Keil STM32H5 device pack when
using pyOCD. Replace the probe UID and pack path as needed:

```powershell
python -m pyocd load --pack path\to\Keil.STM32H5xx_DFP.2.3.1.pack `
  -t stm32h563zitx -u PROBE_UID `
  .pio\build\h563zi-production\firmware.elf
python -m platformio device monitor -p COM_PORT -b 115200
```

Keep the serial monitor open before resetting the board. A successful full run
reports `requested_blocks: 180000`, `total_blocks_processed: 181000`,
`complete: true`, and `passed: true`. Retain the complete JSON line with the map
file at `.pio/build/h563zi-production/firmware.map`, then validate it from this
directory:

```powershell
python validate_h563_production_result.py result.json
# Reduced-duration development result only:
python validate_h563_production_result.py --smoke result.json
# Fault-smoke modes add one matching expectation:
python validate_h563_production_result.py --smoke --expect-timeout-recovery result.json
python validate_h563_production_result.py --smoke --expect-data-fault-recovery result.json
python validate_h563_production_result.py --smoke --expect-queue-pressure result.json
```

The older `h723zg`, `h563zi`, and `*-smoke` environments remain compute-only
canonical benchmarks. Their build/monitor flow is unchanged.

## Interpretation limits

The request-driven external-FG23 fixture proves full-duplex core SPI wiring,
CRC/sequence framing, request/reset signaling, and bounded-queue operation at
8 MHz alongside CPU, SAI/GPDMA, SPI/GPDMA, interrupt, timing, and buffer
activity. The FG23 endpoint remains a synthetic test fixture rather than the
final radio application. Microphone and audio-output electrical compatibility,
end-to-end audio integrity, and application-level radio backpressure remain to
be tested with the intended devices.
