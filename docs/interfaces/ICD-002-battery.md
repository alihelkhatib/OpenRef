# OR-ICD-002: Battery Interface

**Revision:** 0.3
**Status:** Rev-A buildable electrical baseline; physical battery characterization pending

## Required Behaviors

The interface shall:

- permit tool-free battery replacement;
- prevent reverse insertion or reverse electrical connection;
- prevent exposed contacts from creating a credible short-circuit hazard;
- retain the battery during running, impacts, and routine drops;
- support safe insertion and removal while the system is off;
- preserve settings across battery replacement;
- provide enough information for safe charge and discharge control;
- isolate a failed battery from the remainder of the system where practical.

## Rev-A Evaluation Selection

The electrical evaluation candidate is `PCLP923541PCMNTC`, a protected 1S
3.7 V, 1500 mAh wired pouch pack with NTC. `MAX17262REWL+T` is the rev-A gauge
and current/voltage/temperature monitor. Normal charging is external to the
wearable. `KBT-883545PL` is only a potential alternate after a protected
three-wire NTC configuration and cell documentation are reviewed.

The wired pack does not qualify the production removable interface. Pack
placement, sealed latch, polarized contacts, exposed-contact fault safety,
drop retention, purchased-lot NTC curve, capacity, cold/aged behavior,
self-discharge, and protection thresholds remain controlled inputs in
OR-HW-016 and must pass OR-HW-018.

## Hardware Ship Boundary

The wearable battery path is `VBAT_PROTECTED -> DMP2035U-7 ->
V_PACK_POLARIZED -> TPS22919DCKR -> V_SHIP_ON`. The ship switch is controlled
by `LTC2955ITS8-1#TRMPBF` and is ahead of TPS259470 and every normal system
load. `V_SHIP_ON` provides the hardware KILL hold after wake; safety logic may
pull KILL low, and a held power button forces turnoff without application
firmware. Acceptance requires <=25 uA pack-terminal electronics current
immediately after entry and after 24 hours.
