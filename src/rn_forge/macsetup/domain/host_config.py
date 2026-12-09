"""The typed `macsetup.toml` model and the pure merge of a host's tool tables with their shared presets."""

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
    "Omz",
    "Profile",
    "Runtime",
    "build_host_config",
]

RUNTIMES = {"python": "uv", "node": "nvm", "java": "sdkman"}
"""Each runtime and the tool table that manages it."""

_HOST_ONLY = ("enabled", "extends", "exclude")


class HostConfigError(AppException):
    """A `macsetup.toml` is unreadable, invalid or breaks a merge rule."""


@dataclass(frozen=True, slots=True)
class Profile(StrictDataclassMixin):
    """Shell profile settings: exported variables, `path` entries and sourced files."""

    env: dict[str, str] = field(default_factory=dict[str, str])
    path: list[str] = field(default_factory=list[str])
    source: list[str] = field(default_factory=list[str])


@dataclass(frozen=True, slots=True)
class Omz(StrictDataclassMixin):
    """oh-my-zsh settings."""

    theme: str | None = None
    plugins: list[str] = field(default_factory=list[str])


@dataclass(frozen=True, slots=True)
class Brew(StrictDataclassMixin):
    """Homebrew taps, formulae, casks and environment."""

    taps: list[str] = field(default_factory=list[str])
    formulae: list[str] = field(default_factory=list[str])
    casks: list[str] = field(default_factory=list[str])
    env: dict[str, str] = field(default_factory=dict[str, str])


@dataclass(frozen=True, slots=True)
class Runtime(StrictDataclassMixin):
    """One runtime manager's versions and default."""

    versions: list[str] = field(default_factory=list[str])
    default: str | None = None

    @property
    def installed(self) -> list[str]:
        """The versions to install: `default` first, then `versions` without it.

        With no `default`, the versions as listed (the first is the default).
        """
        if self.default is None:
            return list(self.versions)
        return [self.default, *(v for v in self.versions if v != self.default)]


@dataclass(frozen=True, slots=True)
class HostConfig(StrictDataclassMixin):
    """The merged configuration of one host; a tool the host leaves out or disables is None."""

    profile: Profile | None = None
    omz: Omz | None = None
    brew: Brew | None = None
    uv: Runtime | None = None
    nvm: Runtime | None = None
    sdkman: Runtime | None = None

    def runtime(self, name: str) -> Runtime | None:
        """Return the table of the runtime *name* (a `RUNTIMES` key), or None when off."""
        return getattr(self, RUNTIMES[name])

    @property
    def enabled(self) -> list[str]:
        """The runtimes whose table is on, in `RUNTIMES` order."""
        return [name for name in RUNTIMES if self.runtime(name) is not None]


_TOOLS: dict[str, type[StrictDataclassMixin]] = {
    "profile": Profile,
    "omz": Omz,
    "brew": Brew,
    **dict.fromkeys(RUNTIMES.values(), Runtime),
}

_LISTS = {
    "profile": ("path", "source"),
    "omz": ("plugins",),
    "brew": ("taps", "formulae", "casks"),
    **dict.fromkeys(RUNTIMES.values(), ("versions",)),
}


