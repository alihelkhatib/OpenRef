# OpenRef Program Status

**Document ID:** OR-PGM-001  
**Revision:** 0.8
**Status:** Active
**Owner:** OpenRef product owner

## Active Execution Baseline

The [Accelerated Production Plan](accelerated-production-plan.md) remains the
schedule and prioritization baseline. The program has entered Prototype 1 Rev A
engineering development: design release, assembly, bring-up, and residual
Prototype 0 evidence closure proceed in parallel. The executable sequence is
the [Prototype 1 EVT Plan](../testing/prototype1-evt-plan.md). The initial
delivery target is ten production-intent wearable units for controlled field
trials; this target does not authorize commercial release or waive evidence.

## Power-Coupon Planning Assumption

At product-owner direction on 2026-12-19, the program shall plan the Rev A
wearable as though the PW-05 ship-path coupon completed every mandatory case
successfully. This removes PW-05 from the planning critical path and authorizes
the coupon topology to be carried into Rev A.

This is an explicit schedule and design assumption, not a bench-result claim.
The repository's blank `PW-05-results.csv` is not altered, no measurements are
invented, and the product release manifest remains blocked until the released
wearable implementation passes integrated ship-current, sequencing, brownout,
reverse-input, and forced-off verification. If actual coupon evidence is later
archived, it supersedes this assumption.

## Product Scope Assumption

Version 1 is intended for sale, distribution, testing, and operation in the United States.

Pennsylvania is the initial development and field-validation environment. The design shall not rely on Pennsylvania-specific radio privileges or venue infrastructure.

## Current Milestones

- Product definition: substantially complete
- Engineering standards: initial draft complete
- Functional architecture: initial draft complete
- Requirements refinement: in progress
- Technology architecture: in progress; FG23 radio plus separate audio processor selected
- Detailed design: in progress for protocol, processor link, audio mixer, and power tree
- Prototype implementation: development-board radio/audio paths are qualified
  for design use; final six-node and body-worn evidence remains open
- Prototype 1 Rev A: production-intent PCB, target firmware, enclosure, fixture,
  assembly, bring-up, and verification work authorized to proceed
- First-version test readiness: ten serialized EVT units planned, with six
  allocated to integrated network testing and four to fault, endurance,
  environmental, and spare/rework coverage

## Current Evidence

- E0-01 toolchain and E0-02 one-hour packet pair passed.
- Three-board scheduled network passes the final 80-byte LC3 payload size with
  zero parse or schedule failures in the latest capture.
- Coordinator reset, replacement, and returning-node rejoin passed.
- LC3 runs on FG23 but misses the six-participant compute deadline; the measured
  result establishes a separate audio processor.
- The fixed FG23/audio-processor link, real-payload packet path, and bounded
  five-source mixer are implemented.
- The provisional STM32H563 audio processor completed a 30-minute physical
  FG23-link workload with 90,500/90,500 request-driven transfers, no deadline
  misses, and passing timeout, corruption, peer-reset, reset-cycle, and queue
  pressure recovery probes. Real analog audio, power, RF-scheduler integration,
  environmental, and final-board qualification remain open.
- A two-node H563/FG23-to-FG23/H723 hardware chain completed a simultaneous
  five-minute bidirectional LC3 workload with 15,000/15,000 packets and 30,000
  decoded frames in each direction, zero loss, corruption, queue overruns,
  deadline misses, SPI errors, and RF errors. This closes the two-node
  development-board RF-scheduler integration gate; six-node, body-worn, analog
  audio, power, environmental, and final-board qualification remain open.
- The full-duplex processor-link transaction policy is implemented with audio
  priority, bounded queues, valid idle transfers, request-line semantics, and
  corruption/sequence-gap diagnostics; the H563 target SPI/DMA adapter is
  bench-qualified and final wearable integration remains pending.
- The target-facing 10 ms audio runtime is implemented with capture-gap,
  codec-failure, and 8 ms deadline diagnostics.
- The 114-byte authenticated wrapper, replay window, verified boot-counter
  contract, and FG23 SE Manager/NVM3 adapters are implemented and compile
  against the installed SDK. Live secured-radio promotion is pending.
- The portable crew-session lifecycle now validates authenticated admission
  results, enforces membership consistency, passes keys through an opaque
  backend, wipes transient key buffers, and fails closed. Device-identity
  pairing and the production secure-key backend remain open.
- The assumed 1,500 mAh power allocation is executable but contains no measured
  load values yet.
- The portable power supervisor implements warning, critical grace, hard-cutoff,
  thermal, sensor-fault, and pack-removal latch behavior; its thresholds await
  pack selection and discharge calibration.
- The portable peer supervisor implements bounded reset retries, one domain
  power-cycle request, stale-audio muting, and persistent failure reporting.
- A bounded 32-record diagnostic ring and explicit 16-byte export format cover
  radio, audio, power, recovery, and assertion events without voice or key data.
- The output-volume policy enforces startup mute, calibrated monotonic steps,
  independent fault mutes, absolute ceilings, and no rebound after derating.
- The portable A/B boot policy enforces authenticated-slot eligibility,
  anti-rollback versions, persisted bounded trials, confirmation, and fallback;
  vendor bootloader and flash adapters remain pending.
- The versioned configuration store uses two CRC-protected generations,
  readback verification, and fallback to the last valid copy; target flash
  adapters and physical brownout injection remain pending.
