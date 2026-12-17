import pytest
from hypothesis import given
from hypothesis import strategies as st

from android_cookbook.full_display_diagnostics import parse_duration_ms

pytestmark = pytest.mark.unit


@given(
    seconds=st.integers(
        min_value=0,
        max_value=59,
    ),
    milliseconds=st.integers(
        min_value=0,
        max_value=999,
    ),
)
def test_duration_conversation(
    seconds,
    milliseconds,
):

    raw = f"+{seconds}s{milliseconds}ms"

    expected = seconds * 1000 + milliseconds

    assert parse_duration_ms(raw) == expected


@given(
    total_ms=st.integers(
        min_value=0,
        max_value=3600000,
    )
)
def test_duration_round_trip(total_ms):

    seconds, milliseconds = divmod(
        total_ms,
        1000,
    )

    raw = f"+{seconds}s{milliseconds}ms"

    assert parse_duration_ms(raw) == total_ms
