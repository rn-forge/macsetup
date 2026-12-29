"""The `brew` group: `macsetup brew diff`."""

from __future__ import annotations

import difflib
from contextlib import ExitStack
from importlib.resources import as_file
from pathlib import Path

from rn_forge.cli import CliApp, ExitCode
from rn_forge.commons import CommandResult, CommandRunner
from rn_forge.commons.exceptions import AppException
from rn_forge.commons.runtime.console import OutputMode, console

from rn_forge.macsetup import assets
from rn_forge.macsetup.commands import output, wiring
from rn_forge.macsetup.commands.output import JsonOption
from rn_forge.macsetup.domain.host_config import HostConfigError
from rn_forge.macsetup.domain.layout import Layout
from rn_forge.macsetup.domain.report import Status
from rn_forge.macsetup.services import brew_relay
from rn_forge.macsetup.services.brew_diff import (
    UNMANAGED,
    brew_diff,
    brew_disabled,
    plan_host_brew,
    write_host_brew,
)
from rn_forge.macsetup.services.brew_sync import brew_sync

__all__ = ["brew_app", "diff", "relay", "sync"]


def show_stderr(result: CommandResult) -> None:
    """Print brew's own complaint, which it writes to stderr."""
    if result.stderr.strip():
        console.warning("{}", console.escape(result.stderr.rstrip("\n")))


def show_all(result: CommandResult) -> None:
    """Print brew's own output for the check, as the shell version let it through."""
    if result.stdout.strip():
        output.say(result.stdout.rstrip("\n"))
    show_stderr(result)


def show_proposed_edit(layout: Layout, host: str, run: CommandRunner) -> None:
    """Show the `--write` edit as a diff; a failure to plan it is a warning."""
    try:
        edit = plan_host_brew(layout, host, run)
    except (AppException, HostConfigError) as error:
        console.warning("{}", console.escape(error.message))
        return
    label = str(edit.path)
    text = "".join(
        difflib.unified_diff(
            edit.before.splitlines(keepends=True),
            edit.after.splitlines(keepends=True),
            fromfile=label,
            tofile=label,
        )
    )
    if text:
        console.diff(text, title="proposed change — run 'macsetup brew diff --write'")


def diff(all: bool = False, write: bool = False, json: JsonOption = False) -> None:
    """Report drift between installed Homebrew packages and the Brewfile generated from config.

    `--write` instead updates the `[brew]` lists of the host's `macsetup.toml` in
    the config checkout from the installed packages; without it, drift also shows
    that edit as a diff. A host without a `[brew]` table is reported as not
    managed. Exit 0 when there is no drift, 2 on drift, 1 on error.
    """
    output.use_json(json)
    run = wiring.runner()
    layout = wiring.layout()
    host = wiring.host(run)
    if write:
        if brew_disabled(layout, host):
            console.info(UNMANAGED)
            return
        edit = plan_host_brew(layout, host, run)
        if edit.before == edit.after:
            console.info(
                "{} already matches the installed packages",
                console.escape(str(edit.path)),
            )
        else:
            write_host_brew(edit)
            console.success("updated {}", console.escape(str(edit.path)))
        return
    human = console.mode is not OutputMode.JSON
    report = brew_diff(layout, host, run, show_output=show_all if human else None)
    unmanaged = any(r.check == "brew-unmanaged" for r in report.records)
    output.render(report, show_ok=all or unmanaged)
    if human and report.count(Status.DRIFT):
        show_proposed_edit(layout, host, run)
    output.finish(report)


brew_app = CliApp("brew", "Homebrew packages and the Brewfile.")
"""The `brew` namespace; each command is registered on it."""
brew_app.command(name="diff")(diff)


def sync() -> None:
    """Install, then clean up, Homebrew packages against the Brewfile generated from config."""
    run = wiring.runner()
    layout = wiring.layout()
    host = wiring.host(run)
    brew_sync(layout, host, run)


brew_app.command(name="sync")(sync)


def relay(force: bool = False, reset: bool = False, regen: bool = False) -> None:
    """Apply the Homebrew Remote Relay patches to the local Homebrew install.

    Every apply resets Homebrew to its clean base and re-applies the packaged
    patches. `--force` also runs `brew update`; `--reset` only removes the relay;
    `--regen` rewrites the patch files from hand edits in a clean-base Homebrew.
    """
    if force and reset:
        console.error("--force and --reset are mutually exclusive")
        raise SystemExit(ExitCode.USAGE)
    run = wiring.runner()
    prefix = wiring.layout().homebrew_prefix
    brew_relay.ensure_homebrew_repo(prefix, run)
    with ExitStack() as stack:
        strategy = Path(
            str(
                stack.enter_context(
                    as_file(
                        assets.asset(
                            "homebrew",
                            "download_strategy",
                            "remote_relay_curl_download_strategy.rb",
                        )
                    )
                )
            )
        )
        patches = Path(
            str(stack.enter_context(as_file(assets.asset("homebrew", "patches"))))
        )
        if regen:
            root = brew_relay.checkout_root(patches, run)
            mirror = root / "shell" / "homebrew" / "patches"
            brew_relay.regen_patches(
                prefix, patches, run, mirror if mirror.is_dir() else None
            )
        elif reset:
            brew_relay.reset_relay(prefix, run)
        elif force:
            brew_relay.force_relay(prefix, strategy, patches, run)
        else:
            brew_relay.ensure_relay_applied(prefix, strategy, patches, run)


brew_app.command(name="relay")(relay)