- The local watchdog gate requires fresh progress from every registered
  communication-critical task, detects stale/missing tasks and timer rollback,
  and withholds the hardware feed on failure. FG23 and RT595 hardware-watchdog
  adapters and injected-hang evidence remain pending.
- The startup supervisor now enforces muted/RF-disabled defaults, bounded rail
  and processor validation, authenticated-boot/configuration/accessory/peer
  interlocks, and crew-session gating before audio and RF operation. Physical
  GPIO and brownout fault-injection evidence remains pending.
- The semantic status policy separates base operating state from battery, link,
  and accessory alerts; computes truthful readiness; prioritizes faults and
  recovery; and generates edge-triggered attention events. Physical patterns
  and wet/glove/visibility human-factors validation remain pending.
- The four-input button filter provides configurable debounce, one-shot
  protected long-press detection, simultaneous-button handling, and fail-quiet
  timer rollback. Physical control mapping and human-factors timing remain open.
- The accessory monitor applies hysteretic, persistence-filtered disconnected,
  microphone-open/short, and sensor-fault classification while requesting mute
  immediately on raw unsafe input. Circuit-specific thresholds and wet-fault
  calibration remain pending.
- The per-bay charger supervisor independently gates charging on pack identity,
  voltage, temperature, sensor health, charger status, and elapsed time, with
  faults latched until pack removal. Charger hardware and pack-derived limits
  remain pending.
- The device lifecycle enforces ordered factory test, internal identity
  generation, production debug lock, quarantine, and irreversible retirement.
  Production record schema v2 requires a locked state and public fingerprint
  for PASS; the secure backend and fleet revocation service remain pending.
- The fixed signed-update manifest parser validates processor/hardware target,
  newer version and anti-rollback floor, bootloader compatibility, bounded size,
  trusted signature, exact streamed length, and SHA-256 digest before staging.
  Vendor signature/hash/flash adapters and power-cut testing remain pending.
- The local service-session gate now binds authentication to a fresh challenge,
  monotonic counter, role, and exact permission subset; privileged writes require
  physical presence, sessions expire, failures lock out, and counter persistence
  fails closed. Credential/RNG/transport backends remain pending.
- The operational safety arbiter centrally combines power, startup, accessory,
  peer, watchdog, update, service, user, and system-fault inhibits. Exhaustive
  portable combinations pass; target voice/DMA/radio gate wiring and timing
  observation remain pending.
- Prototype 1 now has a controlled pre-schematic sheet partition, named power
  domains, safe-state startup contract, protection boundaries, and layout
  constraints. Its rev-A audio/power package now names exact evaluation parts,
  alternates, a corrected always-on topology, pack-side hardware ship
  isolation, an executable seven-case power model, conflict-checked H563 pins,
  a provisional physical envelope, quantitative fixtures, and all remaining
  inputs. Production qualification remains gated by measurements.
- PW-05 is dispositioned as a successful planning assumption for Rev A design
  progression. No coupon measurement is claimed; final-board repetition of its
  safety-critical cases remains mandatory.
- The Prototype 1 EVT plan now defines release-to-fabrication, receipt,
  current-limited bring-up, subsystem promotion, six-unit integration,
  wearable validation, and field-trial entry gates with per-unit records.
- All 62 controlled SYS/NET/AUD/PWR/FW/MEC requirements now map to valid
  architecture-verification tests. An executable traceability validator rejects
  unknown references, uncovered requirements, and duplicate test identifiers.

## Immediate Open Gates

- E0-03 external GPIO timing capture after the ordered logic analyzer arrives;
- current waveforms for FG23 operating modes;
- production-intent analog audio and power qualification for the provisional
  STM32H563 path;
- controlled attenuation/body-placement evidence;
- four-board ten-minute final-payload run after E0-03;
- physical confirmation of the provisional volume, connector, antenna,
  battery, controls, clip, and sealing inputs;
- released Rev A schematic/layout with passing design checks and independent
  review;
- assembly and current-limited bring-up of serialized Rev A units;
- approved headset samples, calibrated acoustic safety ceiling, integrated
  power/thermal/endurance data, and the OR-HW-018 measurement campaign;
- target firmware backends, reproducible release images, and six-unit secured
  body-worn operation;
- representative enclosure, battery retention, sealing, controls, antenna,
  drop, rain/sweat, and field-range evidence.

## Current Decision Authority

The project may proceed autonomously on reversible engineering-process decisions.

Product-owner approval is required for decisions that materially change:

- intended users;
- core match experience;
- target retail price;
- supported crew size;
- expected operating duration;
- physical form factor;
- privacy model;
- market geography;
- licensing strategy;
- risk acceptance.

## Revision History

| Revision | Date | Change |
|---|---|---|
| 0.5 | 2026-09-09 | Recorded expanded portable firmware and Prototype 1 readiness state. |
| 0.6 | 2026-09-14 | Activated accelerated parallel execution and recorded the provisional STM32H563 bench result. |
| 0.7 | 2026-09-15 | Established the named rev-A audio/power evaluation package and its remaining external and measurement gates. |
| 0.8 | 2026-12-19 | Entered Rev A EVT execution, recorded the successful PW-05 planning assumption without claiming bench evidence, and linked the integrated build/test plan. |
