# Next Engineering Gates

**Document ID:** OR-PGM-003  
**Revision:** 0.2

## Current Gate — Prototype 1 Rev A EVT

The earlier architecture gates below remain useful evidence categories. The
active gate is now release, bring-up, and integrated verification of the first
production-intent wearable described in the
[Prototype 1 EVT Plan](../testing/prototype1-evt-plan.md).

Entry requires a reviewed PCB/assembly package, reproducible target firmware,
serialized unit records, current-limited bring-up fixtures, and explicit
disposition of unresolved assumptions. Exit requires stable custom electronics,
real approved-headset audio, measured power/thermal behavior, six-unit secured
operation, safe update/recovery, and representative wearable evidence.

## Gate A — Radio Class Down-selection

Required evidence:

- candidate frequency-band comparison;
- achievable channel capacity;
- latency;
- coexistence;
- antenna feasibility on a body-worn device;
- module and silicon availability;
- U.S. authorization path;
- power estimates.

## Gate B — Audio Architecture Down-selection

Required evidence:

- codec comparison;
- packetization interval;
- microphone front-end options;
- wind-noise approach;
- mixing architecture;
- acoustic output limits;
- processor load.

## Gate C — Power Architecture

Required evidence:

- representative load profile;
- cell and pack alternatives;
- replaceable-pack mechanics;
- protection architecture;
- charge logistics for six users;
- thermal analysis.

## Gate D — Proof-of-Concept Network

Exit criteria:

- six nodes;
- simultaneous synthetic or live voice streams;
- measured latency;
- coordinator loss and recovery;
- rejoin;
- nearby-crew isolation;
- measured power.

## Gate E — Wearable Engineering Prototype

Exit criteria:

- integrated battery, radio, audio, controls, and enclosure;
- representative headset;
- eight-hour endurance demonstration;
- field-range evidence;
- basic rain, sweat, drop, and running validation.

## Revision History

| Revision | Date | Change |
|---|---|---|
| 0.1 | Initial | Established architecture and prototype gates. |
| 0.2 | 2026-12-19 | Made Rev A EVT the active gate and linked its executable plan. |
