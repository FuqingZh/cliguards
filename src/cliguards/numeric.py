from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, overload

from .base import raise_guard_error, reject_type


NumericKind = Literal["int", "float"]


@dataclass(frozen=True, slots=True)
class NumericRangeGuard:
    """Guard for numeric CLI values.

    `NumericRangeGuard` accepts `str`, `int`, `float`, or `None`. `None` is
    returned unchanged for optional CLI values. Boolean values are rejected even
    though `bool` is an `int` subclass.

    Values are parsed before validation. `value_kind="int"` parses with
    `int(...)` and returns an `int`; `value_kind="float"` parses with
    `float(...)` and returns a `float`. `allowed_values` are accepted before
    finite and range checks, which makes them explicit exceptions to the main
    numeric range. Float guards reject NaN and infinity by default when
    `is_finite=True`.

    Use `make` for custom ranges, or convenience constructors such as
    `positive`, `non_negative`, `negative`, `non_positive`, and
    `unit_interval`. Range bounds are controlled by `min_value`, `max_value`,
    `should_include_min`, and `should_include_max`. Invalid configurations such
    as `min_value > max_value` are rejected when the guard is created.

    Guards can be used as argparse `type` converters, called directly, parsed
    with optional CLI-name context through `parse`, or attached to Typer through
    `as_typer_option` / `as_typer_argument`.

    Examples:
        Use with argparse:

        ```python
        parser.add_argument("--alpha", type=NumericRangeGuard.positive())
        parser.add_argument(
            "--probability",
            type=NumericRangeGuard.make(
                min_value=0,
                max_value=1,
                should_include_max=False,
            ),
        )
        parser.add_argument(
            "--threads",
            type=NumericRangeGuard.make(
                value_kind="int",
                min_value=1,
                max_value=64,
            ),
        )
        ```

        Use Typer options:

        ```python
        def run(
            alpha: Annotated[
                float,
                NumericRangeGuard.positive().as_typer_option(),
            ],
            threads: Annotated[
                int,
                NumericRangeGuard.make(
                    value_kind="int",
                    min_value=1,
                    max_value=64,
                ).as_typer_option(),
            ],
        ) -> None:
            ...
        ```

        Use Typer positional arguments:

        ```python
        def run(
            alpha: Annotated[
                float,
                NumericRangeGuard.unit_interval().as_typer_argument(),
            ],
        ) -> None:
            ...
        ```

        Parse directly when no framework is involved:

        ```python
        alpha = NumericRangeGuard.unit_interval().parse("0.25", name="--alpha")
        ```

    Attributes:
        value_kind: Numeric output kind, either `"int"` or `"float"`.
        min_value: Optional lower bound.
        max_value: Optional upper bound.
        allowed_values: Explicit values accepted before range checks.
        should_include_min: Whether `min_value` is inclusive.
        should_include_max: Whether `max_value` is inclusive.
        is_finite: Whether float values must be finite.
    """

    value_kind: NumericKind = "float"
    min_value: int | float | None = None
    max_value: int | float | None = None
    allowed_values: tuple[int | float, ...] = ()
    should_include_min: bool = True
    should_include_max: bool = True
    is_finite: bool = True

    def __post_init__(self) -> None:
        if self.value_kind not in ("int", "float"):
            raise ValueError(
                f"`value_kind` must be 'int' or 'float', got {self.value_kind!r}."
            )
        if self.min_value is not None and self.max_value is not None:
            min_value = float(self.min_value)
            max_value = float(self.max_value)
            if min_value > max_value:
                raise ValueError(
                    f"`min_value` ({self.min_value}) must be <= `max_value` ({self.max_value})."
                )
            if min_value == max_value and (
                not self.should_include_min or not self.should_include_max
            ):
                raise ValueError("Open equal numeric ranges are impossible.")

    @classmethod
    def make(
        cls,
        value_kind: NumericKind = "float",
        *,
        min_value: int | float | None = None,
        max_value: int | float | None = None,
        allowed_values: Sequence[int | float] = (),
        should_include_min: bool = True,
        should_include_max: bool = True,
        is_finite: bool = True,
    ) -> NumericRangeGuard:
        """Create a numeric range guard.

        Args:
            value_kind: Numeric output kind, either `"int"` or `"float"`.
            min_value: Optional lower bound.
            max_value: Optional upper bound.
            allowed_values: Explicit values accepted before range checks.
            should_include_min: Whether `min_value` is inclusive.
            should_include_max: Whether `max_value` is inclusive.
            is_finite: Whether float values must be finite.

        Returns:
            A configured numeric range guard.

        Raises:
            ValueError: If the range configuration is invalid.
        """
        return cls(
            value_kind=value_kind,
            min_value=min_value,
            max_value=max_value,
            allowed_values=tuple(allowed_values),
            should_include_min=should_include_min,
            should_include_max=should_include_max,
            is_finite=is_finite,
        )

    @classmethod
    def positive(
        cls,
        value_kind: NumericKind = "float",
        *,
        is_finite: bool = True,
    ) -> NumericRangeGuard:
        """Create a guard that accepts values greater than zero.

        Args:
            value_kind: Numeric output kind, either `"int"` or `"float"`.
            is_finite: Whether float values must be finite.

        Returns:
            A configured positive numeric guard.
        """
        return cls.make(
            value_kind=value_kind,
            min_value=0,
            should_include_min=False,
            is_finite=is_finite,
        )

    @classmethod
    def non_negative(
        cls,
        value_kind: NumericKind = "float",
        *,
        is_finite: bool = True,
    ) -> NumericRangeGuard:
        """Create a guard that accepts values greater than or equal to zero.

        Args:
            value_kind: Numeric output kind, either `"int"` or `"float"`.
            is_finite: Whether float values must be finite.

        Returns:
            A configured non-negative numeric guard.
        """
        return cls.make(
            value_kind=value_kind,
            min_value=0,
            should_include_min=True,
            is_finite=is_finite,
        )

    @classmethod
    def negative(
        cls,
        value_kind: NumericKind = "float",
        *,
        is_finite: bool = True,
    ) -> NumericRangeGuard:
        """Create a guard that accepts values less than zero.

        Args:
            value_kind: Numeric output kind, either `"int"` or `"float"`.
            is_finite: Whether float values must be finite.

        Returns:
            A configured negative numeric guard.
        """
        return cls.make(
            value_kind=value_kind,
            max_value=0,
            should_include_max=False,
            is_finite=is_finite,
        )

    @classmethod
    def non_positive(
        cls,
        value_kind: NumericKind = "float",
        *,
        is_finite: bool = True,
    ) -> NumericRangeGuard:
        """Create a guard that accepts values less than or equal to zero.

        Args:
            value_kind: Numeric output kind, either `"int"` or `"float"`.
            is_finite: Whether float values must be finite.

        Returns:
            A configured non-positive numeric guard.
        """
        return cls.make(
            value_kind=value_kind,
            max_value=0,
            should_include_max=True,
            is_finite=is_finite,
        )

    @classmethod
    def unit_interval(
        cls,
        value_kind: NumericKind = "float",
        *,
        should_include_min: bool = True,
        should_include_max: bool = True,
        is_finite: bool = True,
    ) -> NumericRangeGuard:
        """Create a guard for values between zero and one.

        Args:
            value_kind: Numeric output kind, either `"int"` or `"float"`.
            should_include_min: Whether zero is accepted.
            should_include_max: Whether one is accepted.
            is_finite: Whether float values must be finite.

        Returns:
            A configured unit interval guard.
        """
        return cls.make(
            value_kind=value_kind,
            min_value=0,
            max_value=1,
            should_include_min=should_include_min,
            should_include_max=should_include_max,
            is_finite=is_finite,
        )

    @overload
    def __call__(self, value: None) -> None: ...

    @overload
    def __call__(self, value: str | int | float) -> int | float: ...

    def __call__(self, value: str | int | float | None) -> int | float | None:
        """Parse and validate a numeric value.

        Args:
            value: Numeric value or numeric string to validate, or `None`.

        Returns:
            `None` when `value` is `None`; otherwise an `int` or `float`.

        Raises:
            ValueError: If `value` does not satisfy this guard.
        """
        return self.parse(value)

    @overload
    def parse(self, value: None, *, name: str | None = None) -> None: ...

    @overload
    def parse(
        self,
        value: str | int | float,
        *,
        name: str | None = None,
    ) -> int | float: ...

    def parse(
        self,
        value: str | int | float | None,
        *,
        name: str | None = None,
    ) -> int | float | None:
        """Parse and validate a numeric value.

        Args:
            value: Numeric value or numeric string to validate, or `None`.
            name: Optional CLI parameter name to include in error messages.

        Returns:
            `None` when `value` is `None`; otherwise an `int` or `float`.

        Raises:
            ValueError: If `value` does not satisfy this guard.
        """
        if value is None:
            return None
        if isinstance(value, bool):
            reject_type(value, expected="a number or numeric string", name=name)
        if not isinstance(value, (str, int, float)):  # pyright: ignore[reportUnnecessaryIsInstance]
            reject_type(value, expected="a number or numeric string", name=name)

        raw_value = str(value).strip()
        if not raw_value:
            raise_guard_error("Value cannot be empty.", name=name)

        parsed_value = self._parse_raw(raw_value, name=name)
        self._validate_value(parsed_value, name=name)
        return parsed_value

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

    def _parse_raw(self, raw_value: str, *, name: str | None) -> int | float:
        try:
            if self.value_kind == "int":
                return int(raw_value)
            return float(raw_value)
        except Exception:
            raise_guard_error(f"Cannot parse {raw_value!r} as {self.value_kind}.", name=name)
        raise AssertionError("unreachable")

    def _validate_value(self, parsed_value: int | float, *, name: str | None) -> None:
        numeric_value = float(parsed_value)
        if numeric_value in {float(value) for value in self.allowed_values}:
            return

        if self.value_kind == "float" and self.is_finite:
            if not math.isfinite(float(parsed_value)):
                raise_guard_error(f"Must be finite, got {parsed_value!r}.", name=name)

        if self.min_value is not None:
            min_value = float(self.min_value)
            is_valid = (
                numeric_value >= min_value
                if self.should_include_min
                else numeric_value > min_value
            )
            if not is_valid:
                op = ">=" if self.should_include_min else ">"
                raise_guard_error(f"Must be {op} {self.min_value}, got {parsed_value!r}.", name=name)

        if self.max_value is not None:
            max_value = float(self.max_value)
            is_valid = (
                numeric_value <= max_value
                if self.should_include_max
                else numeric_value < max_value
            )
            if not is_valid:
                op = "<=" if self.should_include_max else "<"
                raise_guard_error(f"Must be {op} {self.max_value}, got {parsed_value!r}.", name=name)
