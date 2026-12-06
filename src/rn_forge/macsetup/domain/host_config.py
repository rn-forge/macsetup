"""The typed `macsetup.toml` model and the pure merge of a shared and a host layer."""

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
_HOST_ONLY = ("runtimes.enabled", "brew.exclude")


class HostConfigError(AppException):
    """A `macsetup.toml` is unreadable, invalid or breaks a merge rule."""


@dataclass(frozen=True, slots=True)
class RuntimeVersions(StrictDataclassMixin):
    """The versions of one runtime."""

    versions: list[str] = field(default_factory=list[str])


@dataclass(frozen=True, slots=True)
class Runtimes(StrictDataclassMixin):
    """Which runtimes a host manages and their versions."""

    enabled: list[str] = field(default_factory=list[str])
    python: RuntimeVersions = field(default_factory=RuntimeVersions)
    node: RuntimeVersions = field(default_factory=RuntimeVersions)
    java: RuntimeVersions = field(default_factory=RuntimeVersions)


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
    exclude: list[str] = field(default_factory=list[str])


@dataclass(frozen=True, slots=True)
class HostConfig(StrictDataclassMixin):
    """The merged configuration of one host."""

    runtimes: Runtimes = field(default_factory=Runtimes)
    env: dict[str, str] = field(default_factory=dict[str, str])
    profile: Profile = field(default_factory=Profile)
    brew: Brew = field(default_factory=Brew)


def _validate(layer: Mapping[str, Any], source: str) -> None:
    try:
        HostConfig.from_dict(dict(layer))
    except AppException as error:
        raise HostConfigError("{}: {}", source, error.message) from error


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


def build_host_config(
    shared: Mapping[str, Any],
    host: Mapping[str, Any],
    *,
    shared_source: str,
    host_source: str,
) -> HostConfig:
    """Validate the two layers and merge the host over the shared one.

    Lists in the append paths are concatenated shared first and de-duplicated;
    `brew.exclude` then removes names from the merged brew lists; the host wins
    scalars.

    Args:
        shared: The parsed shared `macsetup.toml` (`{}` when absent).
        host: The parsed host `macsetup.toml` (`{}` when absent).
        shared_source: The shared layer's label, used in error messages.
        host_source: The host layer's label, used in error messages.

    Returns:
        The merged, validated configuration.

    Raises:
        HostConfigError: A layer has an unknown key or a wrong type, the shared
            layer sets a host-only key, or `runtimes.enabled` names an unknown runtime.
    """
    _validate(shared, shared_source)
    _validate(host, host_source)
    for key in _HOST_ONLY:
        if _lookup(shared, key) is not None:
            raise HostConfigError("{}: {} is host-only", shared_source, key)
    enabled: list[str] = _lookup(host, "runtimes.enabled") or []
    for name in enabled:
        if name not in RUNTIMES:
            raise HostConfigError(
                "{}: runtimes.enabled has unknown runtime {} (expected one of {})",
                host_source,
                name,
                ", ".join(RUNTIMES),
            )
    merged = DictUtils.merge_layers(
        ("shared", shared), ("host", host), append_paths=_APPEND_PATHS
    ).config
    for path in _APPEND_PATHS:
        value = _lookup(merged, path)
        if value is not None:
            _set(merged, path, list(dict.fromkeys(value)))
    excluded = set(_lookup(merged, "brew.exclude") or [])
    for path in ("brew.taps", "brew.formulae", "brew.casks"):
        value = _lookup(merged, path)
        if value is not None:
            _set(merged, path, [name for name in value if name not in excluded])
    return HostConfig.from_dict(merged)
