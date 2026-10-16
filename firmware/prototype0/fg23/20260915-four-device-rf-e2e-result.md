# Four-device deterministic RF end-to-end result

Date: 2026-09-15

## Topology

`NUCLEO-H563ZI -> FG23 node 1 -> RF -> FG23 node 2 -> NUCLEO-H723ZG`
and the reverse direction ran simultaneously. Both SPI links used the corrected
8 MHz wiring recorded in
`firmware/audio_processor/candidate-screening/20260914-stm32-corrected-wiring-verification.md`.

## Test

Each STM endpoint generated 500 source-specific, sequenced 80-byte payloads at
20 ms intervals. The FG23 bridge copied each local SPI payload into the existing
OpenRef RF audio packet and reconstructed each received RF payload as an
existing remote-audio SPI frame. Each destination verified the source, sequence,
flags, every payload byte, SPI-frame CRC, and all transport counters.

The nodes were reset at the FG23s so radio and processor sequence epochs began
together. Resetting only the processors is intentionally invalid because the
radios retain stale-sequence detection state.

## Result

| Direction | Sent | Received | Corrupt | Gaps | Malformed | TX/RX overruns | SPI errors |
|---|---:|---:|---:|---:|---:|---:|---:|
| H563 / source 1 to H723 | 500 | 500 | 0 | 0 | 0 | 0 / 0 | 0 |
| H723 / source 2 to H563 | 500 | 500 | 0 | 0 | 0 | 0 / 0 | 0 |

FG23 node 1 reported `AudioRx:500`, `AudioTx:500`, `AudioDrop:0`,
`ParseFail:0`, and `ScheduleFail:0`. FG23 node 2 delivered the matching stream;
both STM endpoints emitted `OPENREF_RF_E2E status=PASS`.

## Reproduction

Build processor endpoints from
`firmware/audio_processor/targets/stm32_nucleo`:

```powershell
platformio run -e h563zi-rf-e2e
platformio run -e h723zg-rf-e2e
```

Build distinct radio images from the repository root:

```powershell
.\tools\install_openref_fg23_overlay.ps1 -EnableNetwork -NetworkNodeId 1 -EnableAudioLink
cmake --build C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest\cmake_gcc\build --parallel

.\tools\install_openref_fg23_overlay.ps1 -EnableNetwork -NetworkNodeId 2 -EnableAudioLink
cmake --build C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest\cmake_gcc\build --parallel
```

Save each `.s37` before rebuilding the other node, flash by its explicit probe
serial number, open COM17/COM10/COM16/COM8 at 115200 baud, and reset FG23 node 1
and node 2. Passing requires terminal `PASS` from both STM endpoints and zero
error/drop counters from both radios.

## Verdict

The deterministic bidirectional four-device transport gate passes. This result
was followed by the sustained production gate below.

## LC3 follow-on gate

The same topology was then run with each processor encoding deterministic PCM
into two 40-byte, 10 ms LC3 frames per 80-byte transaction. Each remote
processor decoded only the payload returned through SPI after the RF hop.

| Direction | LC3 packets | LC3 frames decoded | Codec errors | Transport errors |
|---|---:|---:|---:|---:|
| H563 to H723 | 500 | 1,000 | 0 | 0 |
| H723 to H563 | 500 | 1,000 | 0 | 0 |

The H563 decode checksum was `836692875`; the H723 decode checksum was
`3316400054`. Both were non-initial and source-dependent, proving decoded PCM
was produced at both destinations. Rebuild with `h563zi-rf-e2e-lc3` and
`h723zg-rf-e2e-lc3`; reset both FG23s together before capture.

## Sustained production gate

Both directions then ran simultaneously for 300 seconds at one 80-byte LC3
packet every 20 ms per processor: 15,000 packets and 30,000 decoded LC3 frames
per direction. The strict four-port validator passed on 2026-09-15.

| Direction | Sent / received | Loss | Corrupt / gaps | LC3 decoded / errors | Jitter mean / max | Composed latency mean / conservative max-sum |
|---|---:|---:|---:|---:|---:|---:|
| H563 to H723 | 15,000 / 15,000 | 0 (0.000%) | 0 / 0 | 30,000 / 0 | 42 / 2,486 us | 22,823 / 39,128 us |
| H723 to H563 | 15,000 / 15,000 | 0 (0.000%) | 0 / 0 | 30,000 / 0 | 61 / 16,171 us | 33,225 / 68,761 us |

