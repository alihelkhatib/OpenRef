# STM32H563 production-feasibility result

Date: 2026-09-12  
Board: NUCLEO-H563ZI, STM32H563ZIT6U at 250 MHz  
Codec: Google liblc3 v1.1.3, commit `96a3af0beb5487aca3b98a4b992a539a1f6d80d1`

## Result

The production-peripheral harness passes the canonical OpenRef workload on the
H563. It runs the existing one-encoder/five-decoder/five-source-mix workload,
including periodic PLC, without changing the deterministic codec inputs,
packet schedule, 10 ms block size, or 8 ms processing deadline.

The full run completed and passed after 1,809.993156 seconds (30 minutes,
9.993156 seconds). The machine-readable record is in
`20260912-stm32-h563-production-feasibility-result.json.txt` (the `.txt` suffix
keeps the evidence file outside the repository's generated-JSON ignore rule).

| Measurement | Result |
|---|---:|
| Measured / total blocks | 180,000 / 181,000 |
| PLC calls | 927 |
| Last / average / worst processing | 2,776 / 2,802 / 3,002 us |
| Worst encode / render | 833 / 2,177 us |
| Worst / average observed pacing jitter | 153 / 0 us |
| Deadline misses | 0 |
| RX overruns / TX underruns / audio DMA errors | 0 / 0 / 0 |
| SPI transfers / errors / queue overflows | 181,000 / 0 / 0 |
| Corrupted / stale buffers | 0 / 0 |
| Audio RX / TX DMA events | 181,000 / 181,000 |
| Stack high-water | 5,648 bytes of a 32 KiB probe |

The 3.002 ms worst case leaves 4.998 ms of margin to the 8 ms deadline. All
success criteria represented by this synthetic fixture are satisfied.

## Concurrent fixture

- SAI1 block A continuously transmits the mixed PCM as 16-bit stereo I2S at
  16 kHz using circular GPDMA and 10 ms ping-pong halves.
- SAI1 block B continuously receives on a synchronous 16-bit stereo I2S path
  using circular GPDMA. Its half/full callbacks pace processing. PE3 was not
  connected to a microphone for this run, and its samples do not replace the
  canonical deterministic benchmark input.
- SPI1 starts a 98-byte TX GPDMA transaction for every audio block at 12.5 MHz.
  Source patterns and sequence freshness are checked on completion. There was
  no external endpoint in this run.
- Audio and SPI DMA interrupts remain enabled while LC3 encode, five decodes,
  mixing, deadline measurement, jitter measurement, and stack probing run.

## Reproduction

From `firmware/audio_processor/targets/stm32_nucleo`:

```powershell
python -m platformio run -e h563zi-production-smoke
python -m platformio run -e h563zi-production
..\..\..\..\.venv\Scripts\python.exe -m pyocd load `
  --pack ..\..\..\..\tmp\Keil.STM32H5xx_DFP.2.3.1.pack `
  -t stm32h563zitx -u 004800253235510F37333439 `
  .pio\build\h563zi-production\firmware.elf
python -m platformio device monitor -p COM17 -b 115200
python validate_h563_production_result.py `
  ..\..\candidate-screening\20260912-stm32-h563-production-feasibility-result.json.txt
```

The probe UID and COM port are host-specific. The full environment runs 1,000
warmup and 180,000 measured blocks. The smoke environment runs 100 and 1,000.

## Build and memory placement

GNU Arm Embedded 12.3.1 and the generated linker map report:

| Item | Address / section | Size |
|---|---:|---:|
| Flash binary | internal flash from `0x08000000` | 132,744 bytes |
| `.text` | `0x08000250` | 69,908 bytes |
| `.rodata` | `0x08011364` | 58,716 bytes |
| initialized `.data` | `0x20000000` | 808 bytes |
| dedicated `.openref_dma` | `0x20000340` | 2,688 bytes |
| zero-initialized `.bss` | `0x20000dc0` | 24,192 bytes |
| reserved heap/stack linker section | SRAM | 1,536 bytes |
| all statically reserved SRAM above | SRAM | 29,224 bytes |
| canonical benchmark/runtime state | `0x20001428` | 3,488 bytes |
| LC3 encoder state | `0x20005f48` | 2,600 bytes |
| five LC3 decoder states | `0x200021e0` | 15,720 bytes |
| SAI TX ping-pong PCM DMA | `0x200003c0` | 1,280 bytes |
| SAI RX ping-pong PCM DMA | `0x200008c0` | 1,280 bytes |
| SPI TX DMA | `0x20000340` | 98 bytes |

The `.text`, `.rodata`, initialized `.data`, and `.openref_dma` load image are
in internal flash. Runtime `.data`, codec state, canonical PCM/runtime buffers,
DMA control state, and DMA payload buffers are in SRAM. PlatformIO's standard
summary reports 129,432 bytes of flash and 25,000 bytes of RAM because its size
accounting omits the custom DMA section; the binary and section totals above
come directly from `firmware.elf` and `firmware.map`.

## Hardware limitations and FG23 blockers

This is a production-load feasibility result, not an end-to-end audio or FG23
interface qualification. Before connecting the real FG23:

- assign and verify chip-select, ready/interrupt, reset, and power sequencing;
- define transaction ownership, framing, sequence/CRC behavior, retry policy,
  and backpressure for the 98-byte link;
- confirm SPI mode, voltage, timing margin, DMA cache/coherency assumptions, and
  signal integrity on representative wiring or the intended PCB;
- change the synthetic sink to full-duplex RX validation and exercise malformed,
  delayed, missing, and burst traffic from an actual FG23;
- connect the intended microphone/audio codec, verify I2S/PDM format and clock
  polarity, and measure end-to-end audio integrity;
- add system watchdog/recovery and power/current qualification if this harness
  is promoted beyond processor feasibility.
