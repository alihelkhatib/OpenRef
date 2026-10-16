# STM32H563 + FG23 production-feasibility result

Date: 2026-09-13  
Boards: NUCLEO-H563ZI and EFR32FG23 BRD2600A  
Codec: Google liblc3 v1.1.3, commit `96a3af0beb5487aca3b98a4b992a539a1f6d80d1`

## Result

The two-board harness passes the canonical OpenRef workload while real DMA and
interrupt activity runs continuously on both processors. The workload remains
one LC3 encoder, five LC3 decoders, five-source mixing, periodic PLC, and 10 ms
blocks. The codec inputs and processing schedule were not optimized or changed
for this test.

The measured run completed 180,000 blocks after 1,000 warmup blocks in
1,809.993121 seconds (30 minutes, 9.993121 seconds). Its machine-readable result
is `20260913-stm32-h563-fg23-production-feasibility-result.json.txt`.

| Measurement | Result |
|---|---:|
| Measured / total blocks | 180,000 / 181,000 |
| PLC calls | 927 |
| Last / average / worst processing | 2,785 / 2,815 / 3,013 us |
| Worst encode / render | 844 / 2,181 us |
| Worst / average pacing jitter | 193 / 0 us |
| Deadline misses | 0 |
| RX overruns / TX underruns / audio DMA errors | 0 / 0 / 0 |
| FG23 SPI transfers | 180,000 of 180,000 expected |
| SPI errors / queue overflows / shortfall | 0 / 0 / 0 |
| Corrupted / stale buffers | 0 / 0 |
| Audio RX / TX DMA events | 181,000 / 181,000 |
| Stack high-water | 5,680 bytes of a 32 KiB probe |

The 3.013 ms measured worst case is below the 8 ms deadline by 4.987 ms. The
FG23 independently reported `Status:PASS`, 180,000 completed transfers, and
zero corruption, DMA errors, or start errors.

## Concurrent fixture and wiring

- SAI1 block A continuously transmits mixed PCM as 16-bit stereo I2S at 16 kHz
  using circular GPDMA with 10 ms ping-pong halves.
- SAI1 block B continuously receives synthetic samples on its synchronous I2S
  path. Its DMA half/full callbacks pace the benchmark without replacing the
  canonical deterministic LC3 input.
- The FG23 is SPI controller and the H563 is SPI1 peripheral. Both use DMA for
  exact 98-byte, full-duplex transactions at 8 MHz and explicit MSB-first order.
- Audio and SPI DMA interrupts remain enabled during LC3 encode, five decodes,
  mixing, deadline/jitter measurement, and stack probing.

Core wiring used:

| FG23 BRD2600A breakout | H563 Nucleo | Signal |
|---|---|---|
| PB0, pad 14 | CN7 pin 10, D13/PA5 | SCLK |
| PA7, pad 12 | CN7 pin 14, D11/PB5 | controller-out/peripheral-in |
| PA8, pad 13 | CN7 pin 12, D12/PG9 | controller-in/peripheral-out |
| PB1, pad 10 | CN7 pin 17, D24/PG10 | active-low chip select |
| GND, pad 2 or 17 | CN7 pin 8, GND | common ground |

Both boards remained powered through their own USB connections; their power
rails were not tied together.

## Build, flash, and run

Build the H563 image from
`firmware/audio_processor/targets/stm32_nucleo`:

```powershell
platformio run -e h563zi-production-fg23
```

Install and build the FG23 overlay from the repository root:

```powershell
.\tools\install_openref_fg23_overlay.ps1 `
  -ProjectRoot 'C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest' `
  -InstallAppShim -EnableSpiWireTest `
  -SpiWireTestBitRate 8000000 -SpiWireTestTransfers 180000
