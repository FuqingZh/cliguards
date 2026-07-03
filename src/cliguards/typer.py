from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .base import GuardError

_BLOCKED_TYPER_KWARGS = {
    "parser",
    "click_type",
    "min",
    "max",
    "clamp",
    "exists",
    "file_okay",
    "dir_okay",
    "readable",
    "writable",
    "resolve_path",
    "allow_dash",
    "path_type",
}


def create_typer_option(guard: Callable[[Any], Any], *param_decls: str, **kwargs: Any) -> Any:
    typer = _import_typer()
    callback = _create_callback(typer, guard, kwargs.pop("callback", None))
    _reject_overlapping_kwargs(kwargs)
    return typer.Option(*param_decls, callback=callback, **kwargs)


def create_typer_argument(
    guard: Callable[[Any], Any],
    *param_decls: str,
    **kwargs: Any,
) -> Any:
    typer = _import_typer()
    callback = _create_callback(typer, guard, kwargs.pop("callback", None))
    _reject_overlapping_kwargs(kwargs)
    return typer.Argument(*param_decls, callback=callback, **kwargs)


def _import_typer() -> Any:
    try:
        import typer
    except ModuleNotFoundError as err:
        raise RuntimeError(
            "Typer support requires the optional dependency: install `cliguards[typer]`."
        ) from err
    return typer


def _reject_overlapping_kwargs(kwargs: dict[str, Any]) -> None:
    blocked = sorted(_BLOCKED_TYPER_KWARGS.intersection(kwargs))
    if blocked:
        names = ", ".join(blocked)
        raise ValueError(f"Typer parameter(s) overlap with cliguards semantics: {names}.")


def _create_callback(
    typer: Any,
    guard: Callable[[Any], Any],
    user_callback: Callable[[Any], Any] | None,
) -> Callable[[Any], Any]:
    def callback(value: Any) -> Any:
        try:
            parsed_value = guard(value)
        except GuardError as err:
            raise typer.BadParameter(str(err)) from err
        if user_callback is None:
            return parsed_value
        return user_callback(parsed_value)

    return callback
