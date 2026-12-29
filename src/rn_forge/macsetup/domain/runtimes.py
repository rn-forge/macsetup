"""Pure logic for `macsetup system sync`: enabled runtime versions and Temurin builds."""

from __future__ import annotations

import re

from rn_forge.macsetup.domain.host_config import HostConfig

__all__ = ["enabled_versions", "resolve_temurin"]


def enabled_versions(config: HostConfig) -> dict[str, list[str]]:
    """Map each runtime the host enables (one whose table is on) to its installed versions.

    Args:
        config: The merged host configuration.

    Returns:
        Enabled runtimes in `RUNTIMES` order, each with `Runtime.installed`: the default first, then the other
        versions.
    """
    return {
        name: runtime.installed
        for name in config.enabled
        if (runtime := config.runtime(name)) is not None
    }


def resolve_temurin(spec: str, listing: str) -> str | None:
    """Resolve a java version spec to a Temurin identifier from `sdk list java` output.

    A spec ending `-tem` is an exact identifier and is returned as is. Otherwise
    it is matched as a major-version prefix against the identifier column (the
    last `|`-delimited field), which must end `-tem`.

    Args:
        spec: A major version (`21`) or an exact identifier.
        listing: The output of `sdk list java`.

    Returns:
        The first matching identifier, or None.
    """
    if spec.endswith("-tem"):
        return spec
    pattern = re.compile(f"^{re.escape(spec)}([.+]|-tem$)")
    for line in listing.splitlines():
        identifier = line.rsplit("|", 1)[-1].strip()
        if identifier.endswith("-tem") and pattern.match(identifier):
            return identifier
    return None
