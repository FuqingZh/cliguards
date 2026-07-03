from __future__ import annotations

import math
from typing import Any, cast

import pytest

from cliguards import NumericRangeGuard


def test_positive_rejects_zero() -> None:
    guard = NumericRangeGuard.positive()

    assert guard("0.1") == 0.1
    with pytest.raises(ValueError, match="Must be > 0"):
        guard("0")


def test_non_negative_accepts_zero() -> None:
    assert NumericRangeGuard.non_negative()("0") == 0.0


def test_negative_rejects_zero() -> None:
    guard = NumericRangeGuard.negative()

    assert guard("-0.1") == -0.1
    with pytest.raises(ValueError, match="Must be < 0"):
        guard("0")


def test_non_positive_accepts_zero() -> None:
    assert NumericRangeGuard.non_positive()("0") == 0.0


def test_unit_interval_half_open() -> None:
    guard = NumericRangeGuard.unit_interval(should_include_min=True, should_include_max=False)

    assert guard("0") == 0.0
    with pytest.raises(ValueError, match="Must be < 1"):
        guard("1")


def test_int_kind_returns_int() -> None:
    value = NumericRangeGuard.non_negative(value_kind="int")("2")

    assert value == 2
    assert isinstance(value, int)


def test_float_kind_returns_float() -> None:
    value = NumericRangeGuard.non_negative(value_kind="float")("2")

    assert value == 2.0
    assert isinstance(value, float)


def test_invalid_numeric_string_rejected() -> None:
    with pytest.raises(ValueError, match="Cannot parse"):
        NumericRangeGuard.non_negative()("abc")


def test_bool_rejected() -> None:
    with pytest.raises(ValueError, match="Expected a number"):
        NumericRangeGuard.non_negative()(True)


def test_allowed_values_can_be_outside_range() -> None:
    guard = NumericRangeGuard.make(value_kind="int", min_value=1, allowed_values=(-1,))

    assert guard("-1") == -1


def test_non_finite_float_rejected_by_default() -> None:
    with pytest.raises(ValueError, match="Must be finite"):
        NumericRangeGuard.make()("nan")
    with pytest.raises(ValueError, match="Must be finite"):
        NumericRangeGuard.make()(math.inf)


def test_non_finite_float_allowed_when_configured() -> None:
    value = NumericRangeGuard.make(is_finite=False)("inf")

    assert math.isinf(value)


def test_none_passes_through() -> None:
    assert NumericRangeGuard.non_negative()(None) is None


def test_invalid_constructor_config_rejected() -> None:
    with pytest.raises(ValueError, match="min_value"):
        NumericRangeGuard.make(min_value=2, max_value=1)
    with pytest.raises(ValueError, match="Open equal"):
        NumericRangeGuard.make(min_value=1, max_value=1, should_include_min=False)
    with pytest.raises(ValueError, match="value_kind"):
        NumericRangeGuard.make(value_kind=cast(Any, "decimal"))
