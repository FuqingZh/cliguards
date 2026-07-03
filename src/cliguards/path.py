from __future__ import annotations

import os
import shutil
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, overload

from .base import raise_guard_error, reject_type

PathKind = Literal["file", "dir", "exe"]


def _normalize_file_exts(
    file_exts: str | Iterable[str] = (),
    more_file_exts: tuple[str, ...] = (),
) -> tuple[str, ...]:
    values: list[str] = []

    def append_one(value: object) -> None:
        text = str(value).strip().lower().lstrip(".")
        if text:
            values.append(text)

    if isinstance(file_exts, str):
        append_one(file_exts)
    else:
        for file_ext in file_exts:
            append_one(file_ext)

    for file_ext in more_file_exts:
        append_one(file_ext)

    return tuple(values)


@dataclass(frozen=True, slots=True)
class PathGuard:
    """Guard for path-like CLI values.

    `PathGuard` accepts `str`, `os.PathLike`, or `None`. `None` is returned
    unchanged for optional CLI values. Non-`None` values are decoded with
    `os.fsdecode`, expanded with `Path.expanduser`, and returned as
    `pathlib.Path`. When `should_resolve=True`, paths are resolved with
    `Path.resolve(strict=False)` before validation.

    Use `file`, `dir`, or `exe` to create a configured guard. File guards
    validate file-ness, optional existence, extensions, readability, and
    writability. Directory guards validate directory-ness, optional existence,
    accessibility, and writability. Executable guards treat values with path
    separators as explicit paths and plain command names as `PATH` lookups via
    `shutil.which`.

    Missing output paths are accepted only when `should_exist=False`.
    Extension checks still run for missing files. When `is_writable=True` and
    the path does not exist, the direct parent directory must already exist and
    be writable.

    Guards can be used as argparse `type` converters, called directly, parsed
    with optional CLI-name context through `parse`, or attached to Typer through
    `as_typer_option` / `as_typer_argument`.

    Examples:
        Use file, directory, and executable guards with argparse:

        ```python
        parser.add_argument("--input", type=PathGuard.file("tsv", "tsv.gz"))
        parser.add_argument(
            "--table",
            type=PathGuard.file(file_exts=("csv", "csv.gz")),
        )
        parser.add_argument(
            "--out-dir",
            type=PathGuard.dir(should_exist=False, is_writable=True),
        )
        parser.add_argument("--python", type=PathGuard.exe())
        ```

        Use Typer options:

        ```python
        def run(
            input: Annotated[
                Path,
                PathGuard.file("tsv", "tsv.gz").as_typer_option(),
            ],
            out_dir: Annotated[
                Path,
                PathGuard.dir(
                    should_exist=False,
                    is_writable=True,
                ).as_typer_option(),
            ],
            python_bin: Annotated[
                Path,
                PathGuard.exe().as_typer_option(),
            ],
        ) -> None:
            ...
        ```

        Use Typer positional arguments:

        ```python
        def run(
            input: Annotated[
                Path,
                PathGuard.file(file_exts=("csv", "csv.gz")).as_typer_argument(),
            ],
            out_dir: Annotated[
                Path,
                PathGuard.dir(
                    should_exist=False,
                    is_writable=True,
                ).as_typer_argument(),
            ],
        ) -> None:
            ...
        ```

        Parse directly when no framework is involved:

        ```python
        path = PathGuard.file("tsv").parse("data.tsv", name="--input")
        ```

    Attributes:
        kind: Path kind to validate.
        file_exts: Allowed file extensions without leading dots.
        should_exist: Whether the path must already exist.
        is_readable: Whether an existing path must be readable.
        is_writable: Whether an existing path, or missing path parent, must be
            writable.
        should_resolve: Whether returned paths should be resolved.
    """

    kind: PathKind
    file_exts: tuple[str, ...] = ()
    should_exist: bool = True
    is_readable: bool = True
    is_writable: bool = False
    should_resolve: bool = True

    @classmethod
    def file(
        cls,
        file_exts: str | Iterable[str] = (),
        *more_file_exts: str,
        should_exist: bool = True,
        is_readable: bool = True,
        is_writable: bool = False,
        should_resolve: bool = True,
    ) -> PathGuard:
        """Create a guard for file paths.

        Args:
            file_exts: Allowed extension, or iterable of allowed extensions.
            *more_file_exts: Additional allowed extensions.
            should_exist: Whether the file must already exist.
            is_readable: Whether an existing file must be readable.
            is_writable: Whether an existing file, or missing file parent, must
                be writable.
            should_resolve: Whether returned paths should be resolved.

        Returns:
            A configured file path guard.
        """
        return cls(
            kind="file",
            file_exts=_normalize_file_exts(file_exts, more_file_exts),
            should_exist=should_exist,
            is_readable=is_readable,
            is_writable=is_writable,
            should_resolve=should_resolve,
        )

    @classmethod
    def dir(
        cls,
        *,
        should_exist: bool = True,
        is_readable: bool = True,
        is_writable: bool = False,
        should_resolve: bool = True,
    ) -> PathGuard:
        """Create a guard for directory paths.

        Args:
            should_exist: Whether the directory must already exist.
            is_readable: Whether an existing directory must be accessible.
            is_writable: Whether an existing directory, or missing directory
                parent, must be writable.
            should_resolve: Whether returned paths should be resolved.

        Returns:
            A configured directory path guard.
        """
        return cls(
            kind="dir",
            should_exist=should_exist,
            is_readable=is_readable,
            is_writable=is_writable,
            should_resolve=should_resolve,
        )

    @classmethod
    def exe(cls, *, should_resolve: bool = True) -> PathGuard:
        """Create a guard for executable paths or command names.

        Args:
            should_resolve: Whether returned executable paths should be
                resolved.

        Returns:
            A configured executable path guard.
        """
        return cls(kind="exe", should_resolve=should_resolve)

    @overload
    def __call__(self, value: None) -> None: ...

    @overload
    def __call__(self, value: str | os.PathLike[str] | os.PathLike[bytes]) -> Path: ...

    def __call__(
        self,
        value: str | os.PathLike[str] | os.PathLike[bytes] | None,
    ) -> Path | None:
        """Parse and validate a path-like value.

        Args:
            value: Path-like value to validate, or `None`.

        Returns:
            `None` when `value` is `None`; otherwise a validated path.

        Raises:
            ValueError: If `value` does not satisfy this guard.
        """
        return self.parse(value)

    @overload
    def parse(self, value: None, *, name: str | None = None) -> None: ...

    @overload
    def parse(
        self,
        value: str | os.PathLike[str] | os.PathLike[bytes],
        *,
        name: str | None = None,
    ) -> Path: ...

    def parse(
        self,
        value: str | os.PathLike[str] | os.PathLike[bytes] | None,
        *,
        name: str | None = None,
    ) -> Path | None:
        """Parse and validate a path-like value.

        Args:
            value: Path-like value to validate, or `None`.
            name: Optional CLI parameter name to include in error messages.

        Returns:
            `None` when `value` is `None`; otherwise a validated path.

        Raises:
            ValueError: If `value` does not satisfy this guard.
        """
        if value is None:
            return None
        if not isinstance(value, (str, os.PathLike)):  # pyright: ignore[reportUnnecessaryIsInstance]
            reject_type(
                value, expected="a path-like value (str or os.PathLike)", name=name
            )

        raw_value = os.fsdecode(value)
        if not raw_value.strip():
            raise_guard_error("Value cannot be empty.", name=name)

        if self.kind == "exe":
            return self._parse_executable(raw_value, name=name)
        return self._parse_file_or_dir(raw_value, name=name)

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

    def _parse_file_or_dir(self, raw_value: str, *, name: str | None) -> Path:
        path = Path(raw_value).expanduser()
        if self.should_resolve:
            path = path.resolve(strict=False)

        if self.kind == "file":
            self._check_file(path, name=name)
        elif self.kind == "dir":
            self._check_dir(path, name=name)
        else:
            raise_guard_error(f"Unsupported path guard kind: {self.kind!r}.", name=name)

        return path

    def _check_file(self, path: Path, *, name: str | None) -> None:
        if self.should_exist and not path.is_file():
            raise_guard_error(f"Not a file: {path}", name=name)

        if self.file_exts and not _path_has_allowed_ext(path, self.file_exts):
            expected_exts = ", ".join(self.file_exts)
            actual_ext = _path_display_ext(path)
            raise_guard_error(
                f"Expected extension(s) in ({expected_exts}), got {actual_ext}: {path}",
                name=name,
            )

        if path.exists():
            if not path.is_file():
                raise_guard_error(f"Not a file: {path}", name=name)
            if self.is_readable and not os.access(path, os.R_OK):
                raise_guard_error(f"File not readable: {path}", name=name)
            if self.is_writable and not os.access(path, os.W_OK):
                raise_guard_error(f"File not writable: {path}", name=name)
            return

        if self.is_writable:
            parent = path.parent
            if not parent.is_dir():
                raise_guard_error(
                    f"Parent directory does not exist: {parent}", name=name
                )
            if not os.access(parent, os.W_OK):
                raise_guard_error(f"Parent directory not writable: {parent}", name=name)

    def _check_dir(self, path: Path, *, name: str | None) -> None:
        if self.should_exist and not path.is_dir():
            raise_guard_error(f"Not a directory: {path}", name=name)

        if path.exists():
            if not path.is_dir():
                raise_guard_error(f"Not a directory: {path}", name=name)
            if self.is_readable and not os.access(path, os.R_OK | os.X_OK):
                raise_guard_error(f"Directory not accessible: {path}", name=name)
            if self.is_writable and not os.access(path, os.W_OK):
                raise_guard_error(f"Directory not writable: {path}", name=name)
            return

        if self.is_writable:
            parent = path.parent
            if not parent.is_dir():
                raise_guard_error(
                    f"Parent directory does not exist: {parent}", name=name
                )
            if not os.access(parent, os.W_OK):
                raise_guard_error(f"Parent directory not writable: {parent}", name=name)

    def _parse_executable(self, raw_value: str, *, name: str | None) -> Path:
        has_separator = any(sep in raw_value for sep in (os.sep, os.altsep) if sep)
        is_path_like = raw_value.startswith(("~", ".")) or os.path.isabs(raw_value)

        if has_separator or is_path_like:
            executable_path = Path(raw_value).expanduser()
            if self.should_resolve:
                executable_path = executable_path.resolve(strict=False)
            _validate_executable_path(executable_path, name=name)
            return executable_path

        if any(char.isspace() for char in raw_value):
            raise_guard_error(
                f"Executable command must not contain whitespace: {raw_value!r}",
                name=name,
            )

        resolved_hit = shutil.which(raw_value)
        if resolved_hit is None:
            raise_guard_error(
                f"Executable not found in PATH: {raw_value!r} (consider passing an absolute path).",
                name=name,
            )
        executable_path = Path(resolved_hit)
        if self.should_resolve:
            executable_path = executable_path.resolve(strict=False)
        _validate_executable_path(executable_path, name=name)
        return executable_path


def _path_has_allowed_ext(path: Path, file_exts: tuple[str, ...]) -> bool:
    suffix_compound = "".join(path.suffixes).lower().lstrip(".")
    suffix_single = path.suffix.lower().lstrip(".")
    return suffix_compound in file_exts or suffix_single in file_exts


def _path_display_ext(path: Path) -> str:
    suffix_compound = "".join(path.suffixes).lower().lstrip(".")
    return f".{suffix_compound}" if suffix_compound else "(none)"


def _validate_executable_path(path: Path, *, name: str | None) -> None:
    if not path.exists():
        raise_guard_error(f"Executable path not found: {path}", name=name)
    if path.is_dir():
        raise_guard_error(f"Executable path is a directory: {path}", name=name)
    if os.name != "nt" and not os.access(path, os.X_OK):
        raise_guard_error(f"Not executable: {path}", name=name)
