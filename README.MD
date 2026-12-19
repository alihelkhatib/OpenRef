# OpenRef

OpenRef is an open-source professional communication system for sports match officials.
The goal is reliable, accessible, professional-grade crew audio for rugby and
soccer officials without phones, internet service, cloud services, or venue
infrastructure.

## Current Phase

OpenRef is in Prototype 1 Rev A engineering development. The program is now
preparing the first integrated, production-intent wearable build while closing
the remaining radio, audio, power, mechanical, and safety evidence needed to
start controlled testing.
The repository includes portable firmware, FG23 radio integration, RT595 and
STM32H563 audio-processor integration, hardware interface contracts, and host
simulation.
Hardware readiness is tracked in the program status documents; host tests do
not establish physical board readiness.

Prototype 0 established the development-board network and processor path.
Prototype 1 now focuses on:

- a custom STM32H563 plus FGM230/FG23 wearable board;
- real headset audio and bounded acoustic output;
- integrated battery, ship path, regulation, controls, and service access;
- six-unit body-worn communication, recovery, and endurance testing; and
- a traceable ten-unit engineering build for controlled field evaluation.

See [docs/program/program-status.md](docs/program/program-status.md) and
[docs/program/prototype-roadmap.md](docs/program/prototype-roadmap.md). The
executable build and test sequence is
[Prototype 1 EVT Plan](docs/testing/prototype1-evt-plan.md).

The active execution baseline is the
[Accelerated Production Plan](docs/program/accelerated-production-plan.md).
It authorizes Prototype 1 design and residual Prototype 0 evidence collection
to proceed in parallel, targeting ten production-intent wearable units for a
controlled field pilot while retaining non-waivable commercial-release gates.

## Repository Map

| Path | Purpose |
|---|---|
| `docs/` | Product, requirements, architecture, standards, testing, compliance, and program docs. |
| `simulator/` | Deterministic Python simulator for early radio scheduling and recovery analysis. |
| `firmware/` | Portable C firmware, host tests, and FG23/audio-processor board integration. |
| `hardware/` | Electronics interface contracts, pin allocation, and CAD assets. |
| `mechanical/` | Mechanical and enclosure workspace placeholder. |
| `software/` | Desktop/mobile/service software workspace placeholder. |
| `tools/` | Capture, analysis, firmware test, and engineering validation scripts. |
| `artifacts/` | Local run-data convention and external archival guidance. |

See [Repository and Evidence Workflow](docs/program/repository-workflow.md) for
where generated bench output belongs and how milestone evidence is archived.

## Simulator Quick Start

For repository-wide setup, tests, hardware simulation limits, and recovery
guidance, see [CONTRIBUTING.md](CONTRIBUTING.md).

```bash
cd simulator
python -m pip install -e ".[dev]"
python -m pytest
python -m openref_sim.cli scenarios/six_nodes_nominal.yaml \
  --trace results/nominal-trace.csv \
  --summary results/nominal-summary.json
python -m openref_sim.sweep scenarios/six_nodes_nominal.yaml \
  --csv results/prototype-0-sweep.csv
```

## Near-Term Build Direction

1. Preserve and merge the qualified STM32H563/FG23 implementation and evidence.
2. Restore a green host baseline and continuous integration.
3. Freeze the remaining electrical and physical inputs and start Prototype 1
   rev-A schematic/layout work.
4. Close external radio timing, current, attenuation, and six-node evidence in
   parallel with PCB, enclosure, firmware, and fixture development.
