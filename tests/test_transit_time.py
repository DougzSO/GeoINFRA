"""Transport time: arithmetic with hand-checked values. The inputs are test numbers."""

import math

import pytest

from geoinfra import transit_time as tt


def test_vehicle_leg_adds_moving_and_handling_time() -> None:
    assert tt.vehicle_leg_hours(100, 50, 1.0, 0.5) == pytest.approx(3.5)
    assert tt.vehicle_leg_hours(0, 50, 0, 0) == 0


def test_pipeline_residence_time_is_pipe_mass_over_mass_flow() -> None:
    # 10 km, 0.2 m, 800 kg/m3: the pipe holds 251.33 t; at 100 t/h that is 2.5133 h
    mass_t = math.pi * 0.2**2 / 4 * 10_000 * 800 / 1000
    assert tt.pipeline_residence_hours(10, 100, 0.2, 800) == pytest.approx(mass_t / 100)


def test_chain_sums_the_legs() -> None:
    assert tt.chain_hours([3.5, 2.0]) == pytest.approx(5.5)


@pytest.mark.parametrize(
    "call",
    [
        lambda: tt.vehicle_leg_hours(100, 0, 0, 0),
        lambda: tt.vehicle_leg_hours(-1, 50, 0, 0),
        lambda: tt.pipeline_residence_hours(10, 100, 0.2, float("nan")),
        lambda: tt.chain_hours([-1.0]),
    ],
)
def test_invalid_inputs_are_rejected(call) -> None:
    with pytest.raises(ValueError):
        call()
