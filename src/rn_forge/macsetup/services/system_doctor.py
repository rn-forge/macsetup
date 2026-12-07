"""`macsetup system doctor`: presence-only toolchain and runtime-layout checks."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from rn_forge.commons import CommandRunner

from rn_forge.macsetup.domain.host_config import HostConfigError
from rn_forge.macsetup.domain.layout import Layout
from rn_forge.macsetup.domain.report import Report, Status
from rn_forge.macsetup.services.host_config import load_host_config

__all__ = ["system_doctor"]

TOOLCHAIN = "toolchain"
RUNTIME = "runtime"
CONFIG = "config"
OMZ_PLUGINS = ("zsh-completions", "zsh-autosuggestions", "zsh-syntax-highlighting")
RELAY_SUBJECT = "rn-forge: apply Homebrew remote relay"
_INIT = "run 'macsetup system init'"
_PROFILE_SYNC = "run 'macsetup profile sync'"


def _live_link(path: Path) -> bool:
    return path.is_symlink() and path.exists()


def _check_homebrew(
    report: Report, layout: Layout, env: Mapping[str, str], runner: CommandRunner
) -> None:
    if not runner.which("brew"):
        report.add(Status.ERROR, TOOLCHAIN, "homebrew", f"homebrew not found — {_INIT}")
        return
    first = runner.run(["brew", "--version"]).stdout.splitlines()
    report.add(Status.OK, TOOLCHAIN, "homebrew", first[0] if first else "")
    custom = Path(env.get("ZSH_CUSTOM") or layout.user_home / ".oh-my-zsh" / "custom")
    for plugin in OMZ_PLUGINS:
        if (custom / "plugins" / plugin).is_dir():
            report.add(
                Status.OK,
                TOOLCHAIN,
                "omz-plugin",
                f"oh-my-zsh plugin '{plugin}' present",
            )
        else:
            report.add(
                Status.DRIFT,
                TOOLCHAIN,
                "omz-plugin",
                f"oh-my-zsh plugin '{plugin}' missing — {_INIT}",
            )


def _check_ohmyzsh(report: Report, layout: Layout) -> None:
    if (layout.user_home / ".oh-my-zsh").is_dir():
        report.add(Status.OK, TOOLCHAIN, "oh-my-zsh", "oh-my-zsh present")
    else:
        report.add(
            Status.DRIFT, TOOLCHAIN, "oh-my-zsh", f"oh-my-zsh not found — {_INIT}"
        )


def _check_shkit(report: Report, layout: Layout) -> None:
    if (layout.rnf_home / "shkit" / "current" / "shkit.sh").is_file():
        report.add(Status.OK, TOOLCHAIN, "shkit", "shkit present")
    else:
        report.add(Status.DRIFT, TOOLCHAIN, "shkit", f"shkit not found — {_INIT}")


def _check_runtime_managers(
    report: Report, layout: Layout, runner: CommandRunner, enabled: list[str]
) -> None:
    if runner.which("uv"):
        version = runner.run(["uv", "--version"]).stdout.strip()
        report.add(Status.OK, TOOLCHAIN, "uv", version)
    else:
        report.add(Status.DRIFT, TOOLCHAIN, "uv", f"uv not found — {_INIT}")
    if "node" in enabled:
        if (layout.user_home / ".nvm").is_dir():
            report.add(Status.OK, TOOLCHAIN, "nvm", "nvm present")
        else:
            report.add(Status.DRIFT, TOOLCHAIN, "nvm", f"nvm not found — {_INIT}")
    if "java" in enabled:
        if (layout.user_home / ".sdkman" / "bin" / "sdkman-init.sh").is_file():
            report.add(Status.OK, TOOLCHAIN, "sdkman", "sdkman present")
        else:
            report.add(Status.DRIFT, TOOLCHAIN, "sdkman", f"sdkman not found — {_INIT}")


def _check_layout(report: Report, layout: Layout) -> None:
    current = layout.product_home / "current"
    if _live_link(current):
        report.add(
            Status.OK,
            RUNTIME,
            "current-symlink",
            f"macsetup current -> {current.readlink()}",
        )
    else:
        report.add(
            Status.ERROR,
            RUNTIME,
            "current-symlink",
            f"macsetup 'current' symlink missing or broken — {_PROFILE_SYNC}",
        )
    if _live_link(layout.rnf_home / "bin" / "macsetup"):
        report.add(Status.OK, RUNTIME, "bin-symlink", "bin/macsetup linked")
    else:
        report.add(
            Status.ERROR,
            RUNTIME,
            "bin-symlink",
            f"bin/macsetup missing or broken — {_PROFILE_SYNC}",
        )
    if _live_link(layout.rnf_home / "completions" / "_macsetup"):
        report.add(
            Status.OK, RUNTIME, "completions-symlink", "completions/_macsetup linked"
        )
    else:
        report.add(
            Status.DRIFT,
            RUNTIME,
            "completions-symlink",
            f"completions/_macsetup missing or broken — {_PROFILE_SYNC}",
        )


def _check_relay(report: Report, runner: CommandRunner) -> None:
    """Report, never as a problem, whether Homebrew carries the remote relay patch."""
    if not runner.which("brew"):
        return
    prefix_result = runner.run(["brew", "--prefix"])
    prefix = prefix_result.stdout.strip()
    if not prefix_result.ok or not prefix:
        return
    root = Path(prefix)
    if not runner.run(["git", "-C", prefix, "rev-parse", "--show-toplevel"]).ok:
        return
    subject = runner.run(["git", "-C", str(root), "log", "-1", "--pretty=%s"])
    if subject.ok and RELAY_SUBJECT in subject.stdout.splitlines():
        report.add(
            Status.OK,
            RUNTIME,
            "relay",
            "Homebrew is patched with the remote relay (macsetup brew relay --reset to undo)",
        )
    else:
        report.add(
            Status.OK,
            RUNTIME,
            "relay",
            "Homebrew is on a clean base (no remote relay patch)",
        )


def _check_config(report: Report, layout: Layout, host: str) -> list[str]:
    """Report whether `macsetup.toml` is valid; return the enabled runtimes (none when invalid)."""
    found = Report(CONFIG)
    enabled: list[str] = []
    try:
        config = load_host_config(layout, host)
    except HostConfigError as error:
        found.add(Status.ERROR, TOOLCHAIN, "host-config", error.message)
    else:
        found.add(Status.OK, TOOLCHAIN, "host-config", "macsetup.toml is valid")
        enabled = list(config.runtimes.enabled)
    report.extend(found)
    return enabled


def system_doctor(
    layout: Layout, env: Mapping[str, str], runner: CommandRunner, host: str
) -> Report:
    """Check the config, toolchain and runtime layout. Presence only: no version is compared.

    An invalid `macsetup.toml` is reported as an error and the host is treated
    as enabling no runtime.
    """
    report = Report("system")
    enabled = _check_config(report, layout, host)
    _check_homebrew(report, layout, env, runner)
    _check_ohmyzsh(report, layout)
    _check_shkit(report, layout)
    _check_runtime_managers(report, layout, runner, enabled)
    _check_layout(report, layout)
    _check_relay(report, runner)
    return report
