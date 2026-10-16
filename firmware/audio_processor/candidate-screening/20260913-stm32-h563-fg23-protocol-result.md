# STM32H563 + FG23 OpenRef protocol qualification

Date: 2026-09-13  
Boards: NUCLEO-H563ZI and EFR32FG23 BRD2600A  
Physical link: SPI mode 0, MSB first, 8 MHz, 98-byte full-duplex DMA

## Result

The existing four-wire SPI connection passes the real OpenRef internal-link
frame format and transport queues under the unchanged canonical LC3 workload.
Every transfer carries the 16-byte header, 80-byte payload, and CRC-16 defined
by `openref_audio_link`. The H563 sends actual codec frames produced by the
canonical benchmark; the FG23 sends valid sequenced remote-audio frames.

The final run lasted 1,809.993059 seconds and passed on both boards.

| Measurement | Result |
|---|---:|
| H563 measured / total blocks | 180,000 / 181,000 |
| FG23 queued / completed protocol transfers | 180,000 / 180,000 |
| Canonical LC3 packets received and frame-decoded by FG23 transport | 90,254 |
| FG23 malformed frames / sequence gaps | 0 / 0 |
| FG23 semantic errors / TX overruns / RX overruns | 0 / 0 / 0 |
| FG23 start failures / transfer failures / timeouts | 0 / 0 / 0 |
| H563 corrupted / stale frames | 0 / 0 |
| H563 SPI errors / queue overflows / transfer shortfall | 0 / 0 / 0 |
| H563 audio RX overruns / TX underruns / DMA errors | 0 / 0 / 0 |
| H563 deadline misses | 0 |
| H563 average / worst processing time | 2.808 / 3.009 ms |
| Margin from worst case to 8 ms deadline | 4.991 ms |
| Worst pacing jitter | 252 us |
| Stack high-water | 5,688 bytes |

The test crosses multiple 16-bit frame-sequence wrap points without a sequence
gap. The H563 result validator passes the captured JSON.

## Reproduction

Build the H563 protocol environment:

```powershell
cd firmware\audio_processor\targets\stm32_nucleo
platformio run -e h563zi-production-fg23-protocol
```

Install and build the FG23 protocol overlay:

```powershell
.\tools\install_openref_fg23_overlay.ps1 `
  -ProjectRoot 'C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest' `
  -InstallAppShim -EnableAudioProtocolTest `
  -AudioProtocolTestTransfers 180000
cd C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest\cmake_gcc
cmake --workflow --preset project
```

Flash using the same pyOCD and Simplicity Commander commands recorded in the
preceding production-feasibility report, selecting the
`h563zi-production-fg23-protocol` ELF. Run from the repository root:

```powershell
.\tools\run_h563_fg23_production_test.ps1 `
  -TimeoutSeconds 1900 `
  -OutputDirectory '.\tmp\h563-fg23-protocol-full' `
  -Fg23PassToken '{(openrefAudioProtocolTest)}{Status:PASS}'
```

## Memory placement

The protocol build uses 131,172 bytes of flash and 26,040 bytes of standard
SRAM sections. The dedicated `.openref_dma` section remains 2,816 bytes.

| Major object | Address | Size |
|---|---:|---:|
| SPI transport and bounded queues | `0x200014a8` | 1,036 bytes |
| Canonical benchmark/runtime | `0x200018b8` | 3,488 bytes |
| Five LC3 decoder states | `0x20002670` | 15,720 bytes |
| LC3 encoder state | `0x200063d8` | 2,600 bytes |
| SPI RX / TX DMA | `0x20000340` / `0x200003c0` | 98 / 98 bytes |
| SAI TX / RX ping-pong DMA | `0x20000440` / `0x20000940` | 1,280 / 1,280 bytes |

## Remaining boundary

This closes CRC, framing, sequencing, bounded queue, actual LC3 payload, DMA,
and endurance validation over the four core SPI wires. The protocol test is
periodically initiated by the FG23 so the two additional control wires are not
required for this mode. Production request-driven scheduling and peer reset
recovery still require connecting and qualifying AUDIO_REQn and AUDIO_RESETn.
The physical microphone and audio-output endpoints also remain synthetic.
