from __future__ import annotations

import argparse

import pytest

from cliguards import HexColorGuard


def test_argparse_converts_explicit_hex_color() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--color", type=HexColorGuard())

    ns = parser.parse_args(["--color", "#33aaFF"])

    assert ns.color == "#33AAFF"


def test_argparse_converts_string_default() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--color", type=HexColorGuard(), default="#33aaFF")

    ns = parser.parse_args([])

    assert ns.color == "#33AAFF"


def test_argparse_help_does_not_validate_bad_default() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--color", type=HexColorGuard(), default="red")

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["--help"])

    assert exc_info.value.code == 0