The composed mean is the sum of the source processor request-to-SPI mean,
source-radio ingress mean, destination-radio RF phase mean, and
destination-radio egress mean. The conservative maximum is the sum of the
independently observed stage maxima, not an observed joint-packet percentile.
The follower synchronizes its local schedule origin to the received coordinator
heartbeat timestamp, so its RF phase is approximately zero by definition; the
coordinator measured follower-origin over-air phase at 3,445 us mean and 8,441
us maximum.

Processor results:

| Processor | Max SPI | SPI latency samples / mean | SPI/framing/sequence errors | Queue overruns | Deadline misses | Idle SPI transactions |
|---|---:|---:|---:|---:|---:|---:|
| H563 | 10,045 us | 15,000 / 2,173 us | 0 / 0 / 0 | 0 | 0 | 29,397 |
| H723 | 18,237 us | 15,000 / 2,301 us | 0 / 0 / 0 | 0 | 0 | 26,057 |

Both radios ended with empty local and remote queues, zero queue overruns,
audio drops, CRC/framing/sequence anomalies, timestamp failures, SPI failures,
and RAIL abort/blocked/underflow/CRC/frame/RX errors. Each radio reported one
expected test-start reset. Node 2 used 17 bounded catch-up transmissions; node
1 used none. Node 2's `AudioSlotSkip:2932` telemetry counts heartbeat-driven
schedule replans while audio is queued, not lost packets; exact delivery and
sequence counters are checked independently. The complete per-stage latency
histograms and counters are in
`20260915-four-device-rf-e2e-sustained-result.json.txt`; raw logs are under
`tmp/rf-e2e/sustained-catchup-production-20260915`.

### Failure retained in the record

The first 300-second run was not accepted: H723 sent 15,000 frames but H563
received 14,995. Node 2 reported exactly five `LocalOverrun` events, and node 1
reported five sequence gaps. RF, SPI, framing, and CRC error counters remained
zero. This exposed asynchronous producer/consumer clock drift with equal nominal
50 Hz rates and a four-frame queue. The production correction adds a reserved
7.5 ms catch-up opportunity, alternated between the two configured members and
used only when at least two local frames are queued. It is enabled only for the
explicit two-node membership mask `0x03`; primary TDMA and heartbeat slots and
the 98-byte packet format are unchanged.

### Exact reproduction

Build and save the processor images before building the other environment:

```powershell
platformio run -e h563zi-rf-e2e-sustained
Copy-Item .pio\build\h563zi-rf-e2e-sustained\firmware.bin tmp\rf-e2e\h563-rf-e2e-sustained.bin
platformio run -e h723zg-rf-e2e-sustained
Copy-Item .pio\build\h723zg-rf-e2e-sustained\firmware.bin tmp\rf-e2e\h723-rf-e2e-sustained.bin
```

Build and save each FG23 node before changing the overlay configuration:

```powershell
.\tools\install_openref_fg23_overlay.ps1 -EnableNetwork -NetworkNodeId 1 -NetworkMemberMask 3 -EnableAudioLink
cmake --build C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest\cmake_gcc\build --parallel
Copy-Item C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest\cmake_gcc\build\base\rail_soc_railtest.s37 tmp\rf-e2e\fg23-node1-sustained.s37

.\tools\install_openref_fg23_overlay.ps1 -EnableNetwork -NetworkNodeId 2 -NetworkMemberMask 3 -EnableAudioLink
cmake --build C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest\cmake_gcc\build --parallel
Copy-Item C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest\cmake_gcc\build\base\rail_soc_railtest.s37 tmp\rf-e2e\fg23-node2-sustained.s37
```

Flash by explicit probe serial and run the strict capture:

```powershell
& 'C:\Users\aliel\.silabs\slt\installs\archive\Simplicity Commander\commander.exe' flash tmp\rf-e2e\fg23-node1-sustained.s37 --serialno 440320878
& 'C:\Users\aliel\.silabs\slt\installs\archive\Simplicity Commander\commander.exe' flash tmp\rf-e2e\fg23-node2-sustained.s37 --serialno 440320955
.\tools\run_stm32_fg23_rf_e2e.ps1 -ExpectedPackets 15000 -TimeoutSeconds 330
```

The corrected physical wiring differs from the original assumed Arduino-pin
mapping: both nodes use FG23 `PB1` to STM32 `D24` for hardware SPI1 NSS and FG23
`PA5` to STM32 `NRST`; FG23 `PB3`/STM32 `D2` is disconnected. The 3.3 V rails
remain isolated. See the corrected wiring verification document for the full
pin table and electrical observations.
