# Alif E7 AppKit I2S DMA hardware result

Date: 2026-09-12  
Target: Alif Ensemble E7 AppKit, `AE722F80F55D5LS` revision B4, RTSS-HP M55  
Result: **pass -- I2S2 TX transfers PCM blocks through DMA**

## Configuration

The probe at
`firmware/audio_processor/targets/alif_ensemble_e3/i2s_dma_probe` was built
against Alif Zephyr commit `b728a3274037e790562fcd564f717edba7facd65` for
`alif_e7_ak/ae722f80f55d5xx/rtss_hp`.

It enables `CONFIG_I2S_DW_USE_DMA=y`, I2S2 in master I2S mode at 16 kHz,
16-bit stereo, and the E7-specific CMSIS DMA route: DMA0 request 30,
event-router group 1, physical DMA channel 1.  The board I2S2 pinctrl selects
P8_2 SDO, P8_3 SCLK, and P8_4 WS.

## Hardware evidence

Raw RTT capture:
`artifacts/local/alif-e7-i2s-dma-probe-run/alif-e7-i2s-dma-rtt-run1.log`

```
I2S_DMA_PROBE target=Alif-Ensemble-E7-AE722F80F55D5LS-AppKit blocks=4
I2S_DMA_RESULT complete=True passed=True blocks=4 reclaimed=4
```

Each block is 160 frames of non-silent 16-bit stereo PCM (10 ms).  The probe
passes only when all four application slab blocks are returned by the I2S-DMA
completion callbacks after drain, which demonstrates that the DMA transfer did
complete rather than merely enter the I2S queue.

## Scope

This passes the I2S2 TX/DMA digital transfer gate.  It does not establish that
the observed pins feed a configured AppKit audio codec or that analog sound was
produced.  It also does not demonstrate simultaneous PDM/I2S, LC3 processing,
FG23 SPI-DMA traffic, power, or the required one-hour workload.  The production
replacement decision remains **defer**.
