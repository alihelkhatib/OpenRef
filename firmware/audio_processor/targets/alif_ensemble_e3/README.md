# Alif Ensemble E3 audio-processor candidate

## Status

**Admitted to a hardware benchmark; not qualified and not selected for
production.**

This target is the Alif Ensemble **E3 high-performance Cortex-M55** running at
400 MHz.  Use an Ensemble E7 DevKit configured as E3 for the first board run:
the public Alif Zephyr board identifier is
`alif_e7_dk/ae302f80f55d5xx/rtss_hp`.  Do not use the E7's Cortex-A32 cores or
its NPU for this benchmark.  They do not execute the portable LC3 workload,
and would make the result incomparable with BF706 and the other MCU candidates.

The E3 HP core has a 400 MHz Cortex-M55 with Helium/MVE, double-precision FPU,
1.25 MiB of zero-wait TCM, and caches.  The family provides I2S, PDM inputs,
DMA, 32-bit timers, and SPI, so it has a plausible path to the OpenRef audio
and radio-link boundaries.  The lower-power 160 MHz M55-HE core is not an
alternative for this codec benchmark; reserve it for supervisory work only if
the HP result passes.

Official references, accessed 2026-09-11:

- [E3 series specifications](https://alifsemi.com/ensemble-e3-series/)
- [E7 DevKit and SDK entry point](https://alifsemi.com/support/kits/ensemble-e7devkit/)
- [Ensemble SDK source](https://github.com/alifsemi/ensemble_SDK)

## Why this is a replacement candidate

The BF706 qualification failed because its LC3 codec path—not mixing—exceeded
the deterministic 10 ms deadline: 4,028,539 cycles on the permanent slow
vector, and 5,015,415 cycles during the live run at 400 MHz.  Its processor
selection target was 8 ms (3,200,000 cycles at its measured clock).

E3 does **not** inherit a timing pass merely from also being a 400 MHz part.
Its credible advantages are a newer M55 core, Helium vector instructions, and
enough local TCM to put LC3 code, state, and hot buffers in deterministic
memory.  Only the canonical paced target run below can establish whether those
advantages eliminate the BF706 worst case.

## Build admission screen

Install an Arm GNU toolchain that supports Cortex-M55/MVE, then run from the
repository root:

```powershell
python tools/screen_audio_processor_candidates.py `
  --compiler C:\toolchains\arm-gnu-toolchain\bin\arm-none-eabi-gcc.exe `
  --profile alif-e3-m55-mve `
  --output artifacts/local/audio-candidate-screen
```

This compiles the portable production workload with
`-mcpu=cortex-m55 -mfloat-abi=hard`, matching the Alif Zephyr E3 RTSS-HP
board's M55/Helium and hard-FPU configuration.  It proves only that the
portable sources compile for the intended instruction set and records their
object footprint.  It does not link an LC3 implementation, program a board,
or make timing/current claims.

## Pinned Zephyr build target

`benchmark_target/` is an executable Zephyr target, not a sketch.  It uses
liblc3's public `lc3_setup_encoder()` and `lc3_setup_decoder()` APIs to allocate
one persistent encoder plus five persistent decoders; passing `NULL` to
`lc3_decode()` selects liblc3's actual PLC path.  The target executes the
unaltered portable runtime once per Zephyr 10 ms timer tick and emits the
standard benchmark JSON line.

It was authored against Alif's public Zephyr fork commit
`b728a3274037e790562fcd564f717edba7facd65` and the `liblc3` commit pinned in
that fork's manifest (`48bbd3eacd36e99a57317a0a4867002e0b09e183`).  Build from
a Zephyr installation containing those revisions and its required Alif HAL and
toolchain:

```powershell
powershell -ExecutionPolicy Bypass -File tools/build_alif_e3_openref_benchmark.ps1 `
  -ZephyrBase C:\work\zephyr_alif `
  -Liblc3Root C:\work\modules\lib\liblc3 `
  -ZephyrSdkInstall C:\work\zephyr-sdk-0.17.0 `
  -Pristine
```

The wrapper fails before build if the board support, liblc3 module, SDK ARM
compiler, or `west` are absent.  Invoke it from the parent of the Zephyr source
checkout (a West workspace) with the `west` environment on `PATH`.  A successful
ELF proves the exact board target, portable sources, and six real liblc3
contexts link together; it is still not timing, pacing, or power evidence until
flashed and captured from the target.

### Attached E7 AppKit is a separate result

`WE310F5` is the Telit Wi-Fi/BLE module, not an Alif MCU marking. It is fitted
to the Alif E7 AI/ML AppKit, whose RTSS-HP target is
`alif_e7_ak/ae722f80f55d5xx/rtss_hp`. The build wrapper permits that board only
as a separately labelled M55 hardware run:

```powershell
powershell -ExecutionPolicy Bypass -File tools/build_alif_e3_openref_benchmark.ps1 `
  -ZephyrBase C:\work\zephyr_alif `
  -Liblc3Root C:\work\modules\lib\liblc3 `
  -ZephyrSdkInstall C:\work\zephyr-sdk-0.17.0 `
  -Board alif_e7_ak/ae722f80f55d5xx/rtss_hp `
  -BuildDirectory artifacts/local/alif-e7-appkit-openref-benchmark -Pristine
```

An E7 timing result can establish that the attached M55 hardware runs this
workload, but it cannot qualify the E3 replacement candidate: E7 and E3 are
different purchasable parts with different memory and power envelopes.

On the AI/ML AppKit, COM15 is J-Link CDC. Its factory J15 setting routes that
port to **SEUART**, not the application console, so a flashed Zephyr image
cannot be captured in that setting. Program the image with J15 at SEUART, then
move J15 to the documented **UART4** user-UART position before opening COM15.
The AppKit user guide documents these jumper selections. Capture the E7 run
with a distinct artifact label:

```powershell
powershell -ExecutionPolicy Bypass -File tools/capture_alif_e3_openref_benchmark.ps1 `
  -SerialPort COM15 -TargetName alif-e7 `
  -ArtifactDirectory artifacts/local/alif-e7-appkit-benchmark-run
```

For a non-invasive AppKit capture that does not require changing J15, fetch
the manifest-pinned `modules/debug/segger` dependency and use Zephyr RTT. The
E7-specific configuration enables RTT, fixes the control block in DTCM, and
uses a blocking 4 KiB terminal buffer so the final JSON cannot be truncated.
The exact control-block address is image-dependent; read `_SEGGER_RTT` from the
ELF with `arm-zephyr-eabi-nm` and pass that address to `JLinkRTTLogger.exe`.
This capture path is for the attached E7 only and does not turn it into E3
qualification evidence.

## Flash and capture on a confirmed E3 DevKit

The connected J-Link must be positively identified as an E3-configured E7
DevKit before programming it. Alif's Zephyr board support uses the
`alif_flash` runner and requires the Alif Security Toolkit; point
`ALIF_SE_TOOLS_DIR` at that toolkit and put SEGGER's J-Link tools on `PATH`.
Then, from the West workspace containing the pinned Alif Zephyr checkout,
flash the already-built E3 RTSS-HP image deliberately:

```powershell
$env:ALIF_SE_TOOLS_DIR = 'C:\work\alif-security-toolkit'
west flash -d C:\work\alif-e3-build-check --runner alif_flash
```

The runner selects `AE302F80F55D5_HP`; do not substitute the E7 part or the HE
core. The target uses UART4 at 115200 8N1. Immediately after flashing, run the
capture tool. It leaves DTR and RTS low, writes raw UART evidence under
`artifacts/local/`, extracts only the benchmark JSON result, and invokes the
repository validator:

```powershell
powershell -ExecutionPolicy Bypass -File tools/capture_alif_e3_openref_benchmark.ps1 `
  -SerialPort COM15
```

That timing-only invocation deliberately fails final validation: raw firmware
cannot honestly claim its silicon stepping, exact ELF commit/map placement, or
external current readings. After recording those facts for the same flashed
image, rerun the capture with all of them; the tool binds them to the preserved
UART result before invoking the validator:

```powershell
powershell -ExecutionPolicy Bypass -File tools/capture_alif_e3_openref_benchmark.ps1 `
  -SerialPort COM15 `
  -SiliconRevision 'AE302F80F55D5XX, stepping <observed>' `
  -FirmwareCommit '<exact OpenRef commit used to build the ELF>' `
  -MemoryPlacement '<map-file evidence for code, state, and hot buffers>' `
  -ClockConfiguration '<measured/SDK clock configuration>' `
  -CurrentMeasurement '<instrument, supply, rate, and radio state>' `
  -IdleCurrentMa <measured> -OneTalkerCurrentMa <measured> -SixTalkerCurrentMa <measured>
```

The capture has a 35-minute default timeout, enough for the required 1,000
warmup and 180,000 paced 10 ms blocks. Its non-zero exit is meaningful: either
the board did not emit a result, required physical evidence is absent, or the
result failed the production acceptance gate. Save the matching ELF, map,
SDK/toolkit revisions, and current traces in the same run directory before
making a candidate-selection decision.

## Required target implementation and benchmark

Create the actual board target only against a pinned Alif SDK release and keep
its generated files, SDK checkout, toolchain, and build output under
`artifacts/local/`.  The target must retain the portable sources unchanged and
provide these thin boundaries:

1. A real LC3 encoder plus five independent decoder states.  The codec must
   support the codec's actual PLC path; a stub cannot qualify the part.
2. PDM/I2S DMA for the 16 kHz microphone and headphone paths, and a DMA-backed
   SPI endpoint for the 98-byte radio processor-link frame.
3. A free-running timer used as the monotonic microsecond clock, distinct from
   the 10 ms pacing timer/RTOS event.
4. Explicit linker placement for the codec's hot code, state, and buffers in
   M55-HP TCM, recorded in the final map file.
5. UART output of the repository's `openref-audio-benchmark-v1` JSON result.

Run the unmodified `openref_audio_benchmark_step()` once per paced 10 ms tick
for 1,000 warmup plus 180,000 measured blocks.  Preserve raw UART, ELF, map,
SDK/toolchain versions, board configuration, and current captures together,
then validate the extracted JSON with:

```powershell
python tools/validate_audio_benchmark_result.py result.json
```

Promotion requires all 180,000 measured blocks, exactly 927 PLC calls, no
pacing overruns or failures, a maximum total processing time of at most 8,000
us, measured stack high-water, and measured idle/one-talker/six-talker current.
The BF706 permanent slow input,
`firmware/audio_processor/benchmark/vectors/bf706-worstcase-21605.json`, must
also be included in the board-port regression run if the selected LC3 library
can expose that vector path.

## Decision boundary

At present E3 is viable enough to spend one DevKit bring-up cycle on, but is
not viable enough to put into the wearable schematic or to replace BF706 in a
production build.  Lock the final purchasable E3 part number, package,
temperature grade, supply-chain status, audio codec/front-end, and power data
only after a passing paced benchmark and physical audio/SPI tests.
