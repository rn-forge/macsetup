"""`macsetup brew sync`: install and clean up Homebrew packages against the generated Brewfile."""

from __future__ import annotations

from rn_forge.commons import CommandRunner
from rn_forge.commons.runtime.console import console

from rn_forge.macsetup.domain.layout import Layout
from rn_forge.macsetup.services.brew_diff import generate_brewfile
from rn_forge.macsetup.services.host_config import load_host_config

__all__ = ["brew_sync"]


def _stream(runner: CommandRunner, args: list[str]) -> None:
    """Stream *args*; the first failure ends the sync with that command's exit code."""
    code = runner.stream(args)
    if code != 0:
        console.error("{} failed with exit code {}", " ".join(args[:3]), code)
        raise SystemExit(code)


def brew_sync(layout: Layout, host: str, runner: CommandRunner) -> None:
    """Generate the Brewfile from config, then install and clean up packages against it.

    A host without a `[brew]` table (or with `enabled = false`) gets the empty
    Brewfile, and no `brew` command runs.

    Args:
        layout: Where the config checkout is.
        host: The host name, which selects the `macsetup.toml` files.
        runner: Streams `brew`, so its progress shows live.

    Raises:
        HostConfigError: A `macsetup.toml` is invalid.
        SystemExit: A `brew` command failed; carries its exit code.
    """
    file = f"--file={generate_brewfile(layout, host)}"
    if load_host_config(layout, host).brew is None:
        console.info("brew is not managed on this host — skipping")
        return
    _stream(runner, ["brew", "bundle", "install", file, "--verbose", "--force"])
    _stream(runner, ["brew", "bundle", "cleanup", file, "--verbose", "--force"])
    console.success("Brew packages synced successfully")
    _stream(runner, ["brew", "list"])
    console.success("Brew sync complete !")
