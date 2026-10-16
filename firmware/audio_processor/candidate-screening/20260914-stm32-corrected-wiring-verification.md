# Corrected STM32/FG23 wiring verification

Date: 2026-09-14

## Wiring under test

Both nodes use FG23 PB0 to D13/SCLK, PA7 to D11/COPI, PA8 to D12/CIPO,
PB1 to D24/SPI1_NSS, PB2 to D3/AUDIO_REQn, PA5 (open drain) to NRST, and a
common ground. PB3 and D2 are disconnected and the independently USB-powered
3.3 V rails are not joined.

## Results

| Node | Processor | Test | Result |
|---|---|---|---|
| A | NUCLEO-H563ZI | Post-rewire dedicated D3 request pulse test | PASS: H563 PE13 repeatedly asserted/released and FG23 PB2 counted the pulses (`ReqLowSamples` and `ReqTransitions` advanced) |
| A | NUCLEO-H563ZI | Post-rewire PA5 to NRST test | PASS: resetting only the FG23 produced a fresh H563 boot, independently proving the reset connection |
| A | NUCLEO-H563ZI | Post-rewire 1,000 full-duplex 98-byte transfers, 8 MHz, mode 0, MSB first | PASS: 1,000/1,000 at both endpoints; zero corruption, DMA errors, start errors, or timeouts |
| A | NUCLEO-H563ZI | Post-rewire 800-frame request-driven production protocol smoke | PASS at both endpoints: 800/800 audio frames, zero malformed/stale/corrupt buffers, gaps, overruns, SPI errors, or timeouts; maximum H563 request-to-completion latency 476 us |
| B | NUCLEO-H723ZG | Post-rewire 1,000 full-duplex 98-byte transfers, 1 MHz, mode 0, MSB first | PASS: 1,000/1,000 at both endpoints; zero corruption or DMA/SPI errors |
| B | NUCLEO-H723ZG | Post-rewire 8 MHz repeat qualification | PASS twice: 2,000/2,000 cumulative full-duplex 98-byte transfers at both endpoints; zero corruption, DMA/SPI errors, start errors, or timeouts |
| B | NUCLEO-H723ZG | D3 request observation | PASS: FG23 transfer count advanced once per H723 PE13 assertion |
| B | NUCLEO-H723ZG | PA5 to NRST | PASS: resetting/initializing the FG23 repeatedly rebooted the H723 |

## Verdict

Node A is fully qualified on the corrected wiring at the intended 8 MHz,
including independent request/reset proof and the production protocol smoke.
The protocol fixture's periodic serial monitor was removed because its long,
blocking 115200-baud diagnostic line delayed request servicing and created
false H563 watchdog timeouts; with the non-perturbing fixture the original
2.5 ms watchdog passed with a measured maximum of 476 us.

Node B is also qualified on the corrected wiring at the intended 8 MHz. Two
back-to-back runs completed 2,000 transfers with zero corruption or transport
errors at either endpoint. Earlier runs showed payload corruption and, after an
intermediate adjustment, complete SCLK loss; the soft-NSS diagnostic reproduced
the no-clock result and ruled out CSn gating. Reseating the wiring restored a
clean, repeatable link without firmware timing, slew-rate, or protocol changes.

Both independent processor-to-radio links therefore satisfy the wired-link
gate. The next qualification gate is deterministic bidirectional transport
through H563-to-FG23-A, the FG23 RF hop, and FG23-B-to-H723.
