"""Exercise missing radio nodes and interference using deterministic faults.

These are transport-model checks, not measurements of RF or processor hardware.
"""

from dataclasses import replace
from pathlib import Path

import pytest

from openref_sim.run import run_scenario
from openref_sim.scenario import FaultSpec, load_scenario


def base_scenario():
    return replace(load_scenario(
        Path(__file__).parents[1] / "scenarios/six_nodes_nominal.yaml"
    ), duration_seconds=3)


def test_missing_node_stops_transmitting_and_returns():
    scenario = replace(base_scenario(), faults=(
        FaultSpec("disable_node", 500_000, node_id=6),
        FaultSpec("enable_node", 1_500_000, node_id=6),
    ))
    simulation, summary = run_scenario(scenario)
    transmissions = [event.time_us for event in simulation.trace
                     if event.event == "tx_start" and event.node_id == 6]
    assert any(time < 500_000 for time in transmissions)
    assert not any(500_000 <= time < 1_500_000 for time in transmissions)
    assert any(time >= 1_500_000 for time in transmissions)
    assert summary["queue_overflows"] == 0


def test_radio_blackout_loses_packets_then_recovers():
    scenario = replace(base_scenario(), faults=(
        FaultSpec("packet_loss", 500_000, duration_us=1_000_000, probability=1),
    ))
    simulation, summary = run_scenario(scenario)
    assert summary["randomly_lost"] > 0
    assert any(event.event == "packet_delivered" and event.time_us > 1_600_000
               for event in simulation.trace)
    second, second_summary = run_scenario(scenario)
    assert simulation.trace == second.trace
    assert summary == second_summary


@pytest.mark.parametrize("probability", [-0.1, 1.1, float("nan")])
def test_invalid_interference_probability_is_rejected(probability):
    scenario = replace(base_scenario(), faults=(
        FaultSpec("packet_loss", 500_000, duration_us=1_000_000, probability=probability),
    ))
    with pytest.raises(ValueError, match="probability"):
        run_scenario(scenario)
