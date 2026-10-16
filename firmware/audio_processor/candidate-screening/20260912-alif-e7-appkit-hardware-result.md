# Alif Ensemble E7 AppKit hardware benchmark result

Date: 2026-09-12  
Decision: **E7 is timing-viable for the OpenRef processor workload; it is not
yet selected for production.**

## Hardware and image

The board was identified by the Alif Security Toolkit while flashing as
`AE722F80F55D5LS`, revision B4, executing the RTSS-HP Cortex-M55 target
`alif_e7_ak/ae722f80f55d5xx/rtss_hp`. This is an E7 AppKit, not the E3
candidate originally prepared for comparison with BF706.

| Input | Value |
|---|---|
| Alif Zephyr | `b728a3274037e790562fcd564f717edba7facd65` |
| Zephyr SDK / compiler | 0.17.0 / Arm GNU 12.2.0 |
| liblc3 | `48bbd3eacd36e99a57317a0a4867002e0b09e183` |
| OpenRef checkout | `4b35140900eb6b62d9190f42b67bdb361117a10a` |
| ELF SHA-256 | `f5b7a9af65ae22c5cf9e4d0be9d5650fa28c3c05d4a8f372931fc23a8b53be8b` |
| Console evidence | J-Link RTT, fixed control block at `0x20001010` |

The target runs the unmodified portable processor benchmark with one real
liblc3 encoder, five independent persistent liblc3 decoders, five-source
mixing, and real liblc3 PLC (`lc3_decode(NULL, 0, ...)`). It is paced by a
Zephyr 10 ms timer. Timing accumulates deltas from the M55 32-bit cycle counter
before conversion to microseconds, so counter wraps cannot fabricate long
durations during this 30-minute run. The RTT terminal buffer is 4 KiB and
blocking only for the final report, after the timing interval ends.

## Result

| Metric | Result | Acceptance |
|---|---:|---:|
| Warmup + measured pacing ticks | 181,000 | 181,000 |
| Measured blocks completed | 180,000 | 180,000 |
| PLC calls | 927 | 927 |
| Encode / decode / processing failures | 0 / 0 / 0 | 0 / 0 / 0 |
| Pacing overruns / deadline misses | 0 / 0 | 0 / 0 |
| Worst encode / render / total | 363 / 689 / **1,043 us** | total <= 8,000 us |
| Average encode / render / total | 345 / 641 / 987 us | recorded |
| Stack high-water | 5,288 B | recorded |
| Elapsed paced time | 1,810,001,150 us | approximately 1,810,000,000 us |

The E7 worst total is 6,957 us below the OpenRef 8 ms selection limit. It is
therefore strong evidence that the attached E7 M55 HP core can replace the
BF706 **for this CPU/codec timing workload**.

## What this does not establish

This result must not be used to select E3: E7 and E3 are distinct purchasable
devices with different memory, power, and peripheral envelopes. It also is not
a production acceptance yet. The repository validator intentionally rejects the
timing-only result because these required same-image measurements remain absent:

1. Explicit memory-placement/map evidence for code, codec state, and hot
   buffers.
2. Measured idle, one-talker, and six-talker supply current with instrument and
   radio state recorded.
3. Real audio I/O and processor-link DMA integration on the selected board.

The raw RTT result and timing-only JSON are retained under
`artifacts/local/alif-e7-appkit-rtt-run-2/` (ignored from version control).
The prior capture under `artifacts/local/alif-e7-appkit-rtt-run/` is discarded
as timing evidence because its absolute 32-bit-cycle conversion wrapped and
its 1 KiB RTT buffer truncated the report.