Set-Location 'C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest\cmake_gcc'
cmake --workflow --preset project
```

Flash the two images:

```powershell
# From firmware/audio_processor/targets/stm32_nucleo
..\..\..\..\.venv\Scripts\python.exe -m pyocd load `
  --pack ..\..\..\..\tmp\Keil.STM32H5xx_DFP.2.3.1.pack `
  -t stm32h563zitx -u 004800253235510F37333439 `
  .pio\build\h563zi-production-fg23\firmware.elf

& 'C:\Users\aliel\.silabs\slt\installs\archive\Simplicity Commander\commander.exe' `
  flash 'C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest\cmake_gcc\build\base\rail_soc_railtest.hex' `
  --serialno 440320878
```

With COM10 assigned to the FG23 and COM17 assigned to the H563, run from the
repository root:

```powershell
.\tools\run_h563_fg23_production_test.ps1 `
  -TimeoutSeconds 1900 `
  -OutputDirectory '.\tmp\h563-fg23-production-run'
.\.venv\Scripts\python.exe `
  .\firmware\audio_processor\targets\stm32_nucleo\validate_h563_production_result.py `
  .\tmp\h563-fg23-production-run\h563-result.json
```

Probe UIDs, serial ports, the Simplicity Studio project path, and Commander
installation path are host-specific. The runner resets both boards, captures
both UARTs, saves the raw logs and H563 JSON, and requires terminal pass output
from both boards.

## Build and memory placement

GNU Arm Embedded 12.3.1 and
`.pio/build/h563zi-production-fg23/firmware.map` report:

| Item | Address / section | Size |
|---|---:|---:|
| `.isr_vector` | flash `0x08000000` | 588 bytes |
| `.text` | flash `0x08000250` | 70,576 bytes |
| `.rodata` | flash `0x08011600` | 58,852 bytes |
| initialized `.data` | SRAM `0x20000000` | 808 bytes |
| dedicated `.openref_dma` | SRAM `0x20000340` | 2,816 bytes |
| zero-initialized `.bss` | SRAM `0x20000e40` | 24,192 bytes |
| reserved heap/stack linker section | SRAM `0x20006cc0` | 1,536 bytes |
| canonical benchmark/runtime state | SRAM `0x200014a8` | 3,488 bytes |
| LC3 encoder state | SRAM `0x20005fc8` | 2,600 bytes |
| five LC3 decoder states | SRAM `0x20002260` | 15,720 bytes |
| SPI RX / TX DMA | SRAM `0x20000340` / `0x200003c0` | 98 / 98 bytes |
| SAI TX / RX ping-pong PCM DMA | SRAM `0x20000440` / `0x20000940` | 1,280 / 1,280 bytes |

PlatformIO reports 130,236 bytes of flash (6.2% of 2 MiB) and 25,000 bytes of
standard RAM sections (3.8% of 640 KiB). The custom DMA section adds 2,816
bytes of statically allocated SRAM outside PlatformIO's standard RAM summary.
Code, constants, and initialized-data load images reside in internal flash;
codec state, benchmark PCM/state, and DMA buffers reside in internal SRAM.

## Remaining hardware limitations and FG23 integration work

There is no remaining blocker in the core four-wire SPI electrical path: all
180,000 physical transactions passed at 8 MHz. This milestone still uses a
deterministic synthetic 98-byte payload rather than the application transport.
Before treating the FG23 link as product-complete:

- connect and validate the planned FG23 PB2 audio-request signal and PB3 reset
  control, including boot and recovery timing;
- connect the existing FG23 audio-link framing/queue implementation to the H563
  production-side protocol handler and test real sequence/CRC/backpressure and
  malformed, delayed, missing, and burst traffic;
- account for BRD2600A development-board peripherals sharing PA7, PA8, PB0, and
  PB1, or disable those peripherals; the production PCB must avoid conflicts;
- connect the intended microphone and audio codec. The SAI clocks/data and DMA
  are real, but RX samples and the unobserved TX sink are synthetic here;
- qualify signal integrity, voltage margins, power sequencing, watchdog/recovery,
  and current consumption on representative production hardware.
