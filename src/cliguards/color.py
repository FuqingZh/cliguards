from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, overload

from .base import raise_guard_error, reject_type

_RE_HEX6 = re.compile(r"#[0-9A-Fa-f]{6}$")


@dataclass(frozen=True, slots=True)
class HexColorGuard:
    """Guard for `#RRGGBB` color values.

    `HexColorGuard` accepts `str` or `None`. `None` is returned unchanged for
    optional CLI values. String values are stripped, validated against the
    exact `#RRGGBB` form, and returned with uppercase hex digits.

    This guard intentionally does not parse general CSS colors. Shorthand
    colors such as `#RGB`, alpha colors such as `#RRGGBBAA`, named colors, and
    RGB tuples are rejected.

    Use the instance directly, call `parse`, or attach it to Typer through
    `as_typer_option` / `as_typer_argument`.

    Examples:
        Use with argparse:

        ```python
        parser.add_argument("--color", type=HexColorGuard())
        ```

        Use Typer options:

        ```python
        def run(
            color: Annotated[
                str,
                HexColorGuard().as_typer_option(),
            ],
        ) -> None:
            ...
        ```

        Use Typer positional arguments:

        ```python
        def run(
            color: Annotated[
                str,
                HexColorGuard().as_typer_argument(),
            ],
        ) -> None:
            ...
        ```

        Parse directly when no framework is involved:

        ```python
        color = HexColorGuard().parse("#33aaFF", name="--color")
        ```
    """

    @overload
    def __call__(self, value: None) -> None: ...

    @overload
    def __call__(self, value: str) -> str: ...

    def __call__(self, value: str | None) -> str | None:
        """Parse and validate a color value.

        Args:
            value: Color value to validate, or `None`.

        Returns:
            `None` when `value` is `None`; otherwise an uppercase `#RRGGBB`
            string.

        Raises:
            ValueError: If `value` is not a valid `#RRGGBB` color.
        """
        return self.parse(value)

    @overload
    def parse(self, value: None, *, name: str | None = None) -> None: ...

    @overload
    def parse(self, value: str, *, name: str | None = None) -> str: ...

    def parse(self, value: str | None, *, name: str | None = None) -> str | None:
        """Parse and validate a color value.

        Args:
            value: Color value to validate, or `None`.
            name: Optional CLI parameter name to include in error messages.

        Returns:
            `None` when `value` is `None`; otherwise an uppercase `#RRGGBB`
            string.

        Raises:
            ValueError: If `value` is not a valid `#RRGGBB` color.
        """
        if value is None:
            return None
        if not isinstance(value, str):  # pyright: ignore[reportUnnecessaryIsInstance]
            reject_type(value, expected="a string in '#RRGGBB' format", name=name)

        color_value = value.strip()
        if not color_value:
            raise_guard_error("Color hex string cannot be empty.", name=name)
        if not _RE_HEX6.fullmatch(color_value):
            raise_guard_error(
                f"Color hex string must be in the format '#RRGGBB', got {color_value!r}.",
                name=name,
            )
        return f"#{color_value[1:].upper()}"

    def as_typer_option(self, *param_decls: str, **kwargs: Any) -> Any:
        """Create a Typer `Option` metadata object guarded by this instance.

        Args:
            *param_decls: Option declarations passed to `typer.Option`.
            **kwargs: Additional keyword arguments passed to `typer.Option`.

        Returns:
            A Typer option metadata object suitable for `typing.Annotated`.

        Raises:
            RuntimeError: If Typer is not installed.
            ValueError: If `kwargs` contain parameters owned by cliguards.
        """
        from .typer import create_typer_option

        return create_typer_option(self, *param_decls, **kwargs)

    def as_typer_argument(self, *param_decls: str, **kwargs: Any) -> Any:
        """Create a Typer `Argument` metadata object guarded by this instance.

        Args:
            *param_decls: Argument declarations passed to `typer.Argument`.
            **kwargs: Additional keyword arguments passed to `typer.Argument`.

        Returns:
            A Typer argument metadata object suitable for `typing.Annotated`.

        Raises:
            RuntimeError: If Typer is not installed.
            ValueError: If `kwargs` contain parameters owned by cliguards.
        """
        from .typer import create_typer_argument

        return create_typer_argument(self, *param_decls, **kwargs)
