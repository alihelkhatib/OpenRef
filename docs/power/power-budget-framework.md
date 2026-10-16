# Power Budget Framework

**Document ID:** OR-PWR-001  
**Revision:** 0.2
**Status:** Executable rev-A provisional model

## Endurance Requirement

The minimum active communication endurance target is eight hours, with a ten-hour product objective.

## Load Domains

The power model shall separately account for:

- radio transmit;
- radio receive;
- RF synthesizer and timing;
- microphone bias and analog front end;
- ADC and DAC;
- processor;
- memory;
- status indicators;
- battery monitoring;
- regulation losses;
- leakage and shutdown current.

## Operating Cases

At minimum:

1. idle crew, listening only;
2. typical officiating speech;
3. one continuous dominant talker;
4. all six members speaking continuously;
5. poor-link retry condition;
6. coordinator role;
7. non-coordinator role;
8. low-temperature battery;
9. end-of-life battery capacity.

## Budget Method

For each domain:

`Energy = Current × Voltage × Time`

The endurance estimate shall include:

- converter efficiency;
- battery usable-capacity limit;
- aging reserve;
- cold-temperature reserve;
- manufacturing variation;
- warning reserve;
- update and setup energy.

## Initial Reserve Policy

The design shall not claim eight hours using nominal fresh-cell capacity alone.

The modeled release case should retain at least:

- 15% capacity aging reserve;
- 10% environmental and variation reserve;
- 10% low-battery warning and shutdown reserve.

## Required Measurements

Prototype current shall be measured with:

- time resolution sufficient to capture radio bursts;
- separate coordinator and member profiles;
- audio idle and worst-case audio processing;
- representative supply voltage;
- representative antenna match and output power.

## Executable Prototype 1 Budget

`tools/openref_power_budget.py` evaluates the explicit JSON assumptions in
`docs/power/prototype1-assumed-budget.json`. The 1,500 mAh single-cell model
applies the aging, environmental, and warning reserves multiplicatively,
leaving 68.85% usable nominal energy. The current worst active case is six
simultaneous talkers at 271.441 mW and 14.077 h; the 10-hour maximum remains
382.1 mW. Named cases also cover idle, typical member, coordinator, dominant
talker, poor-link retries, and storage/ship electronics.

These are allocation results, not measurements or an endurance claim. The
executable model validates battery factors and loads with an explicit
`assumed`, `datasheet`, or `measured` evidence class. It reports
`release_ready: false` and names every unmeasured input until all release-case
inputs are measured. A positive arithmetic margin cannot close the gate.

The model's useful early conclusion is that the provisional worst-active case
has about 4.077 hours of arithmetic margin. Each assumed domain must be replaced
with current-link captures and evidence metadata before Gate C can close. Ship
mode must be measured at the pack terminal and include cell self-discharge.
The rev-A topology places an ultra-low-leakage switch ahead of the active eFuse;
the arithmetic allocation is 5 uA, while the physical acceptance gate remains
<=25 uA after 24 hours.
