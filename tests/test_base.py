import pytest

from cliguards.base import GuardError, format_error, raise_guard_error


def test_format_error_without_name() -> None:
    assert format_error("Invalid value") == "Invalid value"


def test_format_error_with_name() -> None:
    assert format_error("Invalid value", name="--input") == "[--input]: Invalid value"


def test_raise_uses_guard_error() -> None:
    with pytest.raises(GuardError, match=r"\[--x\]: Bad"):
        raise_guard_error("Bad", name="--x")
