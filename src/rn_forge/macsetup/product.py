"""This tool as the lifecycle verbs see it.

`[lifecycle]` in `.rn-forge/kiln/config.toml` names `PRODUCT`; the verbs
themselves — `install`, `upgrade`, `uninstall`, `cleanup`, `status`, `doctor` —
come from `rn-forge-tooling`.

The product is `macsetup`, which names both the command it installs and its
directory under `$RNF_HOME`, where it keeps `config/` and `profile.zsh` beside
the tooling's `versions/`. `PythonTool` derives the script, completion and links
from that name.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from importlib.metadata import version

from rn_forge.commons.findings import Finding, Severity
from rn_forge.tooling.install import Check, PythonTool, ToolHome

LEGACY_LINKS = ("bin/rnfmac", "completions/_rnfmac")
"""The links an install placed while the command was `rnfmac`."""


def check_home(home: ToolHome) -> list[Finding]:
    """Report where this tool is, or would be, installed."""
    return [
        Finding(
            "macsetup.home",
            Severity.INFO,
            f"home is {home.product_dir}",
        ),
    ]


def remove_legacy_links(home: ToolHome) -> None:
    """Remove the links an install placed while the command was `rnfmac`.

    A link is removed only when it still points where that install put it,
    through `current`; anything else at the path is not ours and is left.
    """
    for relative in LEGACY_LINKS:
        path = home.root / relative
        expected = os.path.relpath(home.current / relative, path.parent)
        if path.is_symlink() and os.readlink(path) == expected:
            path.unlink()


class Tool(PythonTool):
    """`macsetup`: installed with `uv tool install`."""

    def checks(self) -> Sequence[Check]:
        """Check the install's home."""
        return (check_home,)

    def migrate(self, frm: str, to: str) -> None:
        """Remove the links an install from before the rename left behind."""
        remove_legacy_links(ToolHome(self.name))


PRODUCT = Tool(
    name="macsetup",
    version=version("rn-forge-macsetup"),
    repo="rn-forge/macsetup",
)
