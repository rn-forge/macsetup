"""Load `macsetup.toml` from the config checkout and merge host over shared."""

from __future__ import annotations

from pathlib import Path

from rn_forge.commons.exceptions import AppException
from rn_forge.commons.fs.documents import DocumentUtils

from rn_forge.macsetup.domain.host_config import (
    HostConfig,
    HostConfigError,
    build_host_config,
)
from rn_forge.macsetup.domain.layout import Layout

__all__ = ["host_config_paths", "load_host_config"]


def host_config_paths(layout: Layout, host: str) -> tuple[Path, Path]:
    """Return the shared and the host `macsetup.toml` paths, in that order."""
    return (
        layout.config_home / "shared" / "macsetup.toml",
        layout.config_home / "hosts" / host / "macsetup.toml",
    )


def load_host_config(layout: Layout, host: str) -> HostConfig:
    """Read both `macsetup.toml` files (an absent one is empty) and merge them.

    Args:
        layout: The resolved paths.
        host: The host name under `hosts/`.

    Returns:
        The merged, validated configuration.

    Raises:
        HostConfigError: A file is malformed or invalid, or breaks a merge rule.
    """
    shared_path, host_path = host_config_paths(layout, host)
    try:
        shared = DocumentUtils.read(shared_path, missing_ok=True)
        host_layer = DocumentUtils.read(host_path, missing_ok=True)
    except AppException as error:
        raise HostConfigError("{}", error.message) from error
    return build_host_config(
        shared,
        host_layer,
        shared_source=str(shared_path),
        host_source=str(host_path),
    )
