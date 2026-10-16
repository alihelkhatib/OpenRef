# STM32H563 + FG23 request-driven production feasibility result

Date: 2026-09-14

## Outcome

PASS. The unchanged canonical workload ran continuously for 1,809.993 seconds
with SAI input/output DMA and request-driven 8 MHz SPI DMA to the physical
BRD2600A. All 90,500 requested 98-byte application-protocol transfers completed
and the FG23 accepted all 90,500 H563 LC3 packets.

The first reset-pin allocation, FG23 PB3/pad 15, held H563 NRST low because PB3
is shared with the BRD2600A LC-sensor circuit. Moving AUDIO_RESETn to FG23
PA5/pad 7 and retaining open-drain drive resolved the conflict. The final wiring
used H563 PG14 to FG23 PB2 for AUDIO_REQn and FG23 PA5 to H563 NRST for
AUDIO_RESETn.

## Measured result

- Maximum total codec processing: 3,011 us (8,000 us deadline)
- Average total codec processing: 2,812 us
- Maximum timing jitter: 205 us
- Deadline misses: 0
- Audio RX overruns / TX underruns / DMA errors: 0 / 0 / 0
- SPI errors / queue overflows / shortfall: 0 / 0 / 0
- Corrupted / stale buffers: 0 / 0
- Encode / decode / processing failures: 0 / 0 / 0
- Blocks: 180,000 measured; 181,000 including warmup
- SPI transfers: 90,500 expected and completed
- SPI timeouts / recoveries: 0 / 0
- Stack high-water usage: 5,664 bytes; no overflow
- FG23 malformed frames / sequence gaps / DMA overruns: 0 / 0 / 0
- FG23 start failures / transfer failures / timeouts: 0 / 0 / 0

The H563 link reports 131,972 bytes of Flash and 26,064 bytes of ordinary
data/BSS RAM. The linker map separately places 2,816 bytes of PCM/SPI/SAI DMA
buffers in `.openref_dma` at `0x20000340`. Major default-SRAM objects are the
SPI transport (1,036 bytes at `0x200014c4`), benchmark state (3,488 bytes at
`0x200018d0`), five decoder states (15,720 bytes at `0x20002688`), and encoder
state (2,600 bytes at `0x200063f0`). The DMA section contains 98-byte SPI RX/TX
buffers at `0x20000340`/`0x200003c0` and 1,280-byte SAI TX/RX buffers at
`0x20000440`/`0x20000940`; its remaining bytes are alignment padding. Code and
constants remain in internal Flash; total statically placed SRAM including
`.openref_dma` is 28,880 bytes.

The machine-readable result is in
`20260914-stm32-h563-fg23-request-result.json.txt`. Raw serial evidence is in
`tmp/h563-fg23-request-final-full/` in the test workspace.

## Recovery qualification

Reduced-duration physical-board tests also passed the following deliberate
faults without changing the LC3 workload:

| Test | Required observation | Result |
|---|---|---|
| Controller stall | one H563 SPI timeout and one recovery | PASS; 1 / 1, worst block 2,982 us |
| CRC and stale sequence | one corrupt and one stale buffer | PASS; 1 / 1, worst block 2,984 us |
| FG23 DMA failure | peer reset and clean session restart | PASS; one failure, two resets, final 800/800 transfers |
| Reset cycling | ten FG23-driven H563 resets | PASS; 10 H563 boots and 10 FG23 boots, clean final run |
| Queue pressure | three bounded drops and one marked gap | PASS; 797/797 transfers, 3 drops, 1 discontinuity |

The request protocol deasserts AUDIO_REQn for at least 500 us between queued
transactions so the cooperative FG23 loop reliably observes release before a
new assertion. The controller services at most one transaction per observed
assertion, bounding a stuck-low request line. Portable fault-path coverage is
also included in the 73-test native suite.

## Build, flash, and capture

```powershell
cd H:\Documents\GitHub\openref\firmware\audio_processor\targets\stm32_nucleo
python -m platformio run -e h563zi-production-fg23-request

H:\Documents\GitHub\openref\tools\install_openref_fg23_overlay.ps1 `
  -ProjectRoot C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest `
  -InstallAppShim -EnableAudioProtocolRequestTest `
  -AudioProtocolTestTransfers 90500
cd C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest\cmake_gcc
cmake --workflow --preset project

commander flash build\base\rail_soc_railtest.s37 --serialno 440320878
cd H:\Documents\GitHub\openref
python -m pyocd load --pack tmp\Keil.STM32H5xx_DFP.2.3.1.pack `
  -t stm32h563zitx -u 004800253235510F37333439 `
  firmware\audio_processor\targets\stm32_nucleo\.pio\build\h563zi-production-fg23-request\firmware.elf

tools/run_h563_fg23_production_test.ps1 -TimeoutSeconds 1900 `
  -OutputDirectory tmp\h563-fg23-request-final-full
python firmware/audio_processor/targets/stm32_nucleo/validate_h563_production_result.py `
  tmp\h563-fg23-request-final-full\h563-result.json
```

## Remaining hardware limitations

- SAI RX is synchronous synthetic/undefined input; a production microphone is
  not connected and does not replace the deterministic benchmark samples.
- SAI TX DMA is active, but no production codec/amplifier validates analog audio.
- The FG23 uses the application framing/controller transport fixture, not the
  final radio scheduling and backpressure path.
- EMC, temperature, supply-margin, cable-length, and long-duration soak testing
  remain outside this bench result.

Before integrating the real FG23 application, retain PA5 as the open-drain reset
output (or isolate any replacement pin from board circuitry), integrate the
validated transport state machine with the radio scheduler, and preserve the
bounded queue/discontinuity contract under real radio backpressure. Deliberate
reset, queue saturation, SPI timeout, CRC/sequence, and DMA-failure recovery are
now bench-qualified with the synthetic FG23 endpoint.
