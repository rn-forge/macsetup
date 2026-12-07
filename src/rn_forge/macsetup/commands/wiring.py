"""Where the commands get their machine: the real runner and the layout from the environment.

Tests replace `runner` and `environment` here, so no command reaches a real tool.
"""

from __future__ import annotations

import os
from collections.abc import Mapping

from rn_forge.commons import CommandRunner, SubprocessRunner

from rn_forge.macsetup.domain.layout import Layout, host_name

__all__ = ["apply_environment", "environment", "host", "layout", "runner"]


def runner() -> CommandRunner:
    """The runner commands use."""
    return SubprocessRunner()


def environment() -> Mapping[str, str]:
    """The process environment."""
    return os.environ


def apply_environment(env: Mapping[str, str]) -> None:
    """Merge *env* into the process environment, so later steps see it."""
    os.environ.update(env)


def layout() -> Layout:
    """The layout for the current environment."""
    return Layout.from_env(environment())


def host(run: CommandRunner) -> str:
    """This host's short name."""
    return host_name(run)
