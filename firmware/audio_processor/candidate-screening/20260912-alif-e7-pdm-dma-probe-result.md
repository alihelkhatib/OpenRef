# Alif E7 AppKit PDM DMA hardware result

Date: 2026-09-12  
Target: Alif Ensemble E7 AppKit, `AE722F80F55D5LS` revision B4, RTSS-HP M55  
Result: **pass -- PDM microphone capture reaches PCM memory through DMA**

## Configuration

The probe at
`firmware/audio_processor/targets/alif_ensemble_e3/pdm_dma_probe` was built
against Alif Zephyr commit `b728a3274037e790562fcd564f717edba7facd65` for
`alif_e7_ak/ae722f80f55d5xx/rtss_hp` and flashed with the Alif security tools.

The AppKit schematic and Alif bare-metal PDM demo identify the two on-board
microphones as PDM_C2/PDM_D2, P6_7/P5_4, physical channels 4 and 5.  The E7
CMSIS DMA map identifies PDM as DMA0 request 31 in event-router group 2.  The
probe enables both channels, applies the documented per-channel DSP settings,
and uses a PL330 DMA buffer through `evtrtr0`.

The initially attempted generic Zephyr binding example (request 19, group 0)
failed: PDM FIFO filled but DMA did not complete.  That configuration is not
valid evidence for this target and is not retained in the probe.

## Hardware evidence

Raw RTT capture:
`artifacts/local/alif-e7-pdm-dma-probe-run/alif-e7-pdm-dma-rtt-run8.log`

```
PDM_DMA_DIAG config=0x00010030 fifo=0x00000000 warn=0x00000000 irq_en=0x00000002
PDM_DMA_RESULT complete=True passed=True blocks=32 samples=51200 min=-2475 max=1679 mean_abs=8 stop_rc=0
```

The nonzero minimum, maximum, and mean absolute PCM values establish that this
is microphone signal rather than a DMA-only zero fill.  The capture completes
32 blocks with a clean stop result.

## Scope

This passes the PDM input/DMA bring-up gate only.  It does not demonstrate I2S
codec output, LC3 audio processing on captured samples, FG23 SPI-DMA traffic,
power in any workload state, or one-hour fault-injected endurance.  The E7
production-replacement decision therefore remains **defer**.
