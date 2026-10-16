"""Invalid hardware assumptions must fail before scheduling any events."""

from dataclasses import replace
from pathlib import Path

import pytest

from openref_sim.scenario import NodeSpec, load_scenario


@pytest.fixture
def nominal():
    return load_scenario(Path(__file__).parents[1] / "scenarios/six_nodes_nominal.yaml")


@pytest.mark.parametrize("field,value", [
    ("duration_seconds", float("nan")),
    ("radio_bitrate_bps", 0),
    ("frame_duration_ms", 0.0001),
    ("heartbeat_interval_ms", 0),
    ("heartbeat_timeout_ms", float("inf")),
    ("max_queue_frames", -1),
    ("propagation_delay_us", -1),
    ("packet_loss_probability", 1.1),
    ("packet_loss_probability", float("nan")),
    ("schedule_slots", 2),
    ("initial_coordinator_id", 99),
    ("nodes", ()),
    ("nodes", (NodeSpec(1), NodeSpec(1))),
    ("nodes", (NodeSpec(1, -1_000_000),)),
    ("nodes", (NodeSpec(1, float("nan")),)),
])
def test_invalid_assumptions_are_rejected(nominal, field, value):
    with pytest.raises(ValueError):
        replace(nominal, **{field: value})


def test_overloaded_schedule_is_valid_for_failure_experiments(nominal):
    # Physical overload is useful evidence, unlike an invalid clock or node map.
    assert replace(nominal, slot_spacing_us=1).slot_spacing_us == 1