def _table(value: Any, source: str, where: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise HostConfigError("{}: {} must be a table", source, where)
    return value  # pyright: ignore[reportUnknownVariableType]


def _validate(table: Mapping[str, Any], tool: str, source: str, where: str) -> None:
    try:
        _TOOLS[tool].from_dict(dict(table))
    except AppException as error:
        raise HostConfigError("{}: {}: {}", source, where, error.message) from error


def _presets(shared: Mapping[str, Any], source: str) -> dict[str, dict[str, Any]]:
    extra = sorted(key for key in shared if key != "presets")
    if extra:
        raise HostConfigError(
            "{}: {} outside [presets.<tool>.<name>] (shared holds only presets)",
            source,
            ", ".join(extra),
        )
    result: dict[str, dict[str, Any]] = {}
    tools = _table(shared.get("presets", {}), source, "presets")
    for tool, named in tools.items():
        if tool not in _TOOLS:
            raise HostConfigError(
                "{}: presets.{}: unknown tool (expected one of {})",
                source,
                tool,
                ", ".join(_TOOLS),
            )
        named = _table(named, source, f"presets.{tool}")
        result[tool] = {}
        for name, preset in named.items():
            where = f"preset {tool}.{name}"
            preset = _table(preset, source, where)
            for key in _HOST_ONLY:
                if key in preset:
                    raise HostConfigError(
                        "{}: {}: {} is not allowed in a preset", source, where, key
                    )
            _validate(preset, tool, source, where)
            result[tool][str(name)] = preset
    return result


def _names(value: Any, source: str, where: str, *, one: bool = False) -> list[str]:
    if one and isinstance(value, str):
        return [value]
    if not isinstance(value, list) or not all(
        isinstance(name, str)
        for name in value  # pyright: ignore[reportUnknownVariableType]
    ):
        raise HostConfigError(
            "{}: {} must be {}a list of strings", source, where, "a string or " * one
        )
    return list(value)  # pyright: ignore[reportUnknownArgumentType]


def _host_tables(host: Mapping[str, Any], source: str) -> dict[str, Mapping[str, Any]]:
    if "presets" in host:
        raise HostConfigError("{}: presets is not allowed in a host", source)
    for tool in host:
        if tool not in _TOOLS:
            raise HostConfigError(
                "{}: {}: unknown table (expected one of {})",
                source,
                tool,
                ", ".join(_TOOLS),
            )
    return {tool: _table(host[tool], source, tool) for tool in host}


def _build_tool(
    tool: str,
    table: Mapping[str, Any],
    presets: Mapping[str, Mapping[str, Any]],
    *,
    host_source: str,
) -> Any:
    enabled = table.get("enabled", True)
    if not isinstance(enabled, bool):
        raise HostConfigError("{}: {}.enabled must be a boolean", host_source, tool)
    own = {key: value for key, value in table.items() if key not in _HOST_ONLY}
    _validate(own, tool, host_source, tool)
    exclude = _names(table.get("exclude", []), host_source, f"{tool}.exclude")
    default = ["default"] if "default" in presets else []
    extends = _names(
        table.get("extends", default), host_source, f"{tool}.extends", one=True
    )
    for name in extends:
        if name not in presets:
            raise HostConfigError(
                "{}: {}.extends names unknown preset {} (expected one of {})",
                host_source,
                tool,
                name,
                ", ".join(presets) or "none",
            )
    if not enabled:
        return None
    merged = DictUtils.merge_layers(
        *((name, presets[name]) for name in extends),
        ("host", own),
        append_paths=_LISTS[tool],
    ).config
    for key in _LISTS[tool]:
        if key in merged:
            merged[key] = [
                name for name in dict.fromkeys(merged[key]) if name not in exclude
            ]
    result = _TOOLS[tool].from_dict(merged)
    if isinstance(result, Runtime) and result.default is None and not result.versions:
        raise HostConfigError(
            "{}: {} has neither default nor versions", host_source, tool
        )
    return result


def build_host_config(
    shared: Mapping[str, Any],
    host: Mapping[str, Any],
    *,
    shared_source: str,
    host_source: str,
) -> HostConfig:
    """Validate the layers and merge each tool table of the host with its presets.

    The shared layer holds only `[presets.<tool>.<name>]` tables. For each tool
    table the host has and has not turned off with `enabled = false`, the
    presets in its `extends` merge in order, then the table itself: tables merge
    key by key, lists are concatenated and de-duplicated, and the last layer
    wins a scalar. `extends` is a name or a list; left out it is `["default"]`
    when that preset exists and `[]` otherwise. Finally `exclude` removes its
    entries from every list of the tool. A tool the host leaves out or turns off
    is None and takes nothing from its presets.

    Args:
        shared: The parsed shared `macsetup.toml` (`{}` when absent).
        host: The parsed host `macsetup.toml` (`{}` when absent).
        shared_source: The shared layer's label, used in error messages.
        host_source: The host layer's label, used in error messages.

    Returns:
        The merged, validated configuration.

    Raises:
        HostConfigError: A layer has an unknown tool, key or preset name or a
            wrong type, shared holds anything but presets, a preset has
            `enabled`, `extends` or `exclude`, the host has `presets`, or a
            runtime that is on has neither `default` nor `versions`.
    """
    presets = _presets(shared, shared_source)
    tables = _host_tables(host, host_source)
    built = {
        tool: _build_tool(tool, table, presets.get(tool, {}), host_source=host_source)
        for tool, table in tables.items()
    }
    return HostConfig(**built)
