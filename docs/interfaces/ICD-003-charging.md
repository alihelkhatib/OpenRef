# OR-ICD-003: Charging Interface

**Revision:** 0.3
**Status:** Rev-A external-charger evaluation baseline; qualification pending

## Required Behaviors

Charging shall:

- operate from a commonly available U.S. low-voltage power source;
- prevent unsafe charging under temperature, voltage, or battery-fault conditions;
- clearly indicate charging, complete, and fault states;
- avoid dependence on internet services or accounts;
- support charging logistics for a six-person crew;
- prevent a single failed charging position from disabling all other positions where practical.

Charging during active match communication is not assumed and requires a later explicit decision.

## Rev-A Electrical Selection

Use one `BQ25185DLHR` per independent bay, initially programmed for 500 mA and
the purchased pack's approved charge voltage. Each bay has its own CE/status,
NTC network, current-measurement link, thermal path, fault latch, and indicator.
No shared control may turn on a bay whose local supervisor has inhibited it.
The six-bay source is provisionally 5 V/3 A-class plus documented margin.

The charger part is active and rated for a 1-cell pack and up to 1 A, but that
does not qualify the pack network or enclosure. Purchased-pack NTC data,
six-bay thermal performance, USB-C source/cable behavior, voltage/current
accuracy, timeout, and injected single-bay faults must pass OR-HW-018.

## Independent Bay Safety Policy

Each physical bay owns an independent `openref_charge_supervisor` instance.
Pack insertion enters precheck with charging disabled. Charging is enabled only
after pack identity, sensor validity, temperature, pack voltage, and charger IC
status are valid. Charge completion disables charging and records a completed
cycle. A configurable maximum active-charge interval prevents indefinite
charging if completion is never observed.

Invalid identity, failed sensing, out-of-range temperature or voltage, charger
fault, timeout, or monotonic-clock rollback disables the bay and latches its
fault until pack removal. A healthy bay never depends on another bay's state,
which preserves charging capacity after a single-position failure. State and
fault-mask transitions are available for `OPENREF_EVENT_CHARGE_STATE` logging
and per-bay indicators.

`firmware/system/common/openref_charge_supervisor.h/.c` implements this policy.
Temperature/voltage/time limits in unit tests are illustrative only. Production
values require the selected cell/pack datasheet, protection design, charger IC,
thermistor tolerance, ADC error, aging limits, and abnormal-operation tests.
