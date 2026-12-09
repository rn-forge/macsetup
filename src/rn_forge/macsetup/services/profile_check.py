"""`macsetup profile check`: does the installed profile match what `profile sync` would render?"""

from __future__ import annotations

from pathlib import Path

from rn_forge.commons.exceptions import AppException

from rn_forge.macsetup.domain.host_config import HostConfig, HostConfigError
from rn_forge.macsetup.domain.layout import Layout
from rn_forge.macsetup.domain.report import Report, Status
from rn_forge.macsetup.services.host_config import load_host_config

__all__ = ["profile_check", "render_profile"]

PROFILE = "profile"
_PROFILE_FILE = "profile.zsh"
_SYNC = "run 'macsetup profile sync'"


def render_profile(layout: Layout, host: str) -> bytes:
    """Render `macsetup.toml`'s settings, the shared profile, aliases and host profile.

    The TOML part comes first, in this order: the env exports (`brew.env`, then
    `profile.env`), `ZSH_THEME`, `typeset -U path` and `path=(...)`, the
    `plugins=(...)` line, and a `source` line per `profile.source` entry. Then
    the raw shared profile and aliases; the host profile, when present, comes last so
    that it wins.

    Raises:
        AppException: A required source file is missing.
        HostConfigError: A `macsetup.toml` is invalid.
    """
    config = layout.config_home
    host_profile = config / "hosts" / host / _PROFILE_FILE
    parts = [
        "#################### macsetup profile — rendered by profile/sync.sh, DO NOT EDIT\n".encode(),
        _render_toml(load_host_config(layout, host), config),
        _read(config / "shared" / _PROFILE_FILE),
        b"\n#################### aliases\n",
        _read(config / "shared" / "aliases.zsh"),
    ]
    if host_profile.is_file():
        parts.append(f"\n#################### host overrides: {host}\n".encode())
        parts.append(_read(host_profile))
    return b"".join(parts)


def _render_toml(config: HostConfig, checkout: Path) -> bytes:
    plugins = config.omz.plugins if config.omz else []
    theme = config.omz.theme if config.omz else None
    path = config.profile.path if config.profile else []
    source = config.profile.source if config.profile else []
    env = {
        **(config.brew.env if config.brew else {}),
        **(config.profile.env if config.profile else {}),
    }
    if not (env or theme or path or plugins or source):
        return b""
    lines = ["#################### macsetup.toml"]
    lines.extend(f'export {name}="{value}"' for name, value in env.items())
    if theme:
        lines.append(f'export ZSH_THEME="{theme}"')
    if path:
        lines.extend(["typeset -U path", f"path=({' '.join(path)} $path)"])
    if plugins:
        lines.append(f"plugins=({' '.join(plugins)})")
    lines.extend(f'source "{checkout / entry}"' for entry in source)
    return ("\n".join(lines) + "\n").encode()


def _read(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as error:
        raise AppException("cannot render the profile: {} ({})", path, error) from error


def _patched(layout: Layout, rc: Path) -> bool:
    try:
        text = rc.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return layout.marker in text and layout.source_line in text


def profile_check(layout: Layout, host: str) -> Report:
    """Check the host directory exists, the rendered profile is fresh and both rc files are patched."""
    report = Report(PROFILE)
    if not (layout.config_home / "hosts" / host).is_dir():
        report.add(
            Status.WARNING,
            PROFILE,
            "host-profile",
            f"no config for host '{host}' — create hosts/{host}/ in macsetup-config",
        )
        return report

    rendered = layout.rendered_profile
    if not rendered.is_file():
        report.add(
            Status.DRIFT,
            PROFILE,
            "rendered-profile",
            f"no rendered profile at {rendered} — {_SYNC}",
        )
    else:
        try:
            fresh = rendered.read_bytes() == render_profile(layout, host)
        except HostConfigError as error:
            report.add(Status.ERROR, PROFILE, "host-config", error.message)
        else:
            if fresh:
                report.add(
                    Status.OK,
                    PROFILE,
                    "rendered-profile",
                    "rendered profile.zsh is up to date",
                )
            else:
                report.add(
                    Status.DRIFT,
                    PROFILE,
                    "rendered-profile",
                    f"rendered profile.zsh is stale — {_SYNC}",
                )

    for name, check in ((".zprofile", "zprofile"), (".zshrc", "zshrc")):
        if _patched(layout, layout.user_home / name):
            report.add(Status.OK, PROFILE, check, f"{name} is patched")
        else:
            report.add(
                Status.DRIFT,
                PROFILE,
                check,
                f"{name} is missing the macsetup marker/profile lines — {_SYNC}",
            )
    return report
