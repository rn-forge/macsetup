"""The `system` group: `macsetup system doctor`, `sync` and `init`."""

from __future__ import annotations

from rn_forge.cli import CliApp
from rn_forge.commons.runtime.console import console

from rn_forge.macsetup.commands import output, wiring
from rn_forge.macsetup.commands.output import JsonOption
from rn_forge.macsetup.services.host_config import load_host_config
from rn_forge.macsetup.services.system_doctor import system_doctor
from rn_forge.macsetup.services.system_init import system_init
from rn_forge.macsetup.services.system_sync import system_sync

__all__ = ["doctor", "init", "sync", "system_app"]


def doctor(all: bool = False, json: JsonOption = False) -> None:
    """Read-only toolchain health check: presence only, no version is compared.

    Exit 0 when healthy, 2 when configured state has drifted, 1 when the runtime
    layout is broken.
    """
    output.use_json(json)
    run = wiring.runner()
    report = system_doctor(wiring.layout(), wiring.environment(), run, wiring.host(run))
    output.render(report, show_ok=all)
    output.finish(report)


def sync() -> None:
    """Install the versions of the runtimes enabled in macsetup.toml.

    Versions and enabled runtimes come from the merged macsetup.toml. A version
    that cannot be installed is logged and skipped; exit 1 when any was skipped
    or an enabled runtime has no versions.
    """
    run = wiring.runner()
    layout = wiring.layout()
    config = load_host_config(layout, wiring.host(run))
    if not system_sync(layout, config, run):
        raise SystemExit(1)
    console.success("System sync complete !")


def init(force: bool = False) -> None:
    """Bootstrap a new macOS system: oh-my-zsh and plugins, nvm and SDKMAN.

    nvm and SDKMAN are installed only when macsetup.toml enables node and java.
    Components already present are skipped; --force removes and reinstalls them.
    Homebrew and uv are left to the bootstrap.
    """
    run = wiring.runner()
    layout = wiring.layout()
    config = load_host_config(layout, wiring.host(run))
    system_init(
        layout,
        wiring.environment(),
        run,
        force=force,
        enabled=config.runtimes.enabled,
    )
    console.success("System setup complete !")
    console.info("behind a corporate network/Zscaler? run 'macsetup brew relay'")


system_app = CliApp("system", "Machine toolchain and runtime state.")
"""The `system` namespace; each command is registered on it."""
system_app.command(name="doctor")(doctor)
system_app.command(name="sync")(sync)
system_app.command(name="init")(init)
