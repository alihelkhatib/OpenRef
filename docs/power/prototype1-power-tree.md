# Prototype 1 Power Tree

**Document ID:** OR-PWR-003  
**Revision:** 0.3
**Status:** Rev-A buildable evaluation architecture; physical measurements pending

## Source

Prototype 1 uses a removable, protected, single-cell rechargeable lithium-ion
pack. The initial capacity envelope is 1,500 mAh nominal. Normal charging occurs
in a separate multi-bay charger, preserving the sealed wearable boundary and
allowing immediate pack replacement.

The pack interface provides positive, negative, temperature sense, and an
optional identification contact. Pack protection covers overcharge,
overdischarge, overcurrent, and short circuit. Reverse insertion is prevented
mechanically and electrically.

## Domains

```text
protected 1S pack
  -> DMP2035U-7 reverse-polarity MOSFET -> V_PACK_POLARIZED
  -> TPS22919 pack-side ship switch -> V_SHIP_ON
  -> TPS259470 input fault/inrush protection -> VSYS_BLOCKED
     +-> always-on monitor -> MAX17262, TPS3840, latch/wake and hardware mute
     +-> TPS22919 system load switch -> VSYS_SWITCHED
          +-> TPS63900 -> V_RADIO -> FG23 and RF matching
          +-> TPS63070 -> V_AUDIO -> STM32H563 core and I/O
          +-> TPS63900 -> V_CODEC -> TAC5111, microphone bias and earpiece
          +-> haptic switch -> V_HAPTIC
```

Radio and audio domains are independently measurable and resettable. The
always-on domain owns hard undervoltage shutdown and does not depend on either
application processor behaving correctly.

The runtime always-on branch is upstream of the system switch it controls. A
separate `LTC2955ITS8-1#TRMPBF`, powered from `V_PACK_POLARIZED`, controls the
pack-side ship switch before the approximately 426 uA active-IQ TPS259470.
Only the ship controller, disabled TPS22919 leakage, and reverse-MOSF leakage
remain connected in ship mode. A `V_SHIP_ON` hardware hold satisfies KILL after
startup; downstream safety logic can pull KILL low, and the LTC2955 forced
long-press path turns the unit off without application firmware.

## Required Schematic Features

- reverse-current blocking with voltage drop included in the budget;
- input transient suppression appropriate to exposed battery contacts;
- regulator enable and power-good signals routed to test pads;
- removable zero-ohm links or shunts for each domain's current measurement;
- audio filtering that prevents TDMA current bursts entering the headset;
- independent processor reset and watchdog paths;
- battery voltage and temperature measurement valid during TX bursts;
- a true hardware ship state with `V_SHIP_ON`, `SHIP_ENABLE`, `SHIP_KILL_N`,
  and `POWER_BUTTON_N` test access and <=25 uA measured pack-terminal current;
- conservative brownout thresholds that mute audio before corrupt operation.

## Fault Behavior

| Fault | Required response |
|---|---|
| Pack removed | Safe shutdown; crew identity retained in nonvolatile memory |
| Pack inserted | Controlled startup without contact damage |
| Radio rail fault | Audio muted and fault indicated |
| Audio rail fault | Radio remains able to report the fault |
| Low battery | At least 45 minutes representative operation remaining |
| Critical battery | At least 10 minutes warning, then deterministic mute and shutdown |
| Processor hang | Reset the failed peer first; power-cycle only after bounded retries |
| Overtemperature | Reduce load or shut down before cell or enclosure limits are exceeded |

The bounded processor recovery sequence is implemented by `OR-ARC-013`; target
adapters provide the physical reset, power-domain, mute, and heartbeat signals.

## Sizing Gate

No regulator, cell, protection IC, connector rating, or copper width is final
until these waveforms are captured:

1. FG23 RX baseline and scheduled +14 dBm TX burst;
2. audio processor encode/decode/mix workload;
3. approved headset at minimum impedance and maximum allowed output;
4. startup, coordinator transition, update, and fault recovery;
5. low-temperature and aged-cell voltage sag.

The executable allocation is `prototype1-assumed-budget.json`; it includes
idle listener, typical member, coordinator, dominant talker, six-talker,
poor-link, and ship cases. The worst active result is provisionally 271.441 mW
and 14.077 h on the 1500 mAh model. The ship architecture has arithmetic margin
using an 18.5 uW/5 uA electronics allocation, but remains unqualified until its
24-hour pack-terminal current is measured. The model remains non-release-ready because
capacity is datasheet evidence and the reserve factors, loads, efficiencies,
and ship leakage are not measured. `prototype1-reva-budget-result.json.txt`
records the generated result.

The hardware-independent warning and shutdown behavior is implemented in
`firmware/system/common/openref_power_supervisor.h/.c` and specified by
`OR-PWR-004`. Its voltage and temperature thresholds remain calibration inputs,
not component-selection evidence.

Exact candidates and validation gates are OR-HW-014 and OR-HW-018. All open
assumptions, including ship leakage verification, are controlled by OR-HW-016.
