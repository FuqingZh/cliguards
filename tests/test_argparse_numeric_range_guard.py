from __future__ import annotations

import argparse

import pytest

from cliguards import NumericRangeGuard


def test_argparse_converts_explicit_number() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--alpha", type=NumericRangeGuard.positive())

    ns = parser.parse_args(["--alpha", "0.5"])

    assert ns.alpha == 0.5


def test_argparse_converts_string_default() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--alpha", type=NumericRangeGuard.positive(), default="0.5")

    ns = parser.parse_args([])

    assert ns.alpha == 0.5


def test_argparse_leaves_non_string_default_as_is() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--alpha", type=NumericRangeGuard.positive(), default=0.5)

    ns = parser.parse_args([])

    assert ns.alpha == 0.5


def test_argparse_help_does_not_validate_bad_default() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--alpha", type=NumericRangeGuard.positive(), default="-1")

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["--help"])

    assert exc_info.value.code == 0
