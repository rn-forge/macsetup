"""`macsetup system init`: install shkit, oh-my-zsh and its plugins, nvm and SDKMAN."""

from __future__ import annotations

import tempfile
from collections.abc import Collection, Mapping
from pathlib import Path

from rn_forge.commons import CommandRunner
from rn_forge.commons.exceptions import AppException
from rn_forge.commons.fs.paths import PathUtils
from rn_forge.commons.runtime.console import console

from rn_forge.macsetup.domain.layout import Layout
from rn_forge.macsetup.services.system_sync import shell_args

__all__ = ["system_init"]

_OHMYZSH_URL = (
    "https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh"
)
_SHKIT_URL = "https://github.com/rn-forge/shkit/releases/latest/download/install.sh"
_NVM_URL = "https://raw.githubusercontent.com/nvm-sh/nvm/master/install.sh"
_SDKMAN_URL = "https://get.sdkman.io?rcupdate=false"
_PLUGINS = (
    ("zsh-completions", "https://github.com/zsh-users/zsh-completions.git"),
    ("zsh-autosuggestions", "https://github.com/zsh-users/zsh-autosuggestions"),
    (
        "zsh-syntax-highlighting",
        "https://github.com/zsh-users/zsh-syntax-highlighting.git",
    ),
)


def _pipeline(runner: CommandRunner, script: str, what: str) -> None:
    """Run a download-and-run *script* under bash with `pipefail`."""
    if runner.stream(["/bin/bash", "-c", f"set -o pipefail; {script}"]) != 0:
        raise AppException("{} installation failed", what)


def _prefix(env: Mapping[str, str], runner: CommandRunner) -> str:
    """The Homebrew prefix: `$HOMEBREW_PREFIX`, else `brew --prefix`."""
    if env.get("HOMEBREW_PREFIX"):
        return env["HOMEBREW_PREFIX"]
    out = runner.run(["brew", "--prefix"])
    if out.ok and out.stdout.strip():
        return out.stdout.strip()
    raise AppException("cannot find Homebrew — install it before 'system init'")


def _shkit(
    layout: Layout, env: Mapping[str, str], runner: CommandRunner, force: bool
) -> None:
    console.info("Setting up shkit ...")
    if (layout.rnf_home / "shkit" / "current" / "shkit.sh").is_file() and not force:
        console.warning("shkit available, skipping ...")
        return
    bundle = env.get("RNF_SHKIT_INSTALL_BUNDLE")
    if bundle:
        with tempfile.TemporaryDirectory() as tmp:
            if (
                runner.stream(["tar", "-xzf", bundle, "-C", tmp]) != 0
                or runner.stream(["bash", f"{tmp}/install.sh"]) != 0
            ):
                raise AppException("shkit installation failed")
    else:
        _pipeline(
            runner,
            f"curl --proto '=https' --tlsv1.2 -fsSL {_SHKIT_URL} | bash",
            "shkit",
        )
    console.success("shkit setup complete ...")


def _ohmyzsh(
    layout: Layout, env: Mapping[str, str], runner: CommandRunner, force: bool
) -> None:
    console.info("Setting up ohmyzsh ...")
    home = layout.user_home / ".oh-my-zsh"
    if home.is_dir() and not force:
        console.warning("oh-my-zsh available, skipping ...")
    else:
        if home.is_dir():
            console.warning("Removing existing oh-my-zsh for reinstallation ...")
            PathUtils.delete(home)
        else:
            console.info("Installing ohmyzsh ...")
        _pipeline(
            runner,
            f'sh -c "$(curl -fsSL --proto \'=https\' --tlsv1.2 {_OHMYZSH_URL})" "" --unattended',
            "oh-my-zsh",
        )
    # Each plugin on its own, so an existing oh-my-zsh still gets a missing one.
    custom = Path(env.get("ZSH_CUSTOM") or home / "custom")
    for name, url in _PLUGINS:
        target = custom / "plugins" / name
        if target.is_dir():
            console.warning("plugin {} available, skipping ...", name)
            continue
        if runner.stream(["git", "clone", url, str(target)]) != 0:
            raise AppException("cloning {} failed", name)
    console.success("oh-my-zsh setup complete ...")
    console.info("run 'macsetup profile sync' to setup zsh environment")


def _nvm(layout: Layout, bash: str, runner: CommandRunner, force: bool) -> None:
    console.info("Setting up nvm ...")
    home = layout.user_home / ".nvm"
    init = home / "nvm.sh"
    if home.is_dir():
        if not force:
            version = runner.run(shell_args(init, ["nvm", "--version"]))
            console.warning("`nvm {}` available, skipping ...", version.stdout.strip())
            return
        console.warning("Removing existing nvm for reinstallation ...")
        PathUtils.delete(home)
    else:
        console.info("Installing nvm ...")
    _pipeline(runner, f"curl -o- {_NVM_URL} | PROFILE=/dev/null {bash}", "nvm")
    version = runner.run(shell_args(init, ["nvm", "--version"]))
    console.success("`nvm {}` setup complete ...", version.stdout.strip())


def _sdkman_version(runner: CommandRunner, init: Path) -> str:
    lines = runner.run(shell_args(init, ["sdk", "version"])).stdout.splitlines()
    return ";".join(" ".join(line.split()[:2]) for line in lines[2:4])


def _sdkman(layout: Layout, bash: str, runner: CommandRunner, force: bool) -> None:
    console.info("Setting up sdkman ...")
    home = layout.user_home / ".sdkman"
    init = home / "bin" / "sdkman-init.sh"
    if init.is_file():
        if not force:
            console.warning(
                "`sdkman ({})` already installed, skipping ...",
                _sdkman_version(runner, init),
            )
            return
        console.warning("Removing existing SDKMAN installation ...")
        PathUtils.delete(home)
    else:
        console.info("Installing SDKMAN ...")
    _pipeline(runner, f'curl -s "{_SDKMAN_URL}" | {bash}', "SDKMAN")
    console.success("`sdkman ({})` setup complete ...", _sdkman_version(runner, init))


def system_init(
    layout: Layout,
    env: Mapping[str, str],
    runner: CommandRunner,
    *,
    force: bool,
    enabled: Collection[str],
) -> None:
    """Install shkit, oh-my-zsh (with plugins), nvm and SDKMAN, skipping any already present.

    Homebrew and uv are not installed here; the bootstrap provides them. With
    *force*, each component is removed and reinstalled.

    Args:
        layout: Where the user's home is.
        env: The process environment (`ZSH_CUSTOM`, `HOMEBREW_PREFIX`,
            `RNF_SHKIT_INSTALL_BUNDLE`).
        runner: Runs the installers.
        force: Reinstall components even when present.
        enabled: The runtimes the host enables; nvm needs `node`, SDKMAN `java`.

    Raises:
        AppException: An installer failed, or Homebrew cannot be found.
    """
    _shkit(layout, env, runner, force)
    _ohmyzsh(layout, env, runner, force)
    if runner.stream(["brew", "install", "bash"]) != 0:
        raise AppException("brew install bash failed")
    bash = f"{_prefix(env, runner)}/bin/bash"
    if "node" in enabled:
        _nvm(layout, bash, runner, force)
    else:
        console.info("node not enabled for this host — skipping nvm")
    if "java" in enabled:
        _sdkman(layout, bash, runner, force)
    else:
        console.info("java not enabled for this host — skipping SDKMAN")
