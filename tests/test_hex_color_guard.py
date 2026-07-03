from __future__ import annotations

import pytest
from typing import Any, cast

from cliguards import HexColorGuard


def test_hex_color_normalizes_to_uppercase() -> None:
    assert HexColorGuard()("#33aaFF") == "#33AAFF"


@pytest.mark.parametrize("value", ["33AAFF", "#3AF", "#33AAFFFF", "red", ""])
def test_invalid_hex_colors_rejected(value: str) -> None:
    with pytest.raises(ValueError, match="#RRGGBB|empty"):
        HexColorGuard()(value)


def test_non_string_rejected() -> None:
    with pytest.raises(ValueError, match="Expected a string"):
        HexColorGuard()(cast(Any, 123))


def test_none_passes_through() -> None:
    assert HexColorGuard()(None) is None
