# STM32 Nucleo Arduino-header OpenRef link blocker

Date: 2026-09-14

## Outcome

The stated Node A wiring is not suitable for sustained OpenRef processor-link
qualification without two wiring corrections.

The deterministic four-wire test passed 1,000 of 1,000 full-duplex 98-byte
transactions at 8 MHz, SPI mode 0, MSB first, with zero corruption, DMA errors,
start errors, or controller timeouts. Because NUCLEO-H563ZI D10 is PD14 and has
no SPI1_NSS alternate function, that test ran SPI1 permanently software
selected while the FG23 still toggled physical CSn.

Under the real LC3/SAI request-driven workload, the same software-select path
was not reliable. A diagnostic run with a deliberately relaxed 15 ms response
timeout completed 787 of 800 required transactions. It recorded 23 SPI
timeouts, 23 recoveries, 13 queue overflows/transfer shortfall, 787 stale
status observations after sequence divergence, and two remote sequence
gaps/discontinuities. Successful transactions completed in at most
499 us; the failed transactions never completed before the 15 ms diagnostic
limit. There were no CRC-corrupted buffers, codec failures, audio DMA errors,
or deadline misses. This isolates the failure to transaction delimiting without
hardware NSS rather than transfer bandwidth or payload serialization.

The stated reset wiring is independently blocked. FG23 PB3 to Nucleo D2/PG14
measured `reset_level=0` at boot. PB3 is loaded by the BRD2600A LC-sensor
circuit, and D2 is an ordinary GPIO rather than the STM32 hardware reset input.
Firmware reset handling was intentionally not enabled because it would create
a reset loop.

## Required wiring corrections

- Move FG23 PB1/CSn from Nucleo D10/PD14 to a valid SPI1_NSS pin. The already
  qualified H563 allocation is Nucleo PG10/D24.
- Move `AUDIO_RESETn` from FG23 PB3/Nucleo D2 to FG23 PA5 (open drain) and the
  Nucleo NRST input.
- Keep `AUDIO_REQn` on the currently stated FG23 PB2/Nucleo D3 allocation; the
  diagnostic target supports D3/PE13.
- Keep the boards independently USB powered, join ground, and do not join the
  3.3 V rails.

Per the phased bring-up gate, Node B and RF integration were not promoted after
the sustained Node A protocol test failed.

## Evidence

Raw logs and the extracted JSON are in
`tmp/h563-fg23-header-request-15ms/`. The checked-in machine-readable result is
`20260914-stm32-header-wiring-blocker-result.json.txt`.

## Reproduction

```powershell
cd H:\Documents\GitHub\openref\firmware\audio_processor\targets\stm32_nucleo
python -m platformio run -e h563zi-spi-header-wire-test
python -m platformio run -e h563zi-production-fg23-header-request-smoke

cd H:\Documents\GitHub\openref
.\tools\install_openref_fg23_overlay.ps1 `
  -ProjectRoot C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest `
  -InstallAppShim -EnableAudioProtocolRequestTest `
  -AudioProtocolTestTransfers 800
cd C:\Users\aliel\SimplicityStudio\v6_workspace\rail_soc_railtest\cmake_gcc
cmake --workflow --preset project

commander flash build\base\rail_soc_railtest.s37 --serialno 440320878
cd H:\Documents\GitHub\openref
.\.venv\Scripts\python.exe -m pyocd load `
  --pack tmp\Keil.STM32H5xx_DFP.2.3.1.pack `
  -t stm32h563zitx -u 004800253235510F37333439 `
  firmware\audio_processor\targets\stm32_nucleo\.pio\build\h563zi-production-fg23-header-request-smoke\firmware.elf

.\tools\run_h563_fg23_production_test.ps1 `
  -TimeoutSeconds 35 `
  -OutputDirectory .\tmp\h563-fg23-header-request-reproduction `
  -Fg23PassToken '{(openrefAudioProtocolTest)}{Status:PASS}'
```

The runner is expected to return nonzero while this wiring remains unchanged;
it still saves both serial logs and the H563 JSON result.
