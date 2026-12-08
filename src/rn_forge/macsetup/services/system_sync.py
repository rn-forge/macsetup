"""`macsetup system sync`: install the pinned python, node and java runtimes."""

from __future__ import annotations

from pathlib import Path

from rn_forge.commons import CommandResult, CommandRunner
from rn_forge.commons.runtime.console import console

from rn_forge.macsetup.domain.host_config import RUNTIMES, HostConfig
from rn_forge.macsetup.domain.layout import Layout
from rn_forge.macsetup.domain.runtimes import enabled_versions, resolve_temurin

__all__ = ["system_sync"]

_SCRIPT = 'export PAGER=cat; source "$1" && shift && "$@"'


def shell_args(init: Path, command: list[str]) -> list[str]:
    """The argv that runs *command* in a child zsh after sourcing *init*.

    nvm and SDKMAN are shell functions, so each call needs its own shell; the
    command is passed as argv, never interpolated into the script.
    """
    return ["zsh", "-c", _SCRIPT, "_", str(init), *command]


def _run(runner: CommandRunner, init: Path, command: list[str]) -> CommandResult:
    return runner.run(shell_args(init, command))


def _stream(runner: CommandRunner, init: Path, command: list[str]) -> int:
    return runner.stream(shell_args(init, command))


def _sync_python(layout: Layout, specs: list[str], runner: CommandRunner) -> bool:
    console.info("Syncing python runtimes ...")
    installed: list[str] = []
    failed = False
    for spec in specs:
        console.info("Installing python {} ...", spec)
        if runner.stream(["uv", "python", "install", spec]) == 0:
            installed.append(spec)
        else:
            console.error("python {} not available — skipping", spec)
            failed = True
    if not installed:
        console.error("no python versions were installed")
        return False
    runner.stream(["uv", "python", "install", installed[0], "--default"])
    version = runner.run(
        [str(layout.user_home / ".local" / "bin" / "python"), "--version"]
    )
    console.success(
        "python runtimes synced (default: {}, {})",
        installed[0],
        (version.stdout or version.stderr).strip(),
    )
    return not failed


def _sync_node(layout: Layout, specs: list[str], runner: CommandRunner) -> bool:
    console.info("Syncing node runtimes ...")
    init = layout.user_home / ".nvm" / "nvm.sh"
    installed: list[str] = []
    failed = False
    for spec in specs:
        console.info("Installing node {} ...", spec)
        install = (
            ["nvm", "install", "--lts"] if spec == "lts" else ["nvm", "install", spec]
        )
        if _stream(runner, init, install) != 0:
            console.error("node {} not available — skipping", spec)
            failed = True
            continue
        found = _run(
            runner, init, ["nvm", "version", "lts/*" if spec == "lts" else spec]
        )
        installed.append(found.stdout.strip() or spec)
    if not installed:
        console.error("no node versions were installed")
        return False
    _stream(runner, init, ["nvm", "alias", "default", installed[0]])
    out = _run(runner, init, ["nvm", "exec", "default", "node", "--version"])
    lines = out.stdout.strip().splitlines()
    console.success(
        "node runtimes synced (default: {}, {})",
        installed[0],
        lines[-1] if lines else "",
    )
    return not failed


def _sync_java(layout: Layout, specs: list[str], runner: CommandRunner) -> bool:
    console.info("Syncing java runtimes ...")
    init = layout.user_home / ".sdkman" / "bin" / "sdkman-init.sh"
    console.info("Searching for java versions ...")
    listing = _run(runner, init, ["sdk", "list", "java"]).stdout
    installed: list[str] = []
    failed = False
    for spec in specs:
        identifier = resolve_temurin(spec, listing)
        if identifier is None:
            console.error("no Temurin build found for java '{}' — skipping", spec)
            failed = True
            continue
        console.info("Installing java {} ...", identifier)
        if _stream(runner, init, ["sdk", "install", "java", identifier]) == 0:
            installed.append(identifier)
        else:
            console.error("failed to install java {} — skipping", identifier)
            failed = True
    if not installed:
        console.error("no java versions were installed")
        return False
    _stream(runner, init, ["sdk", "default", "java", installed[0]])
    console.success("java runtimes synced (default: {})", installed[0])
    return not failed


def system_sync(layout: Layout, config: HostConfig, runner: CommandRunner) -> bool:
    """Install the python, node and java versions the host enables.

    Each enabled runtime is attempted even when an earlier one failed. A version
    that cannot be resolved or installed is logged and skipped. A runtime the
    host does not enable is skipped and counts as success.

    Args:
        layout: Where the user's home is.
        config: The merged host configuration (enabled runtimes and versions).
        runner: Runs `uv`, `nvm` and `sdk`.

    Returns:
        True when nothing was skipped and every enabled runtime had versions.
    """
    versions = enabled_versions(config)
    sync = {"python": _sync_python, "node": _sync_node, "java": _sync_java}
    results: list[bool] = []
    for name in RUNTIMES:
        if name not in versions:
            console.info("{} not enabled for this host — skipping", name)
            continue
        if not versions[name]:
            console.error(
                "no {} versions configured — add runtimes.{}.versions to macsetup.toml",
                name,
                name,
            )
            results.append(False)
            continue
        results.append(sync[name](layout, versions[name], runner))
    return all(results)
