import pytest

from app.models.rhm_event import EventSeverity
from app.models.rhm_vital_reading import VitalType
from app.services.rhm.threshold_monitor import evaluate_threshold


@pytest.mark.parametrize(
    ("vital", "value", "age", "expected_severity"),
    [
        (VitalType.HEART_RATE, 39, 25, EventSeverity.CRITICAL),
        (VitalType.HEART_RATE, 121, 45, EventSeverity.CRITICAL),
        (VitalType.HEART_RATE, 49, 70, EventSeverity.CRITICAL),
        (VitalType.HEART_RATE, 45, 25, EventSeverity.WARNING),
        (VitalType.SPO2, 89, 40, EventSeverity.CRITICAL),
        (VitalType.STEPS, 6_999, 30, EventSeverity.WARNING),
        (VitalType.SLEEP_DURATION, 6, 70, EventSeverity.WARNING),
        (VitalType.RESTLESSNESS, 21, 70, EventSeverity.WARNING),
    ],
)
def test_out_of_target_readings_are_classified(vital, value, age, expected_severity):
    result = evaluate_threshold(vital, value, age)

    assert result is not None
    assert result[1] == expected_severity


@pytest.mark.parametrize(
    ("vital", "value", "age"),
    [
        (VitalType.HEART_RATE, 70, 25),
        (VitalType.HEART_RATE, 80, 45),
        (VitalType.HEART_RATE, 80, 70),
        (VitalType.SPO2, 97, 40),
        (VitalType.STEPS, 10_000, 30),
        (VitalType.STRESS_SCORE, 80, 30),
        (VitalType.SLEEP_DURATION, 7.5, 70),
        (VitalType.RESTLESSNESS, 8, 70),
    ],
)
def test_in_target_readings_do_not_raise_alerts(vital, value, age):
    assert evaluate_threshold(vital, value, age) is None
