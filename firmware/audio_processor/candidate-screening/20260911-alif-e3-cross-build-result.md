# Alif Ensemble E3 cross-build admission result

Date: 2026-09-11  
Decision: **admitted to a paced hardware benchmark; not yet qualified.**

## Candidate and workload

The candidate is Alif Ensemble E3's M55 high-performance core on an Ensemble
E7 DevKit configured as E3: Zephyr board
`alif_e7_dk/ae302f80f55d5xx/rtss_hp` (AE302F80F55D5XX). The image runs the
unchanged OpenRef processor benchmark: 16 kHz/10 ms/40-byte LC3, one encoder,
five independent decoders, five-source mixing, and the canonical PLC schedule.

The new target adapter uses the Zephyr manifest's public `liblc3` module for
the encoder and five persistent decoders. It calls `lc3_decode(NULL, 0, ...)`
for packet-loss concealment, which is liblc3's PLC entry path. It does not use
a codec stub, an NPU, or an E7 Cortex-A32 core.

## Reproducible cross-build evidence

| Input | Value |
|---|---|
| Alif Zephyr source | `alifsemi/zephyr_alif` `b728a3274037e790562fcd564f717edba7facd65` |
| Zephyr SDK | 0.17.0; Arm GNU 12.2.0 |
| liblc3 | `48bbd3eacd36e99a57317a0a4867002e0b09e183` (the manifest-pinned source) |
| Build command | `tools/build_alif_e3_openref_benchmark.ps1` with the E3 board, liblc3 root, and Zephyr SDK root |
| ELF SHA-256 | `668ee322cb848283a196a51489609406e4923c98433e8b7d15bfb2b1fd098d44` |
| ELF size | 148,088 text, 4,728 data, 41,835 BSS (194,651 bytes combined) |
| Linker memory report | 152,820 B flash (4.16% of 3.5 MiB), 42,728 B RAM (4.07% of 1 MiB) |
| Compiler target | `-mcpu=cortex-m55 -mthumb -mfloat-abi=hard` |

The successful link includes `openref_audio_benchmark.c`,
`openref_alif_e3_lc3.c`, and all twelve liblc3 algorithm sources. The linked
benchmark state is 3,480 bytes and its six persistent codec contexts occupy
18,352 bytes of BSS. This is strong build-integration evidence, not execution
or power evidence. The generated target configuration sets its cycle counter to
400,000,000 Hz; the actual board's clock configuration remains a required
recorded provenance field, rather than an inferred timing claim.

## Board-run readiness

The host has an Alif on-board SEGGER J-Link on COM15 (serial `1219861469`),
and SEGGER Commander 9.76 identifies its probe firmware as
`J-Link-OB-E1-AlifSemi`. A read-only SWD attach identifies a Cortex-M55 r1p0
with 32 KiB I-cache, 32 KiB D-cache, and 1.8 V target reference. This confirms
an Alif M55 platform, but does not establish the required `AE302F80F55D5XX`
E3 part number; the probe firmware name makes it unsafe to infer that it is an
E3 DevKit. The Alif Security Toolkit required by the Zephyr `alif_flash` runner
is not installed, so no flash attempt was made. That prevents accidentally
programming a non-E3 target through the attached probe.

`tools/capture_alif_e3_openref_benchmark.ps1` now preserves the UART log,
extracts the one result JSON object, binds the required silicon/map/current
provenance, and invokes the repository validator after an E3 DevKit is
positively identified and deliberately flashed.

## Attached E7 AppKit check

The attached board was positively identified by the installed Alif Security
Toolkit as `AE722F80F55D5LS`, revision B4: an **E7**, not the E3 candidate.
The E7 RTSS-HP image was built and written successfully through its on-board
J-Link, but its first 35-minute COM15 capture contained zero bytes. This is a
board-routing prerequisite rather than a timing result: the AppKit factory J15
setting connects J-Link CDC to SEUART, while the Zephyr RTSS-HP console is
UART4. The AppKit guide requires programming at SEUART and then moving J15 to
the UART4 user-UART setting. No E7 timing, current, or pass/fail claim is
recorded from the empty capture. A subsequent E7 run must carry an E7 target
label and must not be used to qualify E3.

## BF706 comparison and decision

BF706 is rejected for production because its same-class codec workload reached
4,028,539 cycles on the permanent deterministic slow vector and 5,015,415
cycles on the live run at 400 MHz. E3 has a 400 MHz M55 with Helium/MVE and its
cross-build is now proven; those facts make it a credible replacement candidate,
but do not predict a worst-case duration.

The target must be flashed to the E3-configured DevKit and run for the full
181,000 paced ticks. It can pass only with all 180,000 measured blocks, 927
PLC calls, zero pacing overruns/failures/deadline misses, and a maximum total
time at or below 8,000 us. Stack high-water and idle/one-talker/six-talker
current must be captured with the same build. Until that target evidence
exists, E3 must not replace BF706 in the wearable schematic or production
build.
