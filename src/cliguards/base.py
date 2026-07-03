from __future__ import annotations

from typing import Any, NoReturn


class GuardError(ValueError):
    """Internal guard validation error."""


def format_error(message: str, *, name: str | None = None) -> str:
    if name:
        return f"[{name}]: {message}"
    return message


def raise_guard_error(message: str, *, name: str | None = None) -> NoReturn:
    raise GuardError(format_error(message, name=name))


def reject_type(
    value: Any,
    *,
    expected: str,
    name: str | None = None,
) -> None:
    raise_guard_error(
        f"Expected {expected}, got {type(value).__name__}.",
        name=name,
    )
