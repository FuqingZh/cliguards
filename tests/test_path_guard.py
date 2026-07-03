from __future__ import annotations

import os
import stat
from pathlib import Path
from typing import Any, cast

import pytest

from cliguards import PathGuard


def test_file_accepts_simple_extension(tmp_path: Path) -> None:
    file_in = tmp_path / "table.tsv"
    file_in.write_text("x\n", encoding="utf-8")

    assert PathGuard.file("tsv")(file_in) == file_in.resolve()


def test_file_accepts_compound_extension(tmp_path: Path) -> None:
    file_in = tmp_path / "table.tsv.gz"
    file_in.write_text("x\n", encoding="utf-8")

    assert PathGuard.file("tsv.gz")(str(file_in)) == file_in.resolve()


def test_file_rejects_wrong_extension(tmp_path: Path) -> None:
    file_in = tmp_path / "table.xlsx"
    file_in.write_text("x\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Expected extension"):
        PathGuard.file("tsv")(file_in)


def test_file_checks_extension_when_missing_output(tmp_path: Path) -> None:
    guard = PathGuard.file("xlsx", should_exist=False)

    assert guard(tmp_path / "out.xlsx") == (tmp_path / "out.xlsx").resolve()

    with pytest.raises(ValueError, match="Expected extension"):
        guard(tmp_path / "out.tsv")


def test_missing_output_writable_checks_parent(tmp_path: Path) -> None:
    guard = PathGuard.file("xlsx", should_exist=False, is_writable=True)

    assert guard(tmp_path / "out.xlsx") == (tmp_path / "out.xlsx").resolve()

    with pytest.raises(ValueError, match="Parent directory does not exist"):
        guard(tmp_path / "missing" / "out.xlsx")


def test_existing_unwritable_file_rejected_when_requested(tmp_path: Path) -> None:
    if os.name == "nt":
        pytest.skip("POSIX permission check only")

    file_in = tmp_path / "locked.tsv"
    file_in.write_text("x\n", encoding="utf-8")
    file_in.chmod(stat.S_IRUSR)
    try:
        if os.geteuid() == 0:
            pytest.skip("root can write despite mode bits")
        with pytest.raises(ValueError, match="File not writable"):
            PathGuard.file("tsv", is_writable=True)(file_in)
    finally:
        file_in.chmod(stat.S_IRUSR | stat.S_IWUSR)


def test_dir_accepts_directory_and_rejects_file(tmp_path: Path) -> None:
    assert PathGuard.dir()(tmp_path) == tmp_path.resolve()

    file_in = tmp_path / "x.txt"
    file_in.write_text("x\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Not a directory"):
        PathGuard.dir()(file_in)


def test_exe_resolves_command_from_path() -> None:
    path_python = PathGuard.exe()("python")

    assert path_python.is_file()
    assert os.access(path_python, os.X_OK)


def test_exe_rejects_command_fragment() -> None:
    with pytest.raises(ValueError, match="must not contain whitespace"):
        PathGuard.exe()("python -m module")


def test_none_passes_through() -> None:
    assert PathGuard.file("tsv")(None) is None


def test_resolve_false_preserves_relative_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    file_in = tmp_path / "table.tsv"
    file_in.write_text("x\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert PathGuard.file("tsv", should_resolve=False)("table.tsv") == Path("table.tsv")


def test_unsupported_type_rejected() -> None:
    with pytest.raises(ValueError, match="Expected a path-like value"):
        PathGuard.file()(cast(Any, 123))
