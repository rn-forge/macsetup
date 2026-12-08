"""The typed `macsetup.toml` model and the pure merge of the included presets and a host."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from rn_forge.commons.exceptions import AppException
from rn_forge.commons.lang.collections import DictUtils
from rn_forge.commons.lang.dataclasses import StrictDataclassMixin

__all__ = [
    "RUNTIMES",
    "Brew",
    "HostConfig",
    "HostConfigError",
    "Profile",
    "RuntimeVersions",
    "Runtimes",
    "build_host_config",
]

RUNTIMES = ("python", "node", "java")

_APPEND_PATHS = (
    *(f"runtimes.{name}.versions" for name in RUNTIMES),
    "profile.omz_plugins",
    "brew.taps",
    "brew.formulae",
    "brew.casks",
)


class HostConfigError(AppException):
    """A `macsetup.toml` is unreadable, invalid or breaks a merge rule."""


@dataclass(frozen=True, slots=True)
class RuntimeVersions(StrictDataclassMixin):
    """The versions of one runtime."""

    versions: list[str] = field(default_factory=list[str])


@dataclass(frozen=True, slots=True)
class Runtimes(StrictDataclassMixin):
    """The versions of each runtime; a runtime with versions is enabled."""

    python: RuntimeVersions = field(default_factory=RuntimeVersions)
    node: RuntimeVersions = field(default_factory=RuntimeVersions)
    java: RuntimeVersions = field(default_factory=RuntimeVersions)

    @property
    def enabled(self) -> list[str]:
        """The runtimes with at least one version, in `RUNTIMES` order."""
        return [name for name in RUNTIMES if getattr(self, name).versions]


@dataclass(frozen=True, slots=True)
class Profile(StrictDataclassMixin):
    """Shell profile settings."""

    omz_plugins: list[str] = field(default_factory=list[str])


@dataclass(frozen=True, slots=True)
class Brew(StrictDataclassMixin):
    """Homebrew taps, formulae and casks."""

    taps: list[str] = field(default_factory=list[str])
    formulae: list[str] = field(default_factory=list[str])
    casks: list[str] = field(default_factory=list[str])


@dataclass(frozen=True, slots=True)
class HostConfig(StrictDataclassMixin):
    """The merged configuration of one host."""

    runtimes: Runtimes = field(default_factory=Runtimes)
    env: dict[str, str] = field(default_factory=dict[str, str])
    profile: Profile = field(default_factory=Profile)
    brew: Brew = field(default_factory=Brew)


def _validate(layer: Mapping[str, Any], source: str, label: str | None = None) -> None:
    try:
        HostConfig.from_dict(dict(layer))
    except AppException as error:
        prefix = f"preset {label}: " if label else ""
        raise HostConfigError("{}: {}{}", source, prefix, error.message) from error


def _lookup(layer: Mapping[str, Any], dotted: str) -> Any:
    node: Any = layer
    for part in dotted.split("."):
        if not isinstance(node, Mapping) or part not in node:
            return None
        node = node[part]  # pyright: ignore[reportUnknownVariableType]
    return node  # pyright: ignore[reportUnknownVariableType]


def _set(merged: dict[str, Any], dotted: str, value: list[str]) -> None:
    *parents, leaf = dotted.split(".")
    node = merged
    for part in parents:
        node = node.setdefault(part, {})
    node[leaf] = value


def _presets(shared: Mapping[str, Any], source: str) -> dict[str, Mapping[str, Any]]:
    extra = sorted(key for key in shared if key != "presets")
    if extra:
        raise HostConfigError(
            "{}: {} outside [presets.<name>] (shared holds only presets)",
            source,
            ", ".join(extra),
        )
    table: Any = shared.get("presets", {})
    if not isinstance(table, Mapping):
        raise HostConfigError("{}: presets must be a table of tables", source)
    result: dict[str, Mapping[str, Any]] = {}
    for name, preset in table.items():  # pyright: ignore[reportUnknownVariableType]
        if not isinstance(preset, Mapping):
            raise HostConfigError("{}: preset {} must be a table", source, name)
        if "include" in preset:
            raise HostConfigError(
                "{}: preset {}: include is not allowed in a preset", source, name
            )
        _validate(preset, source, str(name))  # pyright: ignore[reportUnknownArgumentType]
        result[str(name)] = preset  # pyright: ignore[reportUnknownArgumentType]
    return result


def _include(host: Mapping[str, Any], source: str) -> list[str]:
    if "presets" in host:
        raise HostConfigError("{}: presets is not allowed in a host", source)
    include: Any = host.get("include", [])
    if not isinstance(include, list) or not all(
        isinstance(name, str)
        for name in include  # pyright: ignore[reportUnknownVariableType]
    ):
        raise HostConfigError("{}: include must be a list of strings", source)
    _validate({key: value for key, value in host.items() if key != "include"}, source)
    return list(include)  # pyright: ignore[reportUnknownArgumentType]


def build_host_config(
    shared: Mapping[str, Any],
    host: Mapping[str, Any],
    *,
    shared_source: str,
    host_source: str,
) -> HostConfig:
    """Validate the layers and merge the included presets, then the host.

    The shared layer holds only `[presets.<name>]` tables. The host's `include`
    names the presets it takes. They merge in `include` order, then the host
    over them: lists in the append paths are concatenated in that order and
    de-duplicated, and the last layer wins a scalar.

    Args:
        shared: The parsed shared `macsetup.toml` (`{}` when absent).
        host: The parsed host `macsetup.toml` (`{}` when absent).
        shared_source: The shared layer's label, used in error messages.
        host_source: The host layer's label, used in error messages.

    Returns:
        The merged, validated configuration.

    Raises:
        HostConfigError: A layer has an unknown key or a wrong type, shared holds
            anything but presets, a preset has `include`, the host has `presets`,
            or `include` names a preset that does not exist.
    """
    presets = _presets(shared, shared_source)
    include = _include(host, host_source)
    for name in include:
        if name not in presets:
            raise HostConfigError(
                "{}: include names unknown preset {} (expected one of {})",
                host_source,
                name,
                ", ".join(presets) or "none",
            )
    own = {key: value for key, value in host.items() if key != "include"}
    merged = DictUtils.merge_layers(
        *((name, presets[name]) for name in include),
        ("host", own),
        append_paths=_APPEND_PATHS,
    ).config
    for path in _APPEND_PATHS:
        value = _lookup(merged, path)
        if value is not None:
            _set(merged, path, list(dict.fromkeys(value)))
    return HostConfig.from_dict(merged)
