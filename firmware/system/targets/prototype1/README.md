# Prototype 1 System Target

This directory is the integration boundary for the custom wearable system
controller. It deliberately contains no vendor startup project until the final
radio package/module and board support package are selected.

`openref_prototype1_target` is the vendor-independent integration shell for
that first target. It binds the portable startup/safety runtime and watchdog
driver to a board HAL while keeping STM32Cube and Gecko SDK types outside the
portable layer. The platform startup code must provide synchronous gate,
input-sampling, and independent-watchdog callbacks.

The target implementation:

1. initialize all physical voice, playback, and radio gates disabled;
2. initialize the persistent settings runtime and report configuration validity;
3. sample power, accessory, peer, watchdog, update, service, and user state;
4. call `openref_system_runtime_tick()` from a monotonic control task;
5. implement gate callbacks that synchronously confirm the requested state;
6. keep the hardware watchdog unfed after a latched actuation failure;
7. record the failure and require a controlled reset to clear it.

The watchdog gate requires fresh progress from the control, audio, and radio
tasks. The target reports control progress only after a complete input sample
and successful safety-runtime cycle. Audio and radio tasks call
`openref_prototype1_target_report_progress()` only after real forward work.
An input-sampling failure, gate-actuation failure, stale required task, clock
rollback, or watchdog backend failure inhibits all later feeds until reset.

The HAL gate callbacks are logical safety boundaries, not direct assumptions
about a single GPIO:

- playback owns the `CODEC_MUTE_N` / `CODEC_MUTE_REQUEST_N` chain;
- voice uplink owns capture admission before frames enter the radio path;
- network control transmit owns the FGM230/FG23 transmit permit.

Board code must drive the electrical safe states before clocks, DMA, or RTOS
tasks start and must return success only after the requested state is read back
or otherwise synchronously confirmed.

## Rev-A Board Boundary

`openref_prototype1_reva_board` binds that HAL to the OR-HW-015 Rev-A pin and
DMA allocation without importing STM32Cube types into portable code. Platform
startup must provide atomic GPIO configuration with an initial level, GPIO
write/readback, input sampling, logical voice admission and radio-transmit
permit, and independent-watchdog operations. Call
`openref_prototype1_reva_board_init()` before configuring SAI, SPI, DMA, or
starting an RTOS scheduler, then obtain the generic target HAL with
`openref_prototype1_reva_make_hal()`.

Initialization asserts `CODEC_RESET_N` and `CODEC_MUTE_REQUEST_N`, releases
the two active-low processor requests, and drives both audio timing markers
low. Any configuration, write, or readback failure prevents HAL construction
and attempts the safe state again. `tools/validate_prototype1_reva_bsp_contract.py`
keeps the safety GPIO and four fixed GPDMA channel constants synchronized with
OR-HW-015.

Codec startup is an explicit two-stage promotion. The platform releases reset
with `openref_prototype1_reva_codec_set_reset_released()`, programs and verifies
the codec over I2C, then calls
`openref_prototype1_reva_codec_set_configuration_valid()`. Playback cannot be
enabled before both stages pass; reasserting reset or invalidating the
configuration first mutes playback.

The [TAC5111 pin table](https://www.ti.com/lit/ds/symlink/tac5111.pdf)
has no dedicated reset input. The legacy PD0 name `CODEC_RESET_N` denotes a
request to the board power sequencer. Releasing PD0 alone cannot authorize
power. TP290 remains the codec supply enable on the first bench board.
PC1 samples the independent rail-good supervisor after R292. PD1 is
push-pull with an external pull-down, and the hardware gate requires
both valid codec voltage and a high PD1 request. After rail loss restart
sequencing and verify codec registers again before playback.

Use `openref_watchdog_driver` as the only path to the target hardware-watchdog
feed operation. Register every communication-critical task with its portable
gate, report progress only after real forward work, and call the driver tick
from the monotonic control task. The driver configures the hardware watchdog
once, feeds only after all required tasks have made fresh progress, and latches
backend failure so a later callback recovery cannot resume feeding without a
controlled reset. Startup incompleteness, stale tasks, and clock rollback all
leave the hardware watchdog unfed.

Use `openref_update_stager` for radio and audio update writes. Target callbacks
must erase, program, and read the inactive slot; independently authenticate the
finished image; invalidate a rejected candidate; and transactionally persist
boot state. A callback must not alias the confirmed slot, silently skip
readback, or mark a slot pending before the final boot-state commit.

After a trial handoff, use `openref_boot_confirmation` with real clock, storage,
watchdog, critical-peripheral, peer-health, and authenticated-running-image
signals. The backend must transactionally persist the confirmed state; do not
confirm merely because application initialization returned successfully.

Back staging, trial-attempt, and confirmation persistence with
`openref_boot_state_store`. Map its two fixed 80-byte records to independent,
power-loss-safe NVM objects. Production runtime must load a valid record before
saving; the factory-only initializer is not a corruption-recovery shortcut.

The callback mapping must use the signal names and safe states in
`hardware/prototype1-wearable/electrical-interface-contract.json`. A successful
portable test is not evidence that a DMA channel, codec mute pin, or RF send
path stopped within its physical deadline; target promotion still requires
timing-marker capture and injected callback failures on hardware.
