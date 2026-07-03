from __future__ import annotations
# pyright: reportUnusedFunction=false

import builtins
from pathlib import Path
from typing import Annotated, Any

import pytest
import typer
from typer.testing import CliRunner

from cliguards import HexColorGuard, NumericRangeGuard, PathGuard


def stringify_float(value: float) -> str:
    assert isinstance(value, float)
    return f"{value:.1f}"


def test_typer_option_works_with_annotated(tmp_path: Path) -> None:
    file_in = tmp_path / "data.tsv"
    file_in.write_text("x\n", encoding="utf-8")
    app = typer.Typer()

    @app.command()
    def main(
        file_in: Annotated[
            Path,
            PathGuard.file("tsv").as_typer_option("--file-in"),
        ],
    ) -> None:
        typer.echo(str(file_in))

    result = CliRunner().invoke(app, ["--file-in", str(file_in)])

    assert result.exit_code == 0
    assert file_in.resolve().as_posix() in result.output


def test_typer_argument_works_with_annotated(tmp_path: Path) -> None:
    file_in = tmp_path / "data.tsv"
    file_in.write_text("x\n", encoding="utf-8")
    app = typer.Typer()

    @app.command()
    def main(
        file_in: Annotated[
            Path,
            PathGuard.file("tsv").as_typer_argument(),
        ],
    ) -> None:
        typer.echo(str(file_in))

    result = CliRunner().invoke(app, [str(file_in)])

    assert result.exit_code == 0
    assert file_in.resolve().as_posix() in result.output


def test_typer_help_does_not_validate_bad_default() -> None:
    app = typer.Typer()

    @app.command()
    def main(
        color: Annotated[
            str,
            HexColorGuard().as_typer_option("--color"),
        ] = "red",
    ) -> None:
        typer.echo(color)

    result = CliRunner().invoke(app, ["--help"])

    assert result.exit_code == 0


def test_typer_default_is_guarded_when_command_runs() -> None:
    app = typer.Typer()

    @app.command()
    def main(
        color: Annotated[
            str,
            HexColorGuard().as_typer_option("--color"),
        ] = "#33aaFF",
    ) -> None:
        typer.echo(color)

    result = CliRunner().invoke(app, [])

    assert result.exit_code == 0
    assert "#33AAFF" in result.output


def test_typer_user_callback_runs_after_guard() -> None:
    app = typer.Typer()

    @app.command()
    def main(
        alpha: Annotated[
            float,
            NumericRangeGuard.positive().as_typer_option(
                "--alpha",
                callback=stringify_float,
            ),
        ],
    ) -> None:
        typer.echo(alpha)

    result = CliRunner().invoke(app, ["--alpha", "0.25"])

    assert result.exit_code == 0
    assert "0.2" in result.output


@pytest.mark.parametrize("kwarg", ["parser", "click_type", "exists", "min", "resolve_path"])
def test_typer_overlapping_parameters_rejected(kwarg: str) -> None:
    with pytest.raises(ValueError, match="overlap"):
        PathGuard.file("tsv").as_typer_option("--input", **{kwarg: object()})


def test_typer_missing_dependency_error(monkeypatch: pytest.MonkeyPatch) -> None:
    real_import = builtins.__import__

    def fake_import(name: str, *args: Any, **kwargs: Any) -> Any:
        level = args[3] if len(args) >= 4 else kwargs.get("level", 0)
        if name == "typer" and level == 0:
            raise ModuleNotFoundError(name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)

    with pytest.raises(RuntimeError, match=r"cliguards\[typer\]"):
        HexColorGuard().as_typer_option("--color")
