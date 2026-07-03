from __future__ import annotations

import argparse
from pathlib import Path

import pytest

from cliguards import PathGuard


def test_argparse_converts_explicit_path(tmp_path: Path) -> None:
    file_in = tmp_path / "data.tsv"
    file_in.write_text("x\n", encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=PathGuard.file("tsv"))

    ns = parser.parse_args(["--input", str(file_in)])

    assert ns.input == file_in.resolve()


def test_argparse_converts_string_default(tmp_path: Path) -> None:
    file_in = tmp_path / "data.tsv"
    file_in.write_text("x\n", encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=PathGuard.file("tsv"), default=str(file_in))

    ns = parser.parse_args([])

    assert ns.input == file_in.resolve()


def test_argparse_leaves_non_string_default_as_is(tmp_path: Path) -> None:
    file_in = tmp_path / "data.tsv"
    file_in.write_text("x\n", encoding="utf-8")
    default = file_in.resolve()
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=PathGuard.file("tsv"), default=default)

    ns = parser.parse_args([])

    assert ns.input is default


def test_argparse_help_does_not_validate_bad_default() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=PathGuard.file("tsv"), default="missing.tsv")

    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["--help"])

    assert exc_info.value.code == 0
